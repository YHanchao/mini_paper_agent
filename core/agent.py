import time
import random
import threading
from typing import Any
from pathlib import Path

from anthropic import Anthropic
from anthropic.types import Message

import config
from core.tool_registry import ToolRegistry
from core.skill import SkillManager
from core.message_bus import MessageBus
from core.prompt import PromptBuilder


class PaperAgent:
    """Main paper-reading agent.

    The core loop follows the s01/s02 pattern:

        while response.stop_reason == "tool_use":
            response = LLM(messages, system, tools)
            execute tool_calls
            append tool_results

    With pre-LLM phases layered in: inbox injection, context tracking.
    """

    def __init__(
        self,
        client: Anthropic,
        model: str,
        registry: ToolRegistry,
        skill_manager: SkillManager,
        prompt_builder: PromptBuilder,
        message_bus: MessageBus,
        paper_index,  # PaperIndex
        max_tokens: int = 8000,
    ):
        self.client = client
        self.model = model
        self.registry = registry
        self.skill_manager = skill_manager
        self.prompt_builder = prompt_builder
        self.message_bus = message_bus
        self.paper_index = paper_index
        self.max_tokens = max_tokens
        self.messages: list[dict] = []
        self._turn = 0

    def run(self, user_input: str) -> str:
        """Main entry point. Equivalent to s01's agent_loop()."""
        self.messages.append({"role": "user", "content": user_input})
        self._turn = 0

        while True:
            self._turn += 1
            if config.DEBUG_MODE:
                print(f"[DEBUG] ===== Turn {self._turn} ({len(self.messages)} messages in history) =====")

            # Pre-LLM Phase
            self._inject_inbox_messages()

            system = self.prompt_builder.build(
                skill_catalog=self.skill_manager.get_catalog_prompt(),
                loaded_skills=self.skill_manager.get_loaded_content(),
                paper_count=len(self.paper_index.papers),
            )

            # LLM Call
            tools = self.registry.get_schemas()
            if config.DEBUG_MODE:
                print(f"[DEBUG] -> Calling LLM: model={self.model}, tools={len(tools)}")

            response = self.client.messages.create(
                model=self.model,
                system=system,
                messages=self.messages,
                tools=tools,
                max_tokens=self.max_tokens,
            )

            self.messages.append({"role": "assistant", "content": response.content})

            usage = response.usage
            if config.DEBUG_MODE:
                print(f"[DEBUG] <- LLM response: stop_reason={response.stop_reason}, "
                      f"input_tokens={usage.input_tokens}, output_tokens={usage.output_tokens}")
                
            if response.stop_reason != "tool_use":
                text = self._extract_text(response.content)
                if config.DEBUG_MODE:
                    print(f"[DEBUG] Agent finished, output {len(text)} chars")
                return text

            self._execute_tool_calls(response.content)

    def _execute_tool_calls(self, content: list) -> None:
        results = []
        for block in content:
            if block.type != "tool_use":
                continue
            if config.DEBUG_MODE:
                args_str = ", ".join(f"{k}={str(v)[:60]}" for k, v in block.input.items())
                print(f"[DEBUG]   tool_call: {block.name}({args_str})")

            try:
                output = self.registry.dispatch(block.name, **block.input)
            except Exception as e:
                output = f"Tool error: {e}"
                if config.DEBUG_MODE:
                    print(f"[DEBUG]   tool_error: {block.name} -> {e}")

            if config.DEBUG_MODE:
                print(f"[DEBUG]   tool_result: {block.name} -> {len(output)} chars")

            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": output,
            })
        self.messages.append({"role": "user", "content": results})

    def _inject_inbox_messages(self) -> None:
        """Check MessageBus inbox for subagent results."""
        inbox = self.message_bus.read_inbox("lead")
        if inbox:
            if config.DEBUG_MODE:
                senders = [m['from'] for m in inbox]
                print(f"[DEBUG]   inbox: {len(inbox)} messages from {senders}")
            lines = []
            for msg in inbox:
                prefix = f"[From {msg['from']}"
                if msg.get("type"):
                    prefix += f" ({msg['type']})"
                prefix += "]"
                content = msg["content"]
                if len(content) > 4000:
                    content = content[:4000] + "\n... [truncated]"
                lines.append(f"{prefix}\n{content}")
            text = "\n\n".join(lines)
            self.messages.append({"role": "user", "content": text})

    @staticmethod
    def _extract_text(content) -> str:
        """Extract plain text from message content blocks."""
        if isinstance(content, str):
            return content
        texts = []
        for block in content:
            if getattr(block, "type", None) == "text":
                texts.append(block.text)
        return "\n".join(texts)
