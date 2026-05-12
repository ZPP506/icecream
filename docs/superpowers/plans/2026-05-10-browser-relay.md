# Browser-Relay Architecture Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Connector→Cloud reverse WebSocket tunnel with a Browser-Relay model where the browser acts as the middleman: Cloud sends `tool_invoke` over a relay WS → Browser calls `127.0.0.1:8787/invoke` → Browser sends `tool_result` back.

**Architecture:** The existing REST+SSE chat flow is untouched. A new dedicated `/ws/relay/{session_id}` WebSocket endpoint handles only tool relaying. The Local Connector becomes a simple local HTTP server with no outbound connections.

**Tech Stack:** Python/FastAPI (backend), TypeScript/React (frontend), aiosqlite (store), asyncio Futures for request/response pairing.

---

## File Map

| Action | File | Responsibility |
|--------|------|----------------|
| **Create** | `src/gateway/browser_relay.py` | session→WS registry, Future-based invoke/result pairing |
| **Create** | `src/gateway/ws_relay.py` | `/ws/relay/{session_id}` endpoint |
| **Create** | `frontend/src/hooks/useLocalRelay.ts` | browser relay hook: opens WS, handles tool_invoke, calls 127.0.0.1 |
| **Modify** | `src/gateway/app.py` | wire BrowserRelay + ws_relay router, remove old connector WS |
| **Modify** | `src/gateway/routes/connector.py` | keep only `/connector/status`; remove devices/bind/nonce routes |
| **Modify** | `skills/local_proxy/skill.py` | use BrowserRelay instead of ConnectorRouter + session_store lookup |
| **Modify** | `src/connector/app.py` | remove TunnelClient; add `POST /invoke` |
| **Modify** | `src/store/runtime.py` | remove (no longer needed by local_proxy) |
| **Modify** | `src/store/schema.sql` | remove connector_devices, session_connector_binding, connector_bind_nonces |
| **Modify** | `src/store/session_store.py` | remove all connector-related methods |
| **Modify** | `src/config.py` | remove connector tunnel settings |
| **Modify** | `frontend/src/api/client.ts` | remove bind/nonce/install-info calls; add local health probe |
| **Modify** | `frontend/src/components/layout/AppLayout.tsx` | mount useLocalRelay |
| **Modify** | `frontend/src/components/layout/ConnectorBanner.tsx` | probe 127.0.0.1 directly |
| **Modify** | `frontend/src/components/install/LocalBackendDetector.tsx` | probe 127.0.0.1 directly |
| **Modify** | `frontend/src/components/install/InstallPage.tsx` | remove bind button; simplify |
| **Modify** | `packaging/mac/install.sh` | remove CONNECTOR_TOKEN / CONNECTOR_WS_URL vars |
| **Modify** | `packaging/linux/install.sh` | remove CONNECTOR_TOKEN / CONNECTOR_WS_URL vars |
| **Modify** | `packaging/windows/installer.iss` | remove token env vars |
| **Delete** | `src/gateway/ws_connector.py` | no longer needed |
| **Delete** | `src/connector/tunnel_client.py` | no longer needed |
| **Delete** | `src/connector/auth.py` | no longer needed |
| **Modify** | `tests/test_gateway/test_connector.py` | rewrite for new /connector/status only |
| **Modify** | `tests/test_store/test_session_store.py` | remove connector-related test cases |

---

## Task 1: Create `src/gateway/browser_relay.py`

**Files:**
- Create: `src/gateway/browser_relay.py`
- Test: `tests/test_gateway/test_browser_relay.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_gateway/test_browser_relay.py
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from src.gateway.browser_relay import BrowserRelay

pytestmark = pytest.mark.anyio


async def test_invoke_tool_no_browser():
    relay = BrowserRelay()
    result = await relay.invoke_tool("sess-1", "run_shell", {"command": "ls"})
    assert result["ok"] is False
    assert "not connected" in result["error"].lower()


async def test_invoke_tool_sends_and_receives():
    relay = BrowserRelay()
    ws = AsyncMock()

    await relay.register("sess-1", ws)

    async def fake_result():
        await asyncio.sleep(0)
        # Simulate browser sending tool_result
        # Find the request_id from what was sent
        call_args = ws.send_text.call_args[0][0]
        import json
        payload = json.loads(call_args)
        relay.handle_tool_result({
            "type": "tool_result",
            "request_id": payload["request_id"],
            "ok": True,
            "output": "file contents",
        })

    asyncio.create_task(fake_result())
    result = await relay.invoke_tool("sess-1", "read_file", {"path": "test.txt"})
    assert result["ok"] is True
    assert result["output"] == "file contents"


async def test_invoke_tool_timeout():
    relay = BrowserRelay()
    ws = AsyncMock()
    await relay.register("sess-1", ws)
    result = await relay.invoke_tool("sess-1", "run_shell", {"command": "sleep 99"}, timeout_s=0.05)
    assert result["ok"] is False
    assert "timed out" in result["error"]


async def test_unregister_clears_session():
    relay = BrowserRelay()
    ws = AsyncMock()
    await relay.register("sess-1", ws)
    assert relay.is_connected("sess-1")
    await relay.unregister("sess-1")
    assert not relay.is_connected("sess-1")


async def test_global_set_get():
    from src.gateway.browser_relay import set_browser_relay, get_browser_relay
    relay = BrowserRelay()
    set_browser_relay(relay)
    assert get_browser_relay() is relay
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent
uv run pytest tests/test_gateway/test_browser_relay.py -v 2>&1 | head -20
```

