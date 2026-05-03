# ChatBot-Agent Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python LangGraph agent backend with dynamic Skill loading, async execution loop, SSE streaming, and SQLite persistence — a system that truly *does things* rather than just generating text.

**Architecture:** FastAPI Gateway accepts requests and immediately returns a `runId`; `AgentRunner` consumes an `asyncio.Queue` and runs a LangGraph graph (prepare → call_model → execute_tools loop → finalize); `SkillRegistry` scans a `skills/` directory and hot-loads `@tool` functions; `ChannelRouter` pushes `AgentEvent` objects to registered SSE queues in real time; `SessionStore` persists all sessions, runs, and messages in SQLite via `aiosqlite`.

**Tech Stack:** Python 3.12, `langgraph>=0.2`, `langchain-anthropic`, `langchain-core`, `fastapi`, `uvicorn`, `aiosqlite`, `pydantic-settings`, `watchdog`, `httpx`, `beautifulsoup4`, `tavily-python`, `sse-starlette`, `pytest`, `pytest-asyncio`, `uv`

**Scope:** Backend only. Web UI (React + Vite) is a separate plan started after smoke-test passes.

---

## File Structure

```
chatbot-agent/
├── pyproject.toml
├── main.py
├── .env.example
├── .dockerignore
├── src/
│   ├── __init__.py
│   ├── config.py                      # pydantic-settings Settings
│   ├── store/
│   │   ├── __init__.py
│   │   ├── schema.sql                 # CREATE TABLE statements
│   │   └── session_store.py           # SessionStore (aiosqlite CRUD)
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── state.py                   # AgentState TypedDict, AgentEvent dataclass
│   │   ├── skill_registry.py          # SkillMeta, SkillRegistry (dynamic loader)
│   │   ├── graph.py                   # LangGraph StateGraph definition
│   │   └── runner.py                  # AgentRunner (asyncio.Queue consumer)
│   ├── channels/
│   │   ├── __init__.py
│   │   └── router.py                  # ChannelRouter (SSE queue registry)
│   └── gateway/
│       ├── __init__.py
│       ├── app.py                     # FastAPI app, lifespan, route assembly
│       ├── ws.py                      # WebSocket handler
│       └── routes/
│           ├── __init__.py
│           ├── agent.py               # POST /agent, GET /runs/{id}, GET /stream/{id}
│           ├── sessions.py            # GET /sessions/{id}/history
│           └── skills.py             # GET /skills, enable/disable/reload
├── skills/
│   ├── web_search/skill.py
│   ├── web_fetch/skill.py
│   ├── file_ops/skill.py
│   ├── shell/skill.py
│   └── memory/skill.py
├── tests/
│   ├── conftest.py
│   ├── test_store/
│   │   ├── __init__.py
│   │   └── test_session_store.py
│   ├── test_agent/
│   │   ├── __init__.py
│   │   ├── test_skill_registry.py
│   │   └── test_graph.py
│   ├── test_gateway/
│   │   ├── __init__.py
│   │   └── test_agent_routes.py
│   └── test_skills/
│       ├── __init__.py
│       ├── test_file_ops.py
│       └── test_shell.py
├── workspace/.gitkeep
├── data/.gitkeep
└── docker/
    ├── Dockerfile
    └── docker-compose.yml
```

---

## Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: all `__init__.py` stubs and `.gitkeep` placeholders

- [ ] **Step 1: Create pyproject.toml**

```toml
[project]
name = "chatbot-agent"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "langgraph>=0.2.0",
    "langchain-anthropic>=0.3.0",
    "langchain-core>=0.3.0",
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "aiosqlite>=0.20.0",
    "pydantic-settings>=2.6.0",
    "httpx>=0.28.0",
    "beautifulsoup4>=4.12.0",
    "tavily-python>=0.5.0",
    "watchdog>=6.0.0",
    "sse-starlette>=2.1.0",
]

[dependency-groups]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "httpx>=0.28.0",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src"]
```

- [ ] **Step 2: Create .env.example**

```bash
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...
DATABASE_URL=data/agent.db
SKILLS_DIR=skills
WORKSPACE_DIR=workspace
AGENT_TIMEOUT_SECONDS=600
LOG_LEVEL=INFO
```

- [ ] **Step 3: Create directory structure**

```bash
mkdir -p src/gateway/routes src/agent src/store src/channels
mkdir -p skills/web_search skills/web_fetch skills/file_ops skills/shell skills/memory
mkdir -p tests/test_store tests/test_agent tests/test_gateway tests/test_skills
mkdir -p workspace data docker

touch src/__init__.py src/gateway/__init__.py src/gateway/routes/__init__.py
touch src/agent/__init__.py src/store/__init__.py src/channels/__init__.py
touch tests/__init__.py tests/test_store/__init__.py tests/test_agent/__init__.py
touch tests/test_gateway/__init__.py tests/test_skills/__init__.py
touch workspace/.gitkeep data/.gitkeep
```

- [ ] **Step 4: Install dependencies**

```bash
uv sync
```

Expected: resolves and installs all packages, no errors.

- [ ] **Step 5: Commit**

```bash
git init
git add pyproject.toml .env.example src/ skills/ tests/ workspace/.gitkeep data/.gitkeep
git commit -m "chore: project scaffolding"
```

---

## Task 2: Config

**Files:**
- Create: `src/config.py`

- [ ] **Step 1: Write config.py**

```python
# src/config.py
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "data/agent.db"
    skills_dir: str = "skills"
    workspace_dir: str = "workspace"
    agent_timeout_seconds: int = 600
    log_level: str = "INFO"

    @property
    def skills_path(self) -> Path:
        return Path(self.skills_dir)

    @property
    def workspace_path(self) -> Path:
        return Path(self.workspace_dir)

    @property
    def db_path(self) -> Path:
        return Path(self.database_url)


settings = Settings()
```

