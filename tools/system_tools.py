import time
import random
from typing import Callable

import config
from core.tool import Tool, ToolSpec
from core.sub_agent import SubAgentConfig


class TaskTool(Tool):
    """Spawn a subagent to handle a complex subtask in isolation.

    The subagent runs in a background thread with its own message loop
    and scoped tools. Returns only the final summary (s06 pattern).
    """

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="task",
            description="Spawn a sub-agent to handle a complex subtask. The subagent works independently and returns its final summary. Use this for parallel analysis of multiple papers or for focused deep-dives.",
            category="system",
            input_schema={
                "type": "object",
                "properties": {
                    "description": {
                        "type": "string",
                        "description": "Detailed description of what the subagent should do. Be specific about the expected output format.",
                    },
                    "role": {
                        "type": "string",
                        "enum": ["researcher", "analyst"],
                        "description": "Subagent role: 'researcher' can search and download papers; 'analyst' reads and analyzes already-downloaded papers.",
                    },
                },
                "required": ["description"],
            },
        )

    def __init__(self, subagent_factory: Callable[[SubAgentConfig], any],
                 message_bus, role_configs: dict):
        self.factory = subagent_factory
        self.message_bus = message_bus
        self.role_configs = role_configs

    def execute(self, description: str, role: str = "analyst") -> str:
        name = f"sub_{int(time.time())}_{random.randint(0, 9999):04d}"
        role_cfg = self.role_configs.get(role, self.role_configs.get("analyst", {}))

        config = SubAgentConfig(
            name=name,
            role=role,
            system_prompt=role_cfg.get("system_prompt", "You are a research analyst."),
            allowed_categories=role_cfg.get("categories", ["paper"]),
            max_turns=30,
            idle_timeout=120,
        )

        if config.DEBUG_MODE:
            print(f"[DEBUG] task: spawning {name} (role={role})")
            print(f"[DEBUG] task: waiting for result (timeout=180s)...")

        subagent = self.factory(config)
        subagent.start(description)
        result = self._wait_for_result(name, timeout=180)

        if config.DEBUG_MODE:
            print(f"[DEBUG] task: {name} done, result {len(result)} chars")

        return result

    def _wait_for_result(self, name: str, timeout: int) -> str:
        deadline = time.time() + timeout
        while time.time() < deadline:
            msgs = self.message_bus.read_inbox("lead")
            for msg in msgs:
                if msg.get("from") == name and msg.get("type") == "result":
                    return msg["content"]
            time.sleep(1)
        return f"Subagent {name} timed out after {timeout}s."


class TodoWriteTool(Tool):
    """Track task progress (s05 pattern)."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="todo_write",
            description="Track your progress on multi-step tasks. Each task has a content and status (pending, in_progress, completed). Only ONE task in_progress at a time.",
            category="system",
            input_schema={
                "type": "object",
                "properties": {
                    "todos": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "content": {
                                    "type": "string",
                                    "description": "Description of the task",
                                },
                                "status": {
                                    "type": "string",
                                    "enum": ["pending", "in_progress", "completed"],
                                },
                                "activeForm": {
                                    "type": "string",
                                    "description": "Present-continuous form (e.g., 'Searching papers')",
                                },
                            },
                            "required": ["content", "status", "activeForm"],
                        },
                    },
                },
                "required": ["todos"],
            },
        )

    def __init__(self):
        self.current_todos: list[dict] = []

    def execute(self, todos: list) -> str:
        self.current_todos = todos
        counts = {
            "completed": 0,
            "in_progress": 0,
            "pending": 0,
        }
        for t in todos:
            s = t.get("status", "pending")
            counts[s] = counts.get(s, 0) + 1
        return f"Updated {len(todos)} tasks ({counts['completed']} done, {counts['in_progress']} active, {counts['pending']} pending)."