Expected: `ModuleNotFoundError` or `ImportError` for `browser_relay`.

- [ ] **Step 3: Implement `src/gateway/browser_relay.py`**

```python
# src/gateway/browser_relay.py
import asyncio
import json
import uuid

from fastapi import WebSocket


class BrowserRelay:
    def __init__(self) -> None:
        self._sessions: dict[str, WebSocket] = {}
        self._pending: dict[str, asyncio.Future] = {}

    async def register(self, session_id: str, ws: WebSocket) -> None:
        self._sessions[session_id] = ws

    async def unregister(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def handle_tool_result(self, payload: dict) -> None:
        request_id = payload.get("request_id", "")
        fut = self._pending.pop(request_id, None)
        if fut and not fut.done():
            fut.set_result(payload)

    async def invoke_tool(
        self,
        session_id: str,
        tool_name: str,
        arguments: dict,
        timeout_s: float = 35.0,
    ) -> dict:
        ws = self._sessions.get(session_id)
        if ws is None:
            return {
                "ok": False,
                "error": (
                    "Browser relay not connected for this session. "
                    "Keep the web page open to use local tools."
                ),
            }
        request_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        self._pending[request_id] = fut

        await ws.send_text(
            json.dumps(
                {
                    "type": "tool_invoke",
                    "request_id": request_id,
                    "tool": tool_name,
                    "arguments": arguments,
                }
            )
        )
        try:
            return await asyncio.wait_for(fut, timeout=timeout_s)
        except asyncio.TimeoutError:
            self._pending.pop(request_id, None)
            return {"ok": False, "error": f"Local tool '{tool_name}' timed out"}

    def is_connected(self, session_id: str) -> bool:
        return session_id in self._sessions


_relay: BrowserRelay | None = None


def set_browser_relay(relay: BrowserRelay) -> None:
    global _relay
    _relay = relay


def get_browser_relay() -> BrowserRelay | None:
    return _relay
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
uv run pytest tests/test_gateway/test_browser_relay.py -v
```

Expected: all 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/gateway/browser_relay.py tests/test_gateway/test_browser_relay.py
git commit -m "feat: add BrowserRelay for session→WS tool invoke/result pairing"
```

---

## Task 2: Create `src/gateway/ws_relay.py`

**Files:**
- Create: `src/gateway/ws_relay.py`
- Test: `tests/test_gateway/test_ws_relay.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_gateway/test_ws_relay.py
import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.gateway.ws_relay import router

pytestmark = pytest.mark.anyio


@pytest.fixture
def relay_app():
    relay = BrowserRelay()
    set_browser_relay(relay)
    app = FastAPI()
    app.include_router(router)
    app.state.relay = relay
    return app, relay


def test_relay_ws_registers_and_routes_tool_result(relay_app):
    app, relay = relay_app
    with TestClient(app) as client:
        with client.websocket_connect("/ws/relay/sess-x") as ws:
            assert relay.is_connected("sess-x")
            # Send a tool_result
            ws.send_text(json.dumps({
                "type": "tool_result",
                "request_id": "req-123",
                "ok": True,
                "output": "hello",
            }))
    # After disconnect, session is unregistered
    assert not relay.is_connected("sess-x")
```

- [ ] **Step 2: Run test to confirm it fails**

```bash
uv run pytest tests/test_gateway/test_ws_relay.py -v 2>&1 | head -20
```

Expected: `ModuleNotFoundError` for `ws_relay`.

- [ ] **Step 3: Implement `src/gateway/ws_relay.py`**

```python
# src/gateway/ws_relay.py
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.gateway.browser_relay import get_browser_relay

router = APIRouter()


@router.websocket("/ws/relay/{session_id}")
async def relay_ws(websocket: WebSocket, session_id: str) -> None:
    relay = get_browser_relay()
    if relay is None:
        await websocket.close(code=1011)
        return

    await websocket.accept()
    await relay.register(session_id, websocket)

    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            if payload.get("type") == "tool_result":
                relay.handle_tool_result(payload)
    except WebSocketDisconnect:
        pass
    finally:
        await relay.unregister(session_id)
```

- [ ] **Step 4: Run test to confirm it passes**

```bash
uv run pytest tests/test_gateway/test_ws_relay.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/gateway/ws_relay.py tests/test_gateway/test_ws_relay.py
git commit -m "feat: add /ws/relay/{session_id} WebSocket endpoint for browser tool relay"
```

---

## Task 3: Update `skills/local_proxy/skill.py`

**Files:**
- Modify: `skills/local_proxy/skill.py`
- Test: `tests/test_agent/test_local_proxy_skill.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_agent/test_local_proxy_skill.py
import pytest
from unittest.mock import AsyncMock, patch
from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.agent.run_context import set_current_session_id, reset_current_session_id

pytestmark = pytest.mark.anyio


async def test_invoke_without_relay_returns_error():
    set_browser_relay(None)
    from skills.local_proxy.skill import _invoke
    result = await _invoke("run_shell", {"command": "ls"})
    assert "not initialized" in result.lower()