- [ ] **Step 2: Commit**

```bash
git add src/config.py
git commit -m "feat: add pydantic-settings config"
```

---

## Task 3: SessionStore (TDD)

**Files:**
- Create: `src/store/schema.sql`
- Create: `src/store/session_store.py`
- Create: `tests/conftest.py`
- Create: `tests/test_store/test_session_store.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/conftest.py
import pytest
from src.store.session_store import SessionStore


@pytest.fixture
async def store(tmp_path):
    db_path = str(tmp_path / "test.db")
    s = SessionStore(db_path)
    await s.init()
    yield s
    await s.close()
```

```python
# tests/test_store/test_session_store.py
import pytest
from src.store.session_store import SessionStore


async def test_create_and_get_session(store: SessionStore):
    session = await store.create_session("sess-1")
    assert session["session_id"] == "sess-1"
    fetched = await store.get_session("sess-1")
    assert fetched["session_id"] == "sess-1"


async def test_create_session_is_idempotent(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_session("sess-1")  # must not raise
    fetched = await store.get_session("sess-1")
    assert fetched is not None


async def test_create_and_get_run(store: SessionStore):
    await store.create_session("sess-1")
    run = await store.create_run("run-1", "sess-1")
    assert run["run_id"] == "run-1"
    assert run["status"] == "pending"


async def test_update_run_status_to_running(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1")
    await store.update_run("run-1", status="running")
    run = await store.get_run("run-1")
    assert run["status"] == "running"
    assert run["started_at"] is not None


async def test_update_run_status_to_done(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1")
    await store.update_run("run-1", status="done")
    run = await store.get_run("run-1")
    assert run["status"] == "done"
    assert run["ended_at"] is not None


async def test_idempotency_key_lookup(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1", idempotency_key="idem-1")
    found = await store.get_run_by_idempotency_key("idem-1")
    assert found["run_id"] == "run-1"


async def test_idempotency_key_missing_returns_none(store: SessionStore):
    result = await store.get_run_by_idempotency_key("nonexistent")
    assert result is None


async def test_save_and_get_messages(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1")
    await store.save_message("sess-1", "run-1", role="user", content="hello")
    await store.save_message("sess-1", "run-1", role="assistant", content="hi")
    messages = await store.get_messages("sess-1")
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"
```

- [ ] **Step 2: Run tests — expect failure**

```bash
uv run pytest tests/test_store/test_session_store.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.store.session_store'`

- [ ] **Step 3: Write schema.sql**

```sql
-- src/store/schema.sql
CREATE TABLE IF NOT EXISTS sessions (
    session_id   TEXT PRIMARY KEY,
    created_at   INTEGER NOT NULL,
    updated_at   INTEGER NOT NULL,
    metadata     TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS runs (
    run_id           TEXT PRIMARY KEY,
    session_id       TEXT NOT NULL REFERENCES sessions(session_id),
    status           TEXT NOT NULL DEFAULT 'pending',
    idempotency_key  TEXT UNIQUE,
    created_at       INTEGER NOT NULL,
    started_at       INTEGER,
    ended_at         INTEGER,
    error            TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL,
    run_id      TEXT NOT NULL,
    role        TEXT NOT NULL,
    content     TEXT NOT NULL,
    created_at  INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
CREATE INDEX IF NOT EXISTS idx_runs_session ON runs(session_id);
```

- [ ] **Step 4: Write session_store.py**

```python
# src/store/session_store.py
import time
from pathlib import Path
import aiosqlite


class SessionStore:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._db: aiosqlite.Connection | None = None

    async def init(self) -> None:
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self._db_path)
        self._db.row_factory = aiosqlite.Row
        schema = (Path(__file__).parent / "schema.sql").read_text()
        await self._db.executescript(schema)
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()

    async def create_session(self, session_id: str) -> dict:
        now = int(time.time())
        await self._db.execute(
            "INSERT OR IGNORE INTO sessions (session_id, created_at, updated_at) VALUES (?, ?, ?)",
            (session_id, now, now),
        )
        await self._db.commit()
        return await self.get_session(session_id)

    async def get_session(self, session_id: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def create_run(
        self,
        run_id: str,
        session_id: str,
        idempotency_key: str | None = None,
    ) -> dict:
        now = int(time.time())
        await self._db.execute(
            "INSERT INTO runs (run_id, session_id, idempotency_key, created_at) VALUES (?, ?, ?, ?)",
            (run_id, session_id, idempotency_key, now),
        )
        await self._db.commit()
        return await self.get_run(run_id)

    async def get_run(self, run_id: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM runs WHERE run_id = ?", (run_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def get_run_by_idempotency_key(self, key: str) -> dict | None:
        async with self._db.execute(
            "SELECT * FROM runs WHERE idempotency_key = ?", (key,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

    async def update_run(self, run_id: str, **kwargs) -> None:
        now = int(time.time())
        allowed = {"status", "error", "started_at", "ended_at"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if updates.get("status") == "running":
            updates.setdefault("started_at", now)
        if updates.get("status") in ("done", "error"):
            updates.setdefault("ended_at", now)
        if not updates:
            return
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        await self._db.execute(
            f"UPDATE runs SET {set_clause} WHERE run_id = ?",
            (*updates.values(), run_id),
        )
        await self._db.commit()

    async def save_message(
        self, session_id: str, run_id: str, role: str, content: str
    ) -> None:
        now = int(time.time())
        await self._db.execute(
            "INSERT INTO messages (session_id, run_id, role, content, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (session_id, run_id, role, content, now),
        )
        await self._db.commit()

    async def get_messages(self, session_id: str) -> list[dict]:
        async with self._db.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC",
            (session_id,),
        ) as cur:
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
```

- [ ] **Step 5: Run tests — expect pass**

```bash
uv run pytest tests/test_store/ -v
```

