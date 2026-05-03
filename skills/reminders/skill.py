import json
import re
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

from langchain_core.tools import tool

from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="reminders",
    description="Create, list, and delete macOS reminders that fire as system notifications",
    version="1.0.0",
)

_INDEX_PATH = Path(settings.workspace_dir) / "reminders" / "index.json"


def _read_index() -> list[dict]:
    if not _INDEX_PATH.exists():
        return []
    return json.loads(_INDEX_PATH.read_text())


def _write_index(entries: list[dict]) -> None:
    _INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    _INDEX_PATH.write_text(json.dumps(entries, indent=2))


def _generate_id() -> str:
    return uuid.uuid4().hex[:8]


TOOLS = []