async def test_invoke_without_session_returns_error():
    relay = BrowserRelay()
    set_browser_relay(relay)
    import contextvars
    # No session set — get_current_session_id() returns None
    from skills.local_proxy.skill import _invoke
    result = await _invoke("run_shell", {"command": "ls"})
    assert "session" in result.lower()


async def test_invoke_routes_through_relay():
    relay = BrowserRelay()
    relay.invoke_tool = AsyncMock(return_value={"ok": True, "output": "result-text"})
    set_browser_relay(relay)

    token = set_current_session_id("sess-relay")
    try:
        from importlib import reload
        import skills.local_proxy.skill as m
        reload(m)
        result = await m._invoke("run_shell", {"command": "ls"})
    finally:
        reset_current_session_id(token)

    assert result == "result-text"
    relay.invoke_tool.assert_called_once_with("sess-relay", "run_shell", {"command": "ls"})


async def test_invoke_relay_error_propagates():
    relay = BrowserRelay()
    relay.invoke_tool = AsyncMock(return_value={"ok": False, "error": "timed out"})
    set_browser_relay(relay)

    token = set_current_session_id("sess-err")
    try:
        from importlib import reload
        import skills.local_proxy.skill as m
        reload(m)
        result = await m._invoke("run_shell", {"command": "ls"})
    finally:
        reset_current_session_id(token)

    assert "timed out" in result
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/test_agent/test_local_proxy_skill.py -v 2>&1 | head -30
```

- [ ] **Step 3: Rewrite `skills/local_proxy/skill.py`**

```python
# skills/local_proxy/skill.py
from langchain_core.tools import tool

from src.agent.run_context import get_current_session_id
from src.agent.skill_registry import SkillMeta
from src.gateway.browser_relay import get_browser_relay

SKILL_META = SkillMeta(
    name="local_proxy",
    description="Proxy local-only tools to Local Connector via browser relay",
    version="2.0.0",
)


async def _invoke(tool_name: str, arguments: dict) -> str:
    relay = get_browser_relay()
    if relay is None:
        return "Error: browser relay not initialized"
    session_id = get_current_session_id()
    if not session_id:
        return "Error: missing session context for local relay"
    resp = await relay.invoke_tool(session_id, tool_name, arguments)
    if resp.get("ok"):
        return str(resp.get("output", ""))
    return f"Error: {resp.get('error', 'local tool failed')}"


@tool
async def read_file(path: str) -> str:
    """Read a local file through Local Connector."""
    return await _invoke("read_file", {"path": path})


@tool
async def write_file(path: str, content: str) -> str:
    """Write a local file through Local Connector."""
    return await _invoke("write_file", {"path": path, "content": content})


@tool
async def list_dir(path: str = ".") -> str:
    """List a local directory through Local Connector."""
    return await _invoke("list_dir", {"path": path})


@tool
async def run_shell(command: str, timeout: int = 30) -> str:
    """Run a local shell command through Local Connector."""
    return await _invoke("run_shell", {"command": command, "timeout": timeout})


@tool
async def create_reminder(message: str, when_iso: str) -> str:
    """Create a local reminder through Local Connector."""
    return await _invoke("create_reminder", {"message": message, "when_iso": when_iso})


@tool
async def list_reminders() -> str:
    """List local reminders through Local Connector."""
    return await _invoke("list_reminders", {})


@tool
async def delete_reminder(reminder_id: str) -> str:
    """Delete a local reminder through Local Connector."""
    return await _invoke("delete_reminder", {"reminder_id": reminder_id})


TOOLS = [
    read_file,
    write_file,
    list_dir,
    run_shell,
    create_reminder,
    list_reminders,
    delete_reminder,
]
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
uv run pytest tests/test_agent/test_local_proxy_skill.py -v
```

- [ ] **Step 5: Commit**

```bash
git add skills/local_proxy/skill.py tests/test_agent/test_local_proxy_skill.py
git commit -m "feat: local_proxy uses BrowserRelay instead of ConnectorRouter+store binding"
```

---

## Task 4: Update `src/gateway/app.py`

**Files:**
- Modify: `src/gateway/app.py`

- [ ] **Step 1: Read the current lifespan and imports** (already done above — use the content from Task setup)

- [ ] **Step 2: Rewrite `src/gateway/app.py`**

Replace the entire file:

```python
# src/gateway/app.py
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.agent.runner import AgentRunner
from src.agent.skill_registry import SkillRegistry
from src.channels.router import ChannelRouter
from src.config import settings
from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.gateway.routes.agent import router as agent_router
from src.gateway.routes.connector import router as connector_status_router
from src.gateway.routes.health import router as health_router
from src.gateway.routes.sessions import router as sessions_router
from src.gateway.routes.setup import router as setup_router
from src.gateway.routes.skills import router as skills_router
from src.gateway.ws_relay import router as relay_ws_router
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

        relay = BrowserRelay()
        set_browser_relay(relay)

        app.state.store = s
        app.state.runner = run
        app.state.registry = reg
        app.state.channel_router = cr
        app.state.relay = relay

        yield

        if _injected["runner"] is None:
            await run.stop()
        if _injected["store"] is None:
            await s.close()

    app = FastAPI(title="ChatBot-Agent", lifespan=lifespan)

    if store is not None:
        app.state.store = store
    if runner is not None:
        app.state.runner = runner
    if registry is not None:
        app.state.registry = registry
    if channel_router is not None:
        app.state.channel_router = channel_router

    app.include_router(health_router)
    app.include_router(agent_router)
    app.include_router(sessions_router)
    app.include_router(setup_router)
    app.include_router(skills_router)
    app.include_router(connector_status_router)
    app.include_router(relay_ws_router)

    _bundle = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(".")
    frontend = _bundle / "frontend/dist"
    if frontend.exists():
        app.mount("/ui/assets", StaticFiles(directory=str(frontend / "assets")), name="frontend-assets")

        @app.get("/ui")
        @app.get("/ui/{path:path}")
        async def serve_spa(path: str = "") -> FileResponse:
            return FileResponse(str(frontend / "index.html"))

    return app