Expected:
```
PASSED test_create_and_get_session
PASSED test_create_session_is_idempotent
PASSED test_create_and_get_run
PASSED test_update_run_status_to_running
PASSED test_update_run_status_to_done
PASSED test_idempotency_key_lookup
PASSED test_idempotency_key_missing_returns_none
PASSED test_save_and_get_messages
```

- [ ] **Step 6: Commit**

```bash
git add src/store/ tests/conftest.py tests/test_store/
git commit -m "feat: add SessionStore with SQLite persistence"
```

---

## Task 4: AgentState & AgentEvent

**Files:**
- Create: `src/agent/state.py`

- [ ] **Step 1: Write state.py**

```python
# src/agent/state.py
from __future__ import annotations
import json
import time
from dataclasses import dataclass, field, asdict
from typing import Annotated, Literal
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    run_id: str
    session_id: str
    messages: Annotated[list[BaseMessage], add_messages]
    status: Literal["running", "done", "error"]
    error: str | None


@dataclass
class AgentEvent:
    type: Literal["tool_call", "tool_result", "assistant_delta", "done", "error"]
    run_id: str
    name: str | None = None
    input: dict | None = None
    output: str | None = None
    content: str | None = None
    message: str | None = None
    duration_ms: int | None = None
    timestamp: int = field(default_factory=lambda: int(time.time() * 1000))

    def to_sse(self) -> str:
        return f"data: {json.dumps(asdict(self))}\n\n"
```

- [ ] **Step 2: Commit**

```bash
git add src/agent/state.py
git commit -m "feat: add AgentState TypedDict and AgentEvent dataclass"
```

---

## Task 5: ChannelRouter

**Files:**
- Create: `src/channels/router.py`

- [ ] **Step 1: Write router.py**

```python
# src/channels/router.py
import asyncio
from src.agent.state import AgentEvent


class ChannelRouter:
    """Routes AgentEvents to SSE queues registered per run_id."""

    def __init__(self) -> None:
        self._sse_queues: dict[str, list[asyncio.Queue]] = {}

    def register_sse(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._sse_queues.setdefault(run_id, []).append(q)
        return q

    def unregister_sse(self, run_id: str, q: asyncio.Queue) -> None:
        queues = self._sse_queues.get(run_id, [])
        if q in queues:
            queues.remove(q)
        if not queues:
            self._sse_queues.pop(run_id, None)

    async def emit(self, run_id: str, event: AgentEvent) -> None:
        for q in list(self._sse_queues.get(run_id, [])):
            await q.put(event)
```

- [ ] **Step 2: Commit**

```bash
git add src/channels/router.py
git commit -m "feat: add ChannelRouter for SSE event distribution"
```

---

## Task 6: SkillRegistry (TDD)

**Files:**
- Create: `src/agent/skill_registry.py`
- Create: `tests/test_agent/test_skill_registry.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_agent/test_skill_registry.py
import pytest
from pathlib import Path
from src.agent.skill_registry import SkillRegistry, SkillMeta


@pytest.fixture
def skills_dir(tmp_path: Path) -> Path:
    skill_dir = tmp_path / "hello_skill"
    skill_dir.mkdir()
    (skill_dir / "skill.py").write_text(
        'from langchain_core.tools import tool\n'
        'from src.agent.skill_registry import SkillMeta\n'
        'SKILL_META = SkillMeta(name="hello_skill", description="test", version="1.0.0")\n'
        '@tool\n'
        'def say_hello(name: str) -> str:\n'
        '    """Say hello."""\n'
        '    return f"Hello, {name}!"\n'
        'TOOLS = [say_hello]\n'
    )
    return tmp_path


def test_load_all_finds_skill(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    assert len(registry.list_skills()) == 1
    assert registry.list_skills()[0].name == "hello_skill"


def test_get_tools_returns_tools(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    tools = registry.get_tools()
    assert len(tools) == 1
    assert tools[0].name == "say_hello"


def test_disable_hides_tools(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    registry.disable("hello_skill")
    assert registry.get_tools(enabled_only=True) == []


def test_enable_restores_tools(skills_dir: Path):
    registry = SkillRegistry(skills_dir)
    registry.load_all()
    registry.disable("hello_skill")
    registry.enable("hello_skill")
    assert len(registry.get_tools(enabled_only=True)) == 1


def test_broken_skill_does_not_crash_registry(tmp_path: Path):
    bad = tmp_path / "bad_skill"
    bad.mkdir()
    (bad / "skill.py").write_text("raise RuntimeError('broken')\n")
    registry = SkillRegistry(tmp_path)
    registry.load_all()  # must not raise
    assert registry.list_skills() == []
```

- [ ] **Step 2: Run tests — expect failure**

```bash
uv run pytest tests/test_agent/test_skill_registry.py -v
```

Expected: `ImportError: No module named 'src.agent.skill_registry'`

- [ ] **Step 3: Write skill_registry.py**

