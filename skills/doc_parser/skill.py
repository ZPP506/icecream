from pathlib import Path

from langchain_core.tools import tool
from markitdown import MarkItDown

from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="doc_parser",
    description="Parse documents (PDF, Word, Excel, CSV, etc.) and return their content as Markdown text",
    version="1.0.0",
)

_TRUNCATE_AT = 50_000
_ALLOWED_SUFFIXES = {".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt", ".md"}
_CONVERTER = MarkItDown()


def _resolve(path: str) -> Path | None:
    p = Path(path).expanduser()
    if p.is_absolute():
        return p
    workspace = settings.workspace_path.resolve()
    target = (workspace / path).resolve()
    try:
        target.relative_to(workspace)
    except ValueError:
        return None
    return target


@tool
def parse_document(path: str) -> str:
    """Parse a document and return its content as Markdown text. Accepts absolute paths (e.g. /Users/you/Downloads/report.pdf) or paths relative to the workspace root."""
    p = _resolve(path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    if not p.exists():
        return f"Error: file not found: {path}"
    if p.suffix.lower() not in _ALLOWED_SUFFIXES:
        return f"Error: unsupported file type: {p.suffix}"
    try:
        result = _CONVERTER.convert(str(p))
        text = result.markdown
        if len(text) > _TRUNCATE_AT:
            text = text[:_TRUNCATE_AT] + f"\n\n[… output truncated at {_TRUNCATE_AT:,} chars]"
        return text
    except Exception as exc:
        return f"Error: failed to parse document: {exc}"


TOOLS = [parse_document]