```

- [ ] **Step 3: Verify existing gateway tests still pass**

```bash
uv run pytest tests/test_gateway/test_health.py tests/test_gateway/test_agent_routes.py -v
```

Expected: PASS (no connector tests yet — those come in Task 8).

- [ ] **Step 4: Commit**

```bash
git add src/gateway/app.py
git commit -m "feat: wire BrowserRelay into gateway app, remove old ConnectorRouter"
```

---

## Task 5: Simplify `src/gateway/routes/connector.py`

**Files:**
- Modify: `src/gateway/routes/connector.py`

- [ ] **Step 1: Replace with minimal /connector/status only**

```python
# src/gateway/routes/connector.py
from fastapi import APIRouter, Request

from src.gateway.browser_relay import get_browser_relay

router = APIRouter(prefix="/connector")


@router.get("/status")
async def connector_status(request: Request, session_id: str | None = None):
    relay = get_browser_relay()
    connected = (
        relay is not None
        and session_id is not None
        and relay.is_connected(session_id)
    )
    return {"connected": connected, "session_id": session_id}
```

- [ ] **Step 2: Rewrite `tests/test_gateway/test_connector.py`**

```python
# tests/test_gateway/test_connector.py
import pytest
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport

from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.gateway.routes.connector import router as connector_router

pytestmark = pytest.mark.anyio


@pytest.fixture
def app():
    relay = BrowserRelay()
    set_browser_relay(relay)
    a = FastAPI()
    a.include_router(connector_router)
    return a, relay


async def test_status_no_session(app):
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/status")
    assert resp.status_code == 200
    assert resp.json()["connected"] is False


async def test_status_session_not_relayed(app):
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/status", params={"session_id": "sess-1"})
    assert resp.status_code == 200
    assert resp.json()["connected"] is False


async def test_status_session_connected(app):
    a, relay = app
    from unittest.mock import AsyncMock
    await relay.register("sess-2", AsyncMock())
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/status", params={"session_id": "sess-2"})
    assert resp.status_code == 200
    assert resp.json()["connected"] is True
```

- [ ] **Step 3: Run the new connector tests**

```bash
uv run pytest tests/test_gateway/test_connector.py -v
```

Expected: 3 tests PASS.

- [ ] **Step 4: Commit**

```bash
git add src/gateway/routes/connector.py tests/test_gateway/test_connector.py
git commit -m "feat: simplify /connector/status to use BrowserRelay, remove device/bind/nonce routes"
```

---

## Task 6: Delete obsolete gateway files

**Files:**
- Delete: `src/gateway/ws_connector.py`
- Delete: `src/gateway/connector_router.py`

- [ ] **Step 1: Confirm no remaining imports**

```bash
grep -r "ws_connector\|connector_router\|ConnectorRouter\|set_connector_router\|get_connector_router" \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/skills \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/tests
```

Expected: zero results (if any remain, fix them before deleting).

- [ ] **Step 2: Delete the files**

```bash
rm /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src/gateway/ws_connector.py
rm /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src/gateway/connector_router.py
```

- [ ] **Step 3: Run full test suite to confirm nothing broke**

```bash
uv run pytest tests/ -v --ignore=tests/test_agent/test_local_proxy_registry.py 2>&1 | tail -20
```

- [ ] **Step 4: Commit**

```bash
git add -u
git commit -m "chore: delete ws_connector.py and connector_router.py (replaced by ws_relay + BrowserRelay)"
```

---

## Task 7: Simplify Local Connector

**Files:**
- Modify: `src/connector/app.py`
- Delete: `src/connector/tunnel_client.py`
- Delete: `src/connector/auth.py`

- [ ] **Step 1: Rewrite `src/connector/app.py`**

```python
# src/connector/app.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.connector.executor import ConnectorExecutor