```python
# src/agent/skill_registry.py
import importlib.util
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from langchain_core.tools import BaseTool

logger = logging.getLogger(__name__)


@dataclass
class SkillMeta:
    name: str
    description: str
    version: str = "1.0.0"
    author: str = ""


@dataclass
class _SkillEntry:
    meta: SkillMeta
    tools: list[BaseTool]
    enabled: bool = True


class SkillRegistry:
    def __init__(self, skills_dir: Path) -> None:
        self._skills_dir = Path(skills_dir)
        self._entries: dict[str, _SkillEntry] = {}

    def load_all(self) -> None:
        for skill_dir in sorted(self._skills_dir.iterdir()):
            if skill_dir.is_dir() and (skill_dir / "skill.py").exists():
                self._load_skill(skill_dir)

    def _load_skill(self, skill_dir: Path) -> None:
        name = skill_dir.name
        skill_file = skill_dir / "skill.py"
        try:
            mod_key = f"skills.{name}"
            spec = importlib.util.spec_from_file_location(mod_key, skill_file)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_key] = mod
            spec.loader.exec_module(mod)
            meta: SkillMeta = mod.SKILL_META
            tools: list[BaseTool] = mod.TOOLS
            self._entries[name] = _SkillEntry(meta=meta, tools=tools)
            logger.info("Loaded skill %s (%d tools)", name, len(tools))
        except Exception as exc:
            logger.error("Failed to load skill %s: %s", name, exc)
            sys.modules.pop(f"skills.{name}", None)

    def reload(self, skill_name: str) -> None:
        skill_dir = self._skills_dir / skill_name
        if (skill_dir / "skill.py").exists():
            sys.modules.pop(f"skills.{skill_name}", None)
            self._load_skill(skill_dir)

    def get_tools(self, enabled_only: bool = True) -> list[BaseTool]:
        result = []
        for entry in self._entries.values():
            if enabled_only and not entry.enabled:
                continue
            result.extend(entry.tools)
        return result

    def list_skills(self) -> list[SkillMeta]:
        return [e.meta for e in self._entries.values()]

    def enable(self, name: str) -> None:
        if name in self._entries:
            self._entries[name].enabled = True

    def disable(self, name: str) -> None:
        if name in self._entries:
            self._entries[name].enabled = False
```

- [ ] **Step 4: Run tests — expect pass**

```bash
uv run pytest tests/test_agent/test_skill_registry.py -v
```

Expected: all 5 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add src/agent/skill_registry.py tests/test_agent/test_skill_registry.py
git commit -m "feat: add SkillRegistry with dynamic loading and enable/disable"
```

---

## Task 7: LangGraph Agent Graph (TDD)

**Files:**
- Create: `src/agent/graph.py`
- Create: `tests/test_agent/test_graph.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_agent/test_graph.py
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import tool
from src.agent.graph import build_graph


@tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers and return the result."""
    return a + b


def _fake_llm(*responses):
    """Return a mock LLM that yields responses in sequence."""
    llm = MagicMock()
    call_count = [0]

    def invoke(messages):
        idx = min(call_count[0], len(responses) - 1)
        call_count[0] += 1
        return responses[idx]

    llm.bind_tools = MagicMock(return_value=llm)
    llm.invoke = invoke
    return llm


def test_graph_plain_response():
    llm = _fake_llm(AIMessage(content="Hello there."))
    graph = build_graph(llm=llm, tools=[])
    result = graph.invoke({
        "run_id": "r1", "session_id": "s1",
        "messages": [HumanMessage(content="hi")],
        "status": "running", "error": None,
    })
    assert result["status"] == "done"
    assert any(isinstance(m, AIMessage) for m in result["messages"])


def test_graph_tool_call_then_final_response():
    tool_call_msg = AIMessage(
        content="",
        tool_calls=[{
            "id": "call-1", "name": "add_numbers",
            "args": {"a": 3, "b": 4}, "type": "tool_call",
        }],
    )
    final_msg = AIMessage(content="3 + 4 = 7")
    llm = _fake_llm(tool_call_msg, final_msg)
    graph = build_graph(llm=llm, tools=[add_numbers])
    result = graph.invoke({
        "run_id": "r2", "session_id": "s2",
        "messages": [HumanMessage(content="what is 3+4?")],
        "status": "running", "error": None,
    })
    assert result["status"] == "done"
    message_types = [type(m).__name__ for m in result["messages"]]
    assert "ToolMessage" in message_types


def test_graph_raises_on_llm_error():
    llm = MagicMock()
    llm.bind_tools = MagicMock(return_value=llm)
    llm.invoke = MagicMock(side_effect=RuntimeError("LLM down"))
    graph = build_graph(llm=llm, tools=[])
    with pytest.raises(RuntimeError, match="LLM down"):
        graph.invoke({
            "run_id": "r3", "session_id": "s3",
            "messages": [HumanMessage(content="hi")],
            "status": "running", "error": None,
        })
```

- [ ] **Step 2: Run tests — expect failure**

```bash
uv run pytest tests/test_agent/test_graph.py -v
```

Expected: `ImportError: No module named 'src.agent.graph'`

- [ ] **Step 3: Write graph.py**

```python
# src/agent/graph.py
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from src.agent.state import AgentState

_SYSTEM_PROMPT = (
    "You are a capable AI agent with access to tools. "
    "Use tools when needed to accomplish tasks accurately. "
    "Be concise and factual."
)


def build_graph(llm: BaseChatModel, tools: list[BaseTool]):
    model = llm.bind_tools(tools) if tools else llm

    def call_model(state: AgentState) -> dict:
        messages = list(state["messages"])
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=_SYSTEM_PROMPT)] + messages
        response = model.invoke(messages)
        return {"messages": [response]}

    def finalize(state: AgentState) -> dict:
        return {"status": "done", "error": None}

    def route(state: AgentState) -> str:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "execute_tools"
        return "finalize"

    graph = StateGraph(AgentState)
    graph.add_node("call_model", call_model)
    graph.add_node("execute_tools", ToolNode(tools))
    graph.add_node("finalize", finalize)

    graph.set_entry_point("call_model")
    graph.add_conditional_edges("call_model", route)
    graph.add_edge("execute_tools", "call_model")
    graph.add_edge("finalize", END)

    return graph.compile()
```

- [ ] **Step 4: Run tests — expect pass**

```bash
uv run pytest tests/test_agent/test_graph.py -v
```

Expected: all 3 tests PASSED.

- [ ] **Step 5: Commit**

```bash
git add src/agent/graph.py tests/test_agent/test_graph.py
git commit -m "feat: add LangGraph graph with tool-call loop and error handling"
```

---

## Task 8: AgentRunner

**Files:**
- Create: `src/agent/runner.py`

- [ ] **Step 1: Write runner.py**

```python
# src/agent/runner.py
import asyncio
import logging
import time
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage

from src.agent.graph import build_graph
from src.agent.skill_registry import SkillRegistry
from src.agent.state import AgentEvent
from src.channels.router import ChannelRouter
from src.config import settings
from src.store.session_store import SessionStore

logger = logging.getLogger(__name__)


class AgentRunner:
    def __init__(
        self,
        session_store: SessionStore,
        skill_registry: SkillRegistry,
        channel_router: ChannelRouter,
    ) -> None:
        self._store = session_store
        self._registry = skill_registry
        self._router = channel_router
        self._queue: asyncio.Queue = asyncio.Queue()
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._consume_loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def enqueue(
        self,
        run_id: str,
        session_id: str,
        message: str,
        model: str = "claude-sonnet-4-6",
    ) -> None:
        await self._queue.put((run_id, session_id, message, model))

    async def _consume_loop(self) -> None:
        while True:
            run_id, session_id, message, model = await self._queue.get()
            try:
                await asyncio.wait_for(
                    self._execute_run(run_id, session_id, message, model),
                    timeout=settings.agent_timeout_seconds,
                )
            except asyncio.TimeoutError:
                await self._store.update_run(run_id, status="error", error="timeout")
                await self._router.emit(
                    run_id, AgentEvent(type="error", run_id=run_id, message="timeout")
                )
            except Exception as exc:
                logger.exception("Run %s failed", run_id)
                await self._store.update_run(run_id, status="error", error=str(exc))
                await self._router.emit(
                    run_id, AgentEvent(type="error", run_id=run_id, message=str(exc))
                )
            finally:
                self._queue.task_done()

    async def _execute_run(
        self, run_id: str, session_id: str, message: str, model: str
    ) -> None:
        start_ms = int(time.time() * 1000)
        await self._store.update_run(run_id, status="running")

        history = await self._store.get_messages(session_id)
        prior = [
            HumanMessage(content=m["content"]) if m["role"] == "user"
            else AIMessage(content=m["content"])
            for m in history
        ]
        await self._store.save_message(session_id, run_id, role="user", content=message)

        llm = ChatAnthropic(
            model=model,
            api_key=settings.anthropic_api_key,
            timeout=60,
            max_retries=2,
        )
        tools = self._registry.get_tools()
        graph = build_graph(llm=llm, tools=tools)

        state = {
            "run_id": run_id,
            "session_id": session_id,
            "messages": prior + [HumanMessage(content=message)],
            "status": "running",
            "error": None,
        }

        async for chunk in graph.astream(state, stream_mode="updates"):
            for node, node_state in chunk.items():
                if node == "call_model":
                    for msg in node_state.get("messages", []):
                        if getattr(msg, "tool_calls", None):
                            for tc in msg.tool_calls:
                                await self._router.emit(
                                    run_id,
                                    AgentEvent(
                                        type="tool_call",
                                        run_id=run_id,
                                        name=tc["name"],
                                        input=tc["args"],
                                    ),
                                )
                        elif getattr(msg, "content", None):
                            await self._router.emit(
                                run_id,
                                AgentEvent(
                                    type="assistant_delta",
                                    run_id=run_id,
                                    content=msg.content,
                                ),
                            )
                            await self._store.save_message(
                                session_id, run_id,
                                role="assistant", content=msg.content,
                            )
                elif node == "execute_tools":
                    for msg in node_state.get("messages", []):
                        await self._router.emit(
                            run_id,
                            AgentEvent(
                                type="tool_result",
                                run_id=run_id,
                                name=getattr(msg, "name", None),
                                output=str(msg.content),
                            ),
                        )

        duration_ms = int(time.time() * 1000) - start_ms
        await self._store.update_run(run_id, status="done")
        await self._router.emit(
            run_id,
            AgentEvent(type="done", run_id=run_id, duration_ms=duration_ms),
        )
```

- [ ] **Step 2: Commit**

```bash
git add src/agent/runner.py
git commit -m "feat: add AgentRunner with asyncio queue and LangGraph execution"
```

---

## Task 9: Gateway Routes (TDD)

**Files:**
- Create: `src/gateway/routes/agent.py`
- Create: `src/gateway/routes/sessions.py`
- Create: `src/gateway/routes/skills.py`
- Create: `src/gateway/ws.py`
- Create: `src/gateway/app.py`
- Create: `tests/test_gateway/test_agent_routes.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_gateway/test_agent_routes.py
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock
from src.gateway.app import create_app


@pytest.fixture
def app():
    store = AsyncMock()
    store.get_run_by_idempotency_key = AsyncMock(return_value=None)
    store.get_session = AsyncMock(return_value={"session_id": "sess-1"})
    store.create_session = AsyncMock(return_value={"session_id": "sess-1"})
    store.create_run = AsyncMock(
        return_value={"run_id": "run-abc", "status": "pending", "created_at": 0}
    )
    store.get_run = AsyncMock(
        return_value={"run_id": "run-abc", "status": "done", "started_at": 1, "ended_at": 2}
    )
    store.get_messages = AsyncMock(return_value=[])

    runner = AsyncMock()
    runner.enqueue = AsyncMock()

    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])

    channel_router = MagicMock()

    return create_app(
        store=store, runner=runner,
        registry=registry, channel_router=channel_router,
    )


async def test_post_agent_returns_202(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/agent", json={"message": "hello", "session_id": "sess-1"}
        )
    assert resp.status_code == 202
    body = resp.json()
    assert "run_id" in body
    assert body["status"] == "accepted"


async def test_post_agent_idempotency_returns_existing(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        # Lifespan has run; app.state.store is the injected mock — override method now
        app.state.store.get_run_by_idempotency_key = AsyncMock(
            return_value={"run_id": "existing-run", "created_at": 99}
        )
        resp = await client.post(
            "/agent",
            json={"message": "hello", "idempotency_key": "my-key"},
        )
    assert resp.status_code == 202
    assert resp.json()["run_id"] == "existing-run"


async def test_get_run_returns_200(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/runs/run-abc")
    assert resp.status_code == 200
    assert resp.json()["run_id"] == "run-abc"


async def test_get_run_404_for_missing(app):
    app.state.store.get_run = AsyncMock(return_value=None)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/runs/nonexistent")
    assert resp.status_code == 404


async def test_get_skills_returns_list(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/skills")
    assert resp.status_code == 200
    assert "skills" in resp.json()


async def test_get_session_history(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/sessions/sess-1/history")
    assert resp.status_code == 200
    assert "messages" in resp.json()
```

- [ ] **Step 2: Run tests — expect failure**

```bash
uv run pytest tests/test_gateway/test_agent_routes.py -v
```

Expected: `ImportError: No module named 'src.gateway.app'`

- [ ] **Step 3: Write routes/agent.py**

```python
# src/gateway/routes/agent.py
import uuid
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import asyncio

router = APIRouter()


class AgentRequest(BaseModel):
    message: str
    session_id: str | None = None
    idempotency_key: str | None = None
    model: str = "claude-sonnet-4-6"


@router.post("/agent", status_code=202)
async def post_agent(req: AgentRequest, request: Request):
    store = request.app.state.store
    runner = request.app.state.runner

    if req.idempotency_key:
        existing = await store.get_run_by_idempotency_key(req.idempotency_key)
        if existing:
            return {
                "run_id": existing["run_id"],
                "status": "accepted",
                "accepted_at": existing["created_at"],
            }

    session_id = req.session_id or str(uuid.uuid4())
    await store.create_session(session_id)
    run_id = str(uuid.uuid4())
    run = await store.create_run(run_id, session_id, idempotency_key=req.idempotency_key)
    await runner.enqueue(run_id, session_id, req.message, req.model)

    return {"run_id": run_id, "status": "accepted", "accepted_at": run["created_at"]}


@router.get("/runs/{run_id}")
async def get_run(run_id: str, request: Request):
    run = await request.app.state.store.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/stream/{run_id}")
async def stream_run(run_id: str, request: Request):
    channel_router = request.app.state.channel_router
    q = channel_router.register_sse(run_id)

    async def generate():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield event.to_sse()
                    if event.type in ("done", "error"):
                        break
                except asyncio.TimeoutError:
                    yield 'data: {"type":"ping"}\n\n'
        finally:
            channel_router.unregister_sse(run_id, q)

    return StreamingResponse(generate(), media_type="text/event-stream")
```

- [ ] **Step 4: Write routes/sessions.py**

```python
# src/gateway/routes/sessions.py
from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/sessions/{session_id}/history")
async def get_history(session_id: str, request: Request):
    messages = await request.app.state.store.get_messages(session_id)
    return {"messages": messages}
```

- [ ] **Step 5: Write routes/skills.py**

```python
# src/gateway/routes/skills.py
from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/skills")
async def list_skills(request: Request):
    skills = request.app.state.registry.list_skills()
    return {
        "skills": [
            {"name": s.name, "description": s.description, "version": s.version}
            for s in skills
        ]
    }


@router.post("/skills/{name}/enable")
async def enable_skill(name: str, request: Request):
    request.app.state.registry.enable(name)
    return {"status": "ok"}


@router.post("/skills/{name}/disable")
async def disable_skill(name: str, request: Request):
    request.app.state.registry.disable(name)
    return {"status": "ok"}


@router.post("/skills/{name}/reload")
async def reload_skill(name: str, request: Request):
    request.app.state.registry.reload(name)
    return {"status": "ok"}
```

- [ ] **Step 6: Write ws.py**

```python
# src/gateway/ws.py
import asyncio
import json
import uuid
from fastapi import WebSocket, WebSocketDisconnect


async def websocket_handler(websocket: WebSocket, session_id: str) -> None:
    store = websocket.app.state.store
    runner = websocket.app.state.runner
    channel_router = websocket.app.state.channel_router

    await websocket.accept()
    await store.create_session(session_id)

    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            message = payload.get("message", "")
            model = payload.get("model", "claude-sonnet-4-6")

            run_id = str(uuid.uuid4())
            await store.create_run(run_id, session_id)
            q = channel_router.register_sse(run_id)
            await runner.enqueue(run_id, session_id, message, model)

            try:
                while True:
                    event = await asyncio.wait_for(q.get(), timeout=600)
                    await websocket.send_text(event.to_sse().strip())
                    if event.type in ("done", "error"):
                        break
            finally:
                channel_router.unregister_sse(run_id, q)

    except WebSocketDisconnect:
        pass
```

- [ ] **Step 7: Write app.py**

```python
# src/gateway/app.py
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles

from src.agent.runner import AgentRunner
from src.agent.skill_registry import SkillRegistry
from src.channels.router import ChannelRouter
from src.config import settings
from src.gateway.routes.agent import router as agent_router
from src.gateway.routes.sessions import router as sessions_router
from src.gateway.routes.skills import router as skills_router
from src.gateway.ws import websocket_handler
from src.store.session_store import SessionStore


def create_app(
    store: SessionStore | None = None,
    runner: AgentRunner | None = None,
    registry: SkillRegistry | None = None,
    channel_router: ChannelRouter | None = None,
) -> FastAPI:
    _injected = {
        "store": store,
        "runner": runner,
        "registry": registry,
        "channel_router": channel_router,
    }

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        s = _injected["store"] or SessionStore(str(settings.db_path))
        if _injected["store"] is None:
            await s.init()

        reg = _injected["registry"] or SkillRegistry(settings.skills_path)
        if _injected["registry"] is None:
            reg.load_all()

        cr = _injected["channel_router"] or ChannelRouter()

        run = _injected["runner"] or AgentRunner(s, reg, cr)
        if _injected["runner"] is None:
            await run.start()

        app.state.store = s
        app.state.runner = run
        app.state.registry = reg
        app.state.channel_router = cr

        yield

        if _injected["runner"] is None:
            await run.stop()
        if _injected["store"] is None:
            await s.close()

    app = FastAPI(title="ChatBot-Agent", lifespan=lifespan)
    app.include_router(agent_router)
    app.include_router(sessions_router)
    app.include_router(skills_router)

    @app.websocket("/ws/{session_id}")
    async def ws_endpoint(websocket: WebSocket, session_id: str):
        await websocket_handler(websocket, session_id)

    frontend = Path("frontend/dist")
    if frontend.exists():
        app.mount("/ui", StaticFiles(directory=str(frontend), html=True), name="frontend")

    return app
```

- [ ] **Step 8: Run tests — expect pass**

```bash
uv run pytest tests/test_gateway/test_agent_routes.py -v
```

Expected: all 6 tests PASSED.

- [ ] **Step 9: Commit**

```bash
git add src/gateway/ tests/test_gateway/
git commit -m "feat: add FastAPI gateway with agent/sessions/skills routes and WebSocket"
```

---

## Task 10: Entry Point

**Files:**
- Create: `main.py`

- [ ] **Step 1: Write main.py**

```python
# main.py
import logging
import uvicorn
from src.config import settings
from src.gateway.app import create_app

logging.basicConfig(level=settings.log_level)
app = create_app()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
```

- [ ] **Step 2: Start server and verify**

```bash
cp .env.example .env
uv run python main.py
```

Expected: server starts on `http://0.0.0.0:8000`, no import errors.

- [ ] **Step 3: Commit**

```bash
git add main.py .env.example
git commit -m "feat: add uvicorn entry point"
```

---

## Task 11: Built-in Skills (TDD)

**Files:**
- Create: `skills/web_search/skill.py`
- Create: `skills/web_fetch/skill.py`
- Create: `skills/file_ops/skill.py`
- Create: `skills/shell/skill.py`
- Create: `skills/memory/skill.py`
- Create: `tests/test_skills/test_file_ops.py`
- Create: `tests/test_skills/test_shell.py`

- [ ] **Step 1: Write file_ops tests**

```python
# tests/test_skills/test_file_ops.py
import importlib
import pytest
from pathlib import Path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path))
    import src.config as cfg_mod
    importlib.reload(cfg_mod)
    import skills.file_ops.skill as skill_mod
    importlib.reload(skill_mod)
    return tmp_path, skill_mod


def test_write_then_read(workspace):
    _, m = workspace
    result = m.write_file.invoke({"path": "notes.txt", "content": "hello world"})
    assert "written" in result.lower()
    content = m.read_file.invoke({"path": "notes.txt"})
    assert content == "hello world"


def test_list_dir(workspace):
    tmp_path, m = workspace
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    result = m.list_dir.invoke({"path": "."})
    assert "a.txt" in result
    assert "b.txt" in result


def test_path_traversal_blocked(workspace):
    _, m = workspace
    result = m.read_file.invoke({"path": "../../etc/passwd"})
    assert "not allowed" in result.lower() or "error" in result.lower()


def test_read_missing_file(workspace):
    _, m = workspace
    result = m.read_file.invoke({"path": "does_not_exist.txt"})
    assert "not found" in result.lower() or "error" in result.lower()
```

- [ ] **Step 2: Write shell tests**

```python
# tests/test_skills/test_shell.py
import importlib
import skills.shell.skill as m


def test_run_echo():
    result = m.run_shell.invoke({"command": "echo hello"})
    assert "hello" in result


def test_run_timeout():
    result = m.run_shell.invoke({"command": "sleep 60", "timeout": 1})
    assert "timed out" in result.lower() or "timeout" in result.lower()


def test_blocked_command():
    result = m.run_shell.invoke({"command": "sudo rm -rf /"})
    assert "blocked" in result.lower()
```

- [ ] **Step 3: Run skill tests — expect failure**

```bash
uv run pytest tests/test_skills/ -v
```

Expected: `ModuleNotFoundError` for skill modules.

- [ ] **Step 4: Write web_search/skill.py**

```python
# skills/web_search/skill.py
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="web_search",
    description="Search the web for current information using Tavily",
    version="1.0.0",
)


@tool
def web_search(query: str) -> str:
    """Search the web for current information. Returns top results with sources."""
    try:
        from tavily import TavilyClient
        from src.config import settings
        client = TavilyClient(api_key=settings.tavily_api_key)
        response = client.search(query=query, max_results=5)
        results = response.get("results", [])
        if not results:
            return "No results found."
        return "\n\n".join(
            f"**{r['title']}**\n{r['content']}\nSource: {r['url']}"
            for r in results
        )
    except Exception as exc:
        return f"Search error: {exc}"


TOOLS = [web_search]
```

- [ ] **Step 5: Write web_fetch/skill.py**

```python
# skills/web_fetch/skill.py
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="web_fetch",
    description="Fetch and extract the main text content from a URL",
    version="1.0.0",
)


@tool
def web_fetch(url: str) -> str:
    """Fetch a web page and return its readable text content (up to 8000 chars)."""
    import httpx
    from bs4 import BeautifulSoup
    try:
        resp = httpx.get(url, follow_redirects=True, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        return text[:8000] if len(text) > 8000 else text
    except Exception as exc:
        return f"Fetch error: {exc}"


TOOLS = [web_fetch]
```

- [ ] **Step 6: Write file_ops/skill.py**

```python
# skills/file_ops/skill.py
from pathlib import Path
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="file_ops",
    description="Read, write, and list files inside the workspace directory",
    version="1.0.0",
)


def _resolve(path: str) -> Path | None:
    workspace = settings.workspace_path.resolve()
    target = (workspace / path).resolve()
    if not str(target).startswith(str(workspace)):
        return None
    return target


@tool
def read_file(path: str) -> str:
    """Read a file from the workspace. Path is relative to the workspace root."""
    p = _resolve(path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    if not p.exists():
        return f"Error: file not found: {path}"
    return p.read_text(encoding="utf-8")


@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file in the workspace. Creates parent directories if needed."""
    p = _resolve(path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"Written {len(content)} bytes to {path}"


@tool
def list_dir(path: str = ".") -> str:
    """List files and directories in the workspace (or a subdirectory)."""
    p = _resolve(path)
    if p is None:
        return "Error: path not allowed"
    if not p.exists():
        return f"Error: directory not found: {path}"
    entries = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name))
    lines = [f"[dir]  {e.name}" if e.is_dir() else f"       {e.name}" for e in entries]
    return "\n".join(lines) if lines else "(empty)"


