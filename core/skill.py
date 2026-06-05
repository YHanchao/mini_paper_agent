from dataclasses import dataclass
from pathlib import Path


@dataclass
class Skill:
    name: str
    description: str
    keywords: list[str]
    content: str


class SkillManager:
    """Two-layer skill loading (s07 pattern):

    Layer 1 (cheap, always in system prompt): names + descriptions (~50 tokens/skill)
    Layer 2 (expensive, on demand): full SKILL.md content via load_skill tool
    """

    def __init__(self, skills_dir: Path):
        self.skills_dir = Path(skills_dir)
        self.registry: dict[str, Skill] = {}
        self.loaded: dict[str, Skill] = {}
        self._scan()

    def _scan(self) -> None:
        if not self.skills_dir.exists():
            return
        for d in sorted(self.skills_dir.iterdir()):
            if not d.is_dir():
                continue
            manifest = d / "SKILL.md"
            if not manifest.exists():
                continue
            raw = manifest.read_text()
            meta, _body = self._parse_yaml_frontmatter(raw)
            name = meta.get("name", d.name)
            self.registry[name] = Skill(
                name=name,
                description=meta.get("description", ""),
                keywords=[kw.strip() for kw in meta.get("keywords", "").split(",") if kw.strip()],
                content=raw,
            )

    def load(self, name: str) -> str:
        skill = self.registry.get(name)
        if not skill:
            return f"Skill not found: {name}. Available: {', '.join(self.registry.keys())}"
        self.loaded[name] = skill
        return skill.content

    def unload(self, name: str) -> None:
        self.loaded.pop(name, None)

    def list_skills(self) -> str:
        if not self.registry:
            return "No skills available."
        lines = []
        for name, s in self.registry.items():
            loaded = " [loaded]" if name in self.loaded else ""
            lines.append(f"  - {name}: {s.description}{loaded}")
        return "\n".join(lines)

    def get_catalog_prompt(self) -> str:
        """Layer 1: cheap inclusion in system prompt."""
        if not self.registry:
            return ""
        lines = ["<available_skills>"]
        for s in self.registry.values():
            kw = f" [{', '.join(s.keywords)}]" if s.keywords else ""
            lines.append(f"  {s.name}: {s.description}{kw}")
        lines.append("</available_skills>")
        return "\n".join(lines)

    def get_loaded_content(self) -> str:
        """Layer 2: full markdown of currently loaded skills."""
        if not self.loaded:
            return ""
        parts = []
        for s in self.loaded.values():
            parts.append(f"<skill name=\"{s.name}\">\n{s.content}\n</skill>")
        return "\n".join(parts)

    @staticmethod
    def _parse_yaml_frontmatter(text: str) -> tuple[dict, str]:
        if not text.startswith("---"):
            return {}, text
        parts = text.split("---", 2)
        if len(parts) < 3:
            return {}, text
        try:
            import yaml
            meta = yaml.safe_load(parts[1]) or {}
        except Exception:
            meta = {}
        return meta, parts[2].strip()
