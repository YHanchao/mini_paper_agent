from core.tool import Tool, ToolSpec
from core.skill import SkillManager


class LoadSkillTool(Tool):
    """Load a skill's full content into the agent's context."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="load_skill",
            description="Load a skill's full content for domain-specific expertise. Use when you need deeper knowledge about a research area.",
            category="system",
            input_schema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Name of the skill to load",
                    },
                },
                "required": ["name"],
            },
        )

    def __init__(self, skill_manager: SkillManager):
        self.skill_manager = skill_manager

    def execute(self, name: str) -> str:
        content = self.skill_manager.load(name)
        if content.startswith("Skill not found"):
            return content
        return f"Skill '{name}' loaded. Content:\n\n{content}"


class ListSkillsTool(Tool):
    """List all available skills."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="list_skills",
            description="List all available skills and their descriptions.",
            category="system",
            input_schema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        )

    def __init__(self, skill_manager: SkillManager):
        self.skill_manager = skill_manager

    def execute(self) -> str:
        return self.skill_manager.list_skills()