def create_connector_app() -> FastAPI:
    executor = ConnectorExecutor()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(title="ChatBot-Agent Connector", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    class InvokeReq(BaseModel):
        tool: str
        arguments: dict = {}

    @app.post("/invoke")
    async def invoke(req: InvokeReq):
        return executor.execute(req.tool, req.arguments)

    return app
```

- [ ] **Step 2: Delete tunnel_client.py and auth.py**

```bash
rm /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src/connector/tunnel_client.py
rm /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src/connector/auth.py
```

- [ ] **Step 3: Confirm connector_main.py still works**

```bash
grep -n "tunnel_client\|auth\|TunnelClient" \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/connector_main.py
```

If any references remain, remove them from `connector_main.py`.

- [ ] **Step 4: Commit**

```bash
git add src/connector/app.py
git add -u
git commit -m "feat: simplify Local Connector to HTTP-only, remove TunnelClient and auth"
```

---

## Task 8: Clean up store (schema + SessionStore)

**Files:**
- Modify: `src/store/schema.sql`
- Modify: `src/store/session_store.py`
- Modify: `tests/test_store/test_session_store.py`
- Delete: `src/store/runtime.py`

- [ ] **Step 1: Update `src/store/schema.sql`**

Remove the three connector tables. Final file:

```sql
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

- [ ] **Step 2: Remove connector methods from `src/store/session_store.py`**

Delete these methods entirely (lines ~106–222 in the current file):
- `_token_hash`
- `register_connector_device`
- `list_connector_devices`
- `get_connector_device`
- `authenticate_connector`
- `touch_connector_last_seen`
- `rotate_connector_token`
- `revoke_connector`
- `bind_session_connector`
- `get_session_connector_binding`
- `create_bind_nonce`
- `consume_bind_nonce`

Also remove `import hashlib, secrets` if no longer used. Keep `import uuid` (still used in `create_session`... actually check if still needed).

After editing, the file ends at `get_messages`. Remove the `hashlib` and `secrets` imports from line 3.

- [ ] **Step 3: Delete `src/store/runtime.py`**

```bash
# First confirm no remaining imports
grep -r "from src.store.runtime\|import runtime" \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/skills

rm /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src/store/runtime.py
```

- [ ] **Step 4: Remove connector tests from `tests/test_store/test_session_store.py`**

Delete all test functions that reference connector methods (search for `connector`, `nonce`, `bind`, `token_hash`, `register_connector`). Keep only the session/run/message tests.

- [ ] **Step 5: Run store tests to confirm they pass**

```bash
uv run pytest tests/test_store/ -v
```

Expected: All session/run/message tests PASS.

- [ ] **Step 6: Commit**

```bash
git add src/store/schema.sql src/store/session_store.py tests/test_store/test_session_store.py
git add -u
git commit -m "chore: remove connector tables and methods from store"
```

---

## Task 9: Clean up `src/config.py`

**Files:**
- Modify: `src/config.py`

- [ ] **Step 1: Remove connector tunnel settings**

Remove these fields from `Settings`:
- `connector_token`
- `connector_ws_url`
- `connector_api_base_url`
- `connector_id`
- `default_connector_id`
- `connector_heartbeat_seconds`
- `expose_connector_token_in_installer`

Remove the `connector_api_base` property.

Keep (still used for install page download links):
- `connector_public_base_url`
- `connector_package_version`

Keep (used by Connector executor):
- `shell_timeout_seconds`
- `workspace_dir`

Final `Settings` class:

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "data/agent.db"
    skills_dir: str = str(_BUNDLE / "skills") if _BUNDLE else "skills"
    workspace_dir: str = "workspace"
    agent_timeout_seconds: int = 600
    log_level: str = "INFO"
    backend_mode: Literal["local", "cloud"] = "local"
    shell_timeout_seconds: int = 30
    connector_public_base_url: str = "https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent"
    connector_package_version: str = ""
```

- [ ] **Step 2: Check for any remaining references to removed settings**

```bash
grep -rn "connector_token\|connector_ws_url\|connector_api_base\|connector_id\|connector_heartbeat\|expose_connector_token\|default_connector_id" \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/src \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/skills \
  /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/tests
```

Fix any remaining references.

- [ ] **Step 3: Run config tests**

```bash
uv run pytest tests/test_config.py -v
```

- [ ] **Step 4: Commit**

```bash
git add src/config.py
git commit -m "chore: remove connector tunnel settings from config"
```

---

## Task 10: Add `frontend/src/hooks/useLocalRelay.ts`

**Files:**
- Create: `frontend/src/hooks/useLocalRelay.ts`

- [ ] **Step 1: Create the hook**

```typescript
// frontend/src/hooks/useLocalRelay.ts
import { useEffect, useRef } from 'react'

const CONNECTOR_PORT = 8787

async function callLocalConnector(
  tool: string,
  args: Record<string, unknown>
): Promise<{ ok: boolean; output?: string; error?: string }> {
  try {
    const res = await fetch(`http://127.0.0.1:${CONNECTOR_PORT}/invoke`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tool, arguments: args }),
      signal: AbortSignal.timeout(35_000),
    })
    return res.json()
  } catch (e) {
    return { ok: false, error: String(e) }
  }
}

export function useLocalRelay(sessionId: string | null): void {
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!sessionId) return

    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const url = `${proto}://${window.location.host}/ws/relay/${sessionId}`
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onmessage = async (ev) => {
      let payload: {
        type: string
        request_id: string
        tool: string
        arguments: Record<string, unknown>
      }
      try {
        payload = JSON.parse(ev.data as string)
      } catch {
        return
      }
      if (payload.type !== 'tool_invoke') return

      const result = await callLocalConnector(payload.tool, payload.arguments ?? {})
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(
          JSON.stringify({
            type: 'tool_result',
            request_id: payload.request_id,
            ok: result.ok,
            output: result.output ?? '',
            error: result.error ?? '',
          })
        )
      }
    }

    ws.onerror = () => { /* silent — relay is optional */ }

    return () => {
      ws.close()
      wsRef.current = null
    }
  }, [sessionId])
}
```

- [ ] **Step 2: Mount in `frontend/src/components/layout/AppLayout.tsx`**

```tsx
// frontend/src/components/layout/AppLayout.tsx
import { Outlet } from 'react-router-dom'
import { ConnectorBanner } from './ConnectorBanner'
import { Sidebar } from './Sidebar'
import { useLocalRelay } from '@/hooks/useLocalRelay'
import { useSessionStore } from '@/stores/sessionStore'