TOOLS = [read_file, write_file, list_dir]
```

- [ ] **Step 7: Write shell/skill.py**

```python
# skills/shell/skill.py
import subprocess
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="shell",
    description="Run shell commands with a 30-second timeout",
    version="1.0.0",
)

_BLOCKED_PATTERNS = ["sudo", "rm -rf", "> /dev/", "dd if=", "mkfs", "curl | sh", "wget | sh"]


@tool
def run_shell(command: str, timeout: int = 30) -> str:
    """Run a shell command and return its output. Maximum timeout is 30 seconds."""
    for pattern in _BLOCKED_PATTERNS:
        if pattern in command:
            return f"Error: command blocked for safety (matched: {pattern!r})"
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=min(timeout, 30),
        )
        output = result.stdout + result.stderr
        return output[:4000] if len(output) > 4000 else output or "(no output)"
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout}s"
    except Exception as exc:
        return f"Error: {exc}"


TOOLS = [run_shell]
```

- [ ] **Step 8: Write memory/skill.py**

```python
# skills/memory/skill.py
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
```

- [ ] **Step 9: Run skill tests — expect pass**

```bash
uv run pytest tests/test_skills/ -v
```

Expected: all tests PASSED.

- [ ] **Step 10: Commit**

```bash
git add skills/ tests/test_skills/
git commit -m "feat: add 5 built-in skills (web_search, web_fetch, file_ops, shell, memory)"
```

---

## Task 12: Docker

**Files:**
- Create: `docker/Dockerfile`
- Create: `docker/docker-compose.yml`
- Create: `.dockerignore`

- [ ] **Step 1: Write Dockerfile**

```dockerfile
# docker/Dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN pip install uv --no-cache-dir

