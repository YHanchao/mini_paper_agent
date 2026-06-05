from core.tool import Tool


class ToolRegistry:
    """Central registry for all tools. Handles registration, LLM schema generation,
    and dispatch. Replaces the plain TOOLS + TOOL_HANDLERS dicts from s02.
    """

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.spec.name] = tool

    def register_all(self, tools: list[Tool]) -> None:
        for t in tools:
            self.register(t)

    def get_schemas(self, categories: list[str] | None = None) -> list[dict]:
        """Return LLM function definitions, optionally filtered by category."""
        result = []
        for t in self._tools.values():
            if categories and t.spec.category not in categories:
                continue
            result.append({
                "name": t.spec.name,
                "description": t.spec.description,
                "input_schema": t.spec.input_schema,
            })
        return result

    def dispatch(self, name: str, **kwargs) -> str:
        """Execute tool by name. Replaces TOOL_HANDLERS.get(block.name) pattern."""
        tool = self._tools.get(name)
        if not tool:
            return f"Unknown tool: {name}"
        error = tool.validate(**kwargs)
        if error is not None:
            return f"Validation error: {error}"
        return tool.execute(**kwargs)

    @property
    def tools(self) -> dict[str, Tool]:
        return self._tools

    @property
    def names(self) -> list[str]:
        return list(self._tools.keys())
