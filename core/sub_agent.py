import time
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from anthropic import Anthropic

import config
from core.tool_registry import ToolRegistry
from core.message_bus import MessageBus


@dataclass
class SubAgentConfig:
    name: str
    role: str
    system_prompt: str
    allowed_categories: list[str]
    max_turns: int = 30
    idle_timeout: int = 60


class SubAgent:
    """A sub-agent with its own message loop and scoped tools.

    Lifecycle (from s17):
      WORK -> (tool_use? stay) -> (stop? -> IDLE) -> (timeout? -> SHUTDOWN)

    Runs in a background thread. Communicates via MessageBus.
    Full message history is discarded; only final summary is returned (s06).
    """

    def __init__(
        self,
        config: SubAgentConfig,
        client: Anthropic,
        model: str,
        message_bus: MessageBus,
        parent_registry: ToolRegistry,
    ):
        self.config = config
        self.client = client
        self.model = model
        self.message_bus = message_bus
        self.messages: list[dict] = []
        self.thread: threading.Thread | None = None
        self._stop = threading.Event()

        self.registry = ToolRegistry()
        for name, tool in parent_registry.tools.items():
            if tool.spec.category in config.allowed_categories:
                self.registry.register(tool)

    def start(self, task_description: str) -> None:
        if config.DEBUG_MODE:
            print(f"[DEBUG] subagent [{self.config.name}] START role={self.config.role}, "
                  f"tools={self.registry.names}")
        self.messages = [{"role": "user", "content": task_description}]
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self._stop.set()

    # ── Internal ──

    def _run(self) -> None:
        turn = 0
        while turn < self.config.max_turns and not self._stop.is_set():
            turn += 1
            if config.DEBUG_MODE:
                print(f"[DEBUG] subagent [{self.config.name}] turn {turn}/{self.config.max_turns}")

            inbox = self.message_bus.read_inbox(self.config.name)
            if self._process_inbox(inbox):
                break

            try:
                response = self.client.messages.create(
                    model=self.model,
                    system=self.config.system_prompt,
                    messages=self.messages[-20:],
                    tools=self.registry.get_schemas(),
                    max_tokens=4000,
                )
            except Exception as e:
                if config.DEBUG_MODE:
                    print(f"[DEBUG] subagent [{self.config.name}] LLM error: {e}")
                self._send_result(f"SubAgent [{self.config.name}] error: {e}")
                return

            self.messages.append({"role": "assistant", "content": response.content})

            if config.DEBUG_MODE:
                print(f"[DEBUG] subagent [{self.config.name}] <- stop_reason={response.stop_reason}, "
                      f"output_tokens={response.usage.output_tokens}")

            if response.stop_reason != "tool_use":
                if config.DEBUG_MODE:
                    print(f"[DEBUG] subagent [{self.config.name}] entering IDLE")
                if self._idle_loop():
                    break
                continue

            results = []
            for block in response.content:
                if block.type == "tool_use":
                    if config.DEBUG_MODE:
                        args_str = ", ".join(f"{k}={str(v)[:50]}" for k, v in block.input.items())
                        print(f"[DEBUG] subagent [{self.config.name}]   tool_call: {block.name}({args_str})")
                    try:
                        output = self.registry.dispatch(block.name, **block.input)
                    except Exception as e:
                        output = f"Tool error: {e}"
                    if config.DEBUG_MODE:
                        print(f"[DEBUG] subagent [{self.config.name}]   tool_result: {block.name} -> {len(output)} chars")
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    })
            self.messages.append({"role": "user", "content": results})

        summary = self._extract_summary()
        if config.DEBUG_MODE:
            print(f"[DEBUG] subagent [{self.config.name}] SHUTDOWN, result {len(summary)} chars")
        self._send_result(summary)

    def _idle_loop(self) -> bool:
        elapsed = 0
        while elapsed < self.config.idle_timeout:
            if self._stop.is_set():
                return True
            inbox = self.message_bus.read_inbox(self.config.name)
            if inbox:
                return self._process_inbox(inbox)
            time.sleep(2)
            elapsed += 2
        return True

    def _process_inbox(self, msgs: list[dict]) -> bool:
        for msg in msgs:
            msg_type = msg.get("type", "message")
            if msg_type == "shutdown_request":
                rid = msg.get("metadata", {}).get("request_id", "")
                self.message_bus.send(
                    self.config.name, "lead", "Shutting down.",
                    "shutdown_response", {"request_id": rid},
                )
                return True
            else:
                self.messages.append({
                    "role": "user",
                    "content": f"[Inbox from {msg['from']}]: {msg['content']}",
                })
        return False

    def _send_result(self, summary: str) -> None:
        self.message_bus.send(self.config.name, "lead", summary, "result")

    def _extract_summary(self) -> str:
        for msg in reversed(self.messages):
            if msg["role"] == "assistant":
                texts = []
                content = msg["content"]
                if isinstance(content, str):
                    texts.append(content)
                else:
                    for block in content:
                        if getattr(block, "type", None) == "text":
                            texts.append(block.text)
                result = "\n".join(texts)
                if result.strip():
                    return result
        return "[SubAgent completed without producing text]"