export function AppLayout() {
  const sessionId = useSessionStore((s) => s.currentSessionId)
  useLocalRelay(sessionId)

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <main className="flex flex-1 flex-col overflow-hidden">
        <ConnectorBanner />
        <div className="min-h-0 flex-1 overflow-hidden">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/hooks/useLocalRelay.ts frontend/src/components/layout/AppLayout.tsx
git commit -m "feat: add useLocalRelay hook; mount in AppLayout to bridge tool_invoke over WS"
```

---

## Task 11: Update `frontend/src/api/client.ts`

**Files:**
- Modify: `frontend/src/api/client.ts`

- [ ] **Step 1: Remove bind/nonce/install-info; add local probe helper**

Replace with:

```typescript
// frontend/src/api/client.ts
interface BackendMessage {
  id: number
  session_id: string
  run_id: string
  role: string
  content: string
  created_at: number
}

export async function postAgent(params: {
  message: string
  session_id: string
}): Promise<{ run_id: string; status: string; accepted_at: number }> {
  const res = await fetch('/agent', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getSessionHistory(
  sessionId: string
): Promise<{ messages: BackendMessage[] }> {
  const res = await fetch(`/sessions/${sessionId}/history`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getSkills(): Promise<{
  skills: Array<{ name: string; description: string; version: string; enabled: boolean }>
}> {
  const res = await fetch('/skills')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function postSkillEnable(name: string): Promise<void> {
  const res = await fetch(`/skills/${name}/enable`, { method: 'POST' })
  if (!res.ok) throw new Error(await res.text())
}

export async function postSkillDisable(name: string): Promise<void> {
  const res = await fetch(`/skills/${name}/disable`, { method: 'POST' })
  if (!res.ok) throw new Error(await res.text())
}

export async function postSkillReload(name: string): Promise<void> {
  const res = await fetch(`/skills/${name}/reload`, { method: 'POST' })
  if (!res.ok) throw new Error(await res.text())
}

export async function getConnectorStatus(sessionId?: string): Promise<{
  connected: boolean
  session_id: string | null
}> {
  const qs = sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : ''
  const res = await fetch(`/connector/status${qs}`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getHealth(): Promise<{ status: string; mode: string }> {
  const res = await fetch('/health')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

/** Returns true if the Local Connector HTTP service is reachable on this machine. */
export async function probeLocalConnector(): Promise<boolean> {
  try {
    const res = await fetch('http://127.0.0.1:8787/health', {
      signal: AbortSignal.timeout(2000),
    })
    const data = await res.json()
    return data.status === 'ok'
  } catch {
    return false
  }
}

export type ConnectorInstallInfo = {
  connector_public_base_url: string
  connector_package_version: string
  downloads: Record<string, string> | null
  install_scripts: { mac: string; linux: string }
}

export async function getConnectorInstallInfo(): Promise<ConnectorInstallInfo> {
  const res = await fetch('/connector/install-info')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}
```

- [ ] **Step 2: Add minimal `/connector/install-info` endpoint back to `routes/connector.py`**

The install page still needs download links. Add to `src/gateway/routes/connector.py`:

```python
from src.config import settings

@router.get("/install-info")
async def connector_install_info():
    base = settings.connector_public_base_url.rstrip("/")
    ver = (settings.connector_package_version or "").strip()
    downloads: dict[str, str] | None = None
    if ver:
        pkg = f"{base}/-/packages/generic/chatbot-connector/{ver}/"
        downloads = {
            "mac_arm64": f"{pkg}chatbot-connector-mac-arm64.tar.gz",
            "mac_x86_64": f"{pkg}chatbot-connector-mac-x86_64.tar.gz",
            "linux_x64": f"{pkg}chatbot-connector-linux-x64.tar.gz",
            "windows_exe": f"{pkg}chatbot-connector-windows.exe",
        }
    install_scripts = {
        "mac": f"{base}/-/raw/main/packaging/mac/install.sh",
        "linux": f"{base}/-/raw/main/packaging/linux/install.sh",
    }
    return {
        "connector_public_base_url": base,
        "connector_package_version": ver,
        "downloads": downloads,
        "install_scripts": install_scripts,
    }
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/api/client.ts src/gateway/routes/connector.py
git commit -m "feat: simplify API client; add probeLocalConnector; strip bind/nonce/install-info complexity"
```

---

## Task 12: Update frontend detection + install components

**Files:**
- Modify: `frontend/src/components/install/LocalBackendDetector.tsx`
- Modify: `frontend/src/components/layout/ConnectorBanner.tsx`
- Modify: `frontend/src/components/install/InstallPage.tsx`

- [ ] **Step 1: Rewrite `LocalBackendDetector.tsx` to probe 127.0.0.1 directly**

```tsx
// frontend/src/components/install/LocalBackendDetector.tsx
import { useEffect, useState } from 'react'
import { probeLocalConnector } from '@/api/client'

type Status = 'checking' | 'detected' | 'not-found'

export function useLocalConnector(): Status {
  const [status, setStatus] = useState<Status>('checking')

  useEffect(() => {
    let cancelled = false

    async function check() {
      const ok = await probeLocalConnector()
      if (!cancelled) setStatus(ok ? 'detected' : 'not-found')
    }

    check()
    const interval = setInterval(check, 3000)
    return () => {
      cancelled = true
      clearInterval(interval)
    }
  }, [])

  return status
}
```

- [ ] **Step 2: Rewrite `ConnectorBanner.tsx` to probe 127.0.0.1 directly**

```tsx
// frontend/src/components/layout/ConnectorBanner.tsx
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getHealth, probeLocalConnector } from '@/api/client'
import { Button } from '@/components/ui/button'

export function ConnectorBanner() {
  const [show, setShow] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function tick() {
      try {
        const [health, localOk] = await Promise.all([getHealth(), probeLocalConnector()])
        if (!cancelled) setShow(health.mode === 'cloud' && !localOk)
      } catch {
        if (!cancelled) setShow(false)
      }
    }

    tick()
    const id = setInterval(tick, 4000)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [])

  if (!show) return null

  return (
    <div className="flex flex-wrap items-center justify-center gap-2 border-b border-amber-200 bg-amber-50 px-3 py-2 text-center text-sm text-amber-950 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
      <span>
        本机文件、Shell、系统提醒尚未连接。完成一次下载/安装并运行 Local Connector 后即可使用。
      </span>
      <Button size="sm" asChild>
        <Link to="/install">一键下载并连接</Link>
      </Button>
    </div>
  )
}
```

- [ ] **Step 3: Simplify `InstallPage.tsx`** — remove bind button and session binding logic

```tsx
// frontend/src/components/install/InstallPage.tsx
import { useEffect, useMemo, useState } from 'react'
import { Button } from '@/components/ui/button'
import { toast } from 'sonner'
import { getConnectorInstallInfo, type ConnectorInstallInfo } from '@/api/client'
import { useLocalConnector } from './LocalBackendDetector'
import { InstallSteps } from './InstallSteps'
import { ExternalLink } from 'lucide-react'

function detectOS(): 'mac' | 'windows' | 'linux' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac')) return 'mac'
  if (ua.includes('win')) return 'windows'
  return 'linux'
}

function macChip(): 'arm64' | 'x86_64' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac') && (ua.includes('arm') || ua.includes('aarch64'))) return 'arm64'
  return 'x86_64'
}

function openUrl(url: string) {
  window.open(url, '_blank', 'noopener,noreferrer')
}

export function InstallPage() {
  const os = detectOS()
  const chip = useMemo(() => (os === 'mac' ? macChip() : null), [os])
  const localStatus = useLocalConnector()
  const detected = localStatus === 'detected'
  const [info, setInfo] = useState<ConnectorInstallInfo | null>(null)

  useEffect(() => {
    getConnectorInstallInfo()
      .then(setInfo)
      .catch(() => toast.error('无法获取安装信息，请确认云端服务正常'))
  }, [])

  function copyText(text: string, okMsg: string) {
    navigator.clipboard.writeText(text).then(
      () => toast.success(okMsg),
      () => toast.error('复制失败，请手动选择复制')
    )
  }

  const steps = [
    { label: '点击按钮下载或复制安装命令', done: detected },
    { label: '在本机完成安装后运行 chatbot-connector', done: detected },
    { label: '本页显示「已连接」', done: detected },
    { label: '返回聊天即可使用本机能力', done: detected },
  ]

  const dl = info?.downloads
  const scripts = info?.install_scripts

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">连接本机能力（Local Connector）</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          聊天仍在云端；本机代理只负责文件、Shell 与提醒。安装完成后保持网页打开，即可使用本机能力。
        </p>
      </div>

      {detected ? (
        <div className="rounded-lg border border-green-500/30 bg-green-500/10 p-4">
          <p className="font-medium text-green-600 dark:text-green-400">✓ 已连接本地 Local Connector</p>
          <Button asChild className="mt-3 w-full">
            <a href="/" target="_self" rel="noreferrer">
              返回聊天 <ExternalLink size={14} className="ml-1" />
            </a>
          </Button>
        </div>
      ) : (
        <div className="rounded-lg border bg-card p-4 shadow-sm space-y-2">
          <p className="mb-1 text-sm font-medium">推荐：一键下载安装包</p>
          {os === 'mac' && dl?.mac_arm64 && chip === 'arm64' && (
            <Button className="w-full" onClick={() => openUrl(dl.mac_arm64)}>
              下载 Connector（Apple 芯片）
            </Button>
          )}
          {os === 'mac' && dl?.mac_x86_64 && chip === 'x86_64' && (
            <Button className="w-full" onClick={() => openUrl(dl.mac_x86_64)}>
              下载 Connector（Intel）
            </Button>
          )}
          {os === 'linux' && dl?.linux_x64 && (
            <Button className="w-full" onClick={() => openUrl(dl.linux_x64)}>
              下载 Connector（Linux x64）
            </Button>
          )}
          {os === 'windows' && dl?.windows_exe && (
            <Button className="w-full" onClick={() => openUrl(dl.windows_exe)}>
              下载 Windows 安装包
            </Button>
          )}
          {os === 'mac' && scripts?.mac && (
            <Button variant="outline" className="w-full"
              onClick={() => copyText(
                `curl -fsSL '${scripts.mac}' | sh`,
                '已复制：在终端中粘贴并回车'
              )}>
              一键复制安装命令（Mac）
            </Button>
          )}
          {os === 'linux' && scripts?.linux && (
            <Button variant="outline" className="w-full"
              onClick={() => copyText(
                `curl -fsSL '${scripts.linux}' | sh`,
                '已复制：在终端中粘贴并回车'
              )}>
              一键复制安装命令（Linux）
            </Button>
          )}
          {!dl && (
            <p className="text-xs text-muted-foreground">
              管理员未配置安装包版本号，无法直接下载。请使用上方命令行安装。
            </p>
          )}
        </div>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/install/LocalBackendDetector.tsx \
        frontend/src/components/layout/ConnectorBanner.tsx \
        frontend/src/components/install/InstallPage.tsx
git commit -m "feat: simplify frontend connector detection to probe 127.0.0.1 directly"
```

---

## Task 13: Simplify install scripts

**Files:**
- Modify: `packaging/mac/install.sh`
- Modify: `packaging/linux/install.sh`
- Modify: `packaging/windows/installer.iss`

- [ ] **Step 1: Update `packaging/mac/install.sh`**

Remove all references to `CONNECTOR_TOKEN`, `CONNECTOR_WS_URL`, `CONNECTOR_API_BASE_URL`, `CONNECTOR_ID` env vars. The connector no longer needs these. The `.env` file written by the installer should only contain:

```bash
BACKEND_MODE=local
```

And remove any lines that set or prompt for connector authentication env vars.

- [ ] **Step 2: Update `packaging/linux/install.sh`**

Same as Mac: remove `CONNECTOR_TOKEN`, `CONNECTOR_WS_URL`, `CONNECTOR_API_BASE_URL`, `CONNECTOR_ID` from the written `.env` and from any `export` or environment setup sections.

- [ ] **Step 3: Update `packaging/windows/installer.iss`**

Remove any `CONNECTOR_TOKEN`, `CONNECTOR_WS_URL`, `CONNECTOR_API_BASE_URL`, `CONNECTOR_ID` from the `.env` template written by the installer.

- [ ] **Step 4: Commit**

```bash
git add packaging/mac/install.sh packaging/linux/install.sh packaging/windows/installer.iss
git commit -m "chore: remove connector auth env vars from install scripts"
```

---

## Task 14: Run full test suite and verify

- [ ] **Step 1: Run all tests**

```bash
uv run pytest tests/ -v 2>&1 | tail -40
```

Expected: all tests PASS. Fix any remaining failures before proceeding.

- [ ] **Step 2: Build frontend and smoke-test**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npm run build
cd ..
uv run python main.py &
sleep 3
curl http://localhost:8000/health
curl http://localhost:8000/connector/status?session_id=test-123
```

Expected: health returns `{"status":"ok","mode":"local"}`, connector/status returns `{"connected":false,"session_id":"test-123"}`.

- [ ] **Step 3: Kill the test server**

```bash
pkill -f "python main.py" || true
```

- [ ] **Step 4: Final commit**

```bash
git add -u
git commit -m "chore: browser-relay architecture complete — all tests passing"
```

---

## Self-Review

### Spec coverage check

| Requirement | Covered by |
|-------------|-----------|
| Cloud sends tool_invoke to browser over WS | Task 1 (BrowserRelay.invoke_tool), Task 2 (ws_relay endpoint) |
| Browser calls 127.0.0.1:8787/invoke | Task 10 (useLocalRelay.callLocalConnector) |
| Browser sends tool_result back | Task 10 (useLocalRelay ws.send) |
| Cloud awaits result via Future | Task 1 (asyncio.Future + wait_for) |
| Connector is simple HTTP only | Task 7 (connector/app.py) |
| No outbound WS from Connector | Task 7 (delete tunnel_client.py, auth.py) |
| No token/nonce/binding setup | Tasks 5, 8, 9, 11, 13 |
| Browser relay auto-mounts on page open | Task 10 (AppLayout mounts useLocalRelay) |
| LocalBackendDetector probes localhost directly | Task 12 |
| ConnectorBanner probes localhost directly | Task 12 |
| Install scripts don't need auth vars | Task 13 |
| All old connector tests replaced | Tasks 5, 8 |

### Type consistency check

- `BrowserRelay.invoke_tool` → returns `dict` with `ok: bool`, `output?: str`, `error?: str`
- `local_proxy._invoke` → reads `.ok`, `.output`, `.error` from that dict ✅
- `useLocalRelay` → sends `{ok, output, error}` in `tool_result` ✅
- `BrowserRelay.handle_tool_result` → reads `request_id` from payload, resolves Future with full payload ✅
- `local_proxy` reads `resp.get("ok")` and `resp.get("output")` ✅

### No placeholders confirmed ✅
