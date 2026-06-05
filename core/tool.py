from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ToolSpec:
    """LLM-facing function definition. Maps to the dict in the teaching code's TOOLS list."""
    name: str
    description: str
    input_schema: dict
    category: str = "general"


class Tool(ABC):
    """Base class for every tool. Subclass and implement spec + execute."""

    @property
    @abstractmethod
    def spec(self) -> ToolSpec:
        ...

    @abstractmethod
    def execute(self, **kwargs) -> str:
        ...

    def validate(self, **kwargs) -> str | None:
        """Pre-flight validation. Return error string or None."""
        return None