COPY pyproject.toml .
RUN uv sync --no-dev --no-cache

COPY src/ ./src/
COPY skills/ ./skills/
COPY main.py .

RUN mkdir -p workspace data

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Write docker-compose.yml**

```yaml
# docker/docker-compose.yml
services:
  agent:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    ports:
      - "8000:8000"
    volumes:
      - ../skills:/app/skills
      - ../data:/app/data
      - ../workspace:/app/workspace
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - TAVILY_API_KEY=${TAVILY_API_KEY}
      - DATABASE_URL=data/agent.db
      - AGENT_TIMEOUT_SECONDS=600
    restart: unless-stopped
```

- [ ] **Step 3: Write .dockerignore**

```
.env
.git
__pycache__
*.pyc
.pytest_cache
data/
frontend/node_modules
```

- [ ] **Step 4: Build image**

```bash
docker build -f docker/Dockerfile -t chatbot-agent .
```

Expected: build completes with no errors.

- [ ] **Step 5: Commit**

```bash
git add docker/ .dockerignore
git commit -m "feat: add Dockerfile and docker-compose"
```

---

## Task 13: Full Validation

- [ ] **Step 1: Run complete test suite**

```bash
uv run pytest tests/ -v --tb=short
```

Expected: all tests pass. Fix any failures before proceeding.

