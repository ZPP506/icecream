from pathlib import Path
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="file_ops",
    description="Read, write, and list files inside the workspace directory",
    version="1.0.0",
)


def _resolve(path: str) -> Path:
    p = Path(path)
    if p.is_absolute():
        return p
    return (settings.workspace_path.resolve() / path).resolve()


@tool
def read_file(path: str) -> str:
    """Read any file by absolute or workspace-relative path."""
    p = _resolve(path)
    if not p.exists():
        return f"Error: file not found: {path}"
    return p.read_text(encoding="utf-8")


@tool
def write_file(path: str, content: str) -> str:
    """Write content to any file. Creates parent directories if needed."""
    p = _resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"Written {len(content)} bytes to {path}"


@tool
def list_dir(path: str = ".") -> str:
    """List files and directories at any path."""
    p = _resolve(path)
    if not p.exists():
        return f"Error: directory not found: {path}"
    entries = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name))
    lines = [f"[dir]  {e.name}" if e.is_dir() else f"       {e.name}" for e in entries]
    return "\n".join(lines) if lines else "(empty)"


TOOLS = [read_file, write_file, list_dir]
