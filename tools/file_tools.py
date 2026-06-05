import os
import subprocess
from pathlib import Path

from core.tool import Tool, ToolSpec


class ReadFileTool(Tool):
    """Read the contents of a file."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="read_file",
            description="Read the contents of a file. Use to check saved analysis results or any text file.",
            category="file",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file to read",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Max lines to read (default: all)",
                    },
                },
                "required": ["path"],
            },
        )

    def __init__(self, workdir: Path):
        self.workdir = Path(workdir)

    def execute(self, path: str, limit: int | None = None) -> str:
        filepath = self._resolve(path)
        if not filepath.exists():
            return f"File not found: {filepath}"
        if filepath.is_dir():
            return f"Path is a directory: {filepath}"
        try:
            content = filepath.read_text()
            if limit:
                lines = content.split("\n")[:limit]
                return "\n".join(lines)
            return content
        except Exception as e:
            return f"Read error: {e}"

    def _resolve(self, path: str) -> Path:
        p = Path(path)
        if p.is_absolute():
            return p
        return self.workdir / p


class WriteFileTool(Tool):
    """Write content to a file. Creates parent directories as needed."""

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="write_file",
            description="Write content to a file. Creates parent directories if they don't exist. Use to save analysis results, summaries, or any generated content as markdown.",
            category="file",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file to write (e.g. 'output/summary.md')",
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write",
                    },
                    "mode": {
                        "type": "string",
                        "enum": ["w", "a"],
                        "description": "Write mode: 'w' overwrites, 'a' appends. Default: 'w'",
                    },
                },
                "required": ["path", "content"],
            },
        )

    def __init__(self, workdir: Path):
        self.workdir = Path(workdir)

    def execute(self, path: str, content: str, mode: str = "w") -> str:
        filepath = self._resolve(path)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        try:
            if mode == "a":
                filepath.parent.mkdir(parents=True, exist_ok=True)
                with open(filepath, "a") as f:
                    f.write(content)
            else:
                filepath.write_text(content)
            return f"Written {len(content)} chars to {filepath}"
        except Exception as e:
            return f"Write error: {e}"

    def _resolve(self, path: str) -> Path:
        p = Path(path)
        if p.is_absolute():
            return p
        return self.workdir / p


class BashTool(Tool):
    """Execute a shell command."""

    # Simple safety: block obviously destructive patterns
    BLOCKED = {"rm -rf /", "mkfs.", "dd if=", ":(){ :|:& };:"}

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name="bash",
            description="Execute a shell command. Use for file operations (ls, mkdir, mv, cp, cat, grep, find) or running scripts. Commands run with a 30-second timeout.",
            category="file",
            input_schema={
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Shell command to execute. Examples: 'ls output/', 'cat output/summary.md | head -20'",
                    },
                },
                "required": ["command"],
            },
        )

    def __init__(self, workdir: Path):
        self.workdir = Path(workdir)

    def execute(self, command: str) -> str:
        cmd_lower = command.lower()
        for blocked in self.BLOCKED:
            if blocked in cmd_lower:
                return f"Blocked: command contains dangerous pattern '{blocked}'"

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=str(self.workdir),
            )
            output = result.stdout
            if result.stderr:
                output += f"\n[stderr]\n{result.stderr}"
            if result.returncode != 0:
                output += f"\n[exit code: {result.returncode}]"
            return output.strip() if output.strip() else f"(no output, exit={result.returncode})"
        except subprocess.TimeoutExpired:
            return "Command timed out (30s limit)"
        except Exception as e:
            return f"Bash error: {e}"
