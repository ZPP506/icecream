import sqlite3
import time
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="memory",
    description="Store and recall key-value memories that persist across sessions",
    version="1.0.0",
)


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(str(settings.db_path))
    c.execute(
        "CREATE TABLE IF NOT EXISTS kv_memory "
        "(key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER NOT NULL)"
    )
    c.commit()
    return c


@tool
def remember(key: str, value: str) -> str:
    """Store a memory under a key. Overwrites any existing value for that key."""
    with _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO kv_memory (key, value, updated_at) VALUES (?, ?, ?)",
            (key, value, int(time.time())),
        )
    return f"Remembered: {key} = {value!r}"


@tool
def recall(key: str) -> str:
    """Recall a previously stored memory by key. Returns the stored value or a not-found message."""
    with _conn() as c:
        row = c.execute(
            "SELECT value FROM kv_memory WHERE key = ?", (key,)
        ).fetchone()
    return row[0] if row else f"No memory found for key: {key!r}"


TOOLS = [remember, recall]