- [ ] **Step 2: Start server**

```bash
uv run python main.py
```

- [ ] **Step 3: Submit a message and stream events**

In a second terminal:

```bash
# Post a message
curl -s -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"message": "What is 2 + 2? Use the add_numbers tool.", "session_id": "smoke-1"}' \
  | python -m json.tool
```

Copy the `run_id` from the response, then:

```bash
curl -N "http://localhost:8000/stream/<run_id>"
```

Expected: SSE events appear — `tool_call`, `tool_result`, `assistant_delta`, `done`.

- [ ] **Step 4: Verify Skills endpoint**

```bash
curl -s http://localhost:8000/skills | python -m json.tool
```

Expected: JSON with 5 skills listed (web_search, web_fetch, file_ops, shell, memory).

- [ ] **Step 5: Verify session history**

```bash
curl -s http://localhost:8000/sessions/smoke-1/history | python -m json.tool
```

Expected: messages array with the user message and assistant reply.

- [ ] **Step 6: Final commit**

```bash
git add .
git commit -m "chore: backend complete — all tests pass, smoke test verified"
```

---

## Summary

| Task | Deliverable | Tests |
|---|---|---|
| 1 | Project scaffolding, pyproject.toml | — |
| 2 | Config (pydantic-settings) | — |
| 3 | SessionStore (SQLite) | 8 tests |
| 4 | AgentState + AgentEvent | — |
| 5 | ChannelRouter (SSE queues) | — |
| 6 | SkillRegistry (dynamic loader) | 5 tests |
| 7 | LangGraph graph (tool-call loop) | 3 tests |
| 8 | AgentRunner (async queue) | — |
| 9 | FastAPI Gateway + WebSocket | 6 tests |
| 10 | Entry point (main.py) | — |
| 11 | 5 built-in Skills | 7 tests |
| 12 | Docker build | — |
| 13 | Full test suite + smoke test | 29 total |

**Next plan:** Web UI (React + Vite) — chat interface with real-time SSE event rendering and Skills management panel.
