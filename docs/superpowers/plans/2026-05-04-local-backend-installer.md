# Local Backend Installer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Allow users to install and run the full ChatBot-Agent backend locally via a downloadable installer, with a guided entry point in the cloud-hosted Web UI.

**Architecture:** Two deployments share one codebase; a `BACKEND_MODE` env var (cloud|local, default local) gates which skills load and whether the setup wizard API is active. The cloud deployment hosts a `/install` guide page that polls `http://localhost:8000/health` to detect the local backend; once detected it links users to `http://localhost:8000/ui`. The local installer bundles PyInstaller + frontend dist and opens the setup wizard on first launch.

**Tech Stack:** Python 3.12, FastAPI, uvicorn, pydantic-settings, React 18, Vite, PyInstaller, pkgbuild (Mac), Inno Setup (Windows), bash (Linux)

**Branch:** `feature/local-backend-installer` — create this branch before any code changes.

---

## Phase 1 — Backend Changes

### Task 1: Create feature branch

**Files:**
- No file changes

- [ ] **Step 1: Create and switch to the feature branch**

```bash
git checkout -b feature/local-backend-installer
```

Expected: `Switched to a new branch 'feature/local-backend-installer'`

---

### Task 2: Add `backend_mode` to config

**Files:**
- Modify: `src/config.py`
- Test: `tests/test_config.py` (create)

- [ ] **Step 1: Write the failing test**

Create `tests/test_config.py`:
```python
import os
import pytest
from src.config import Settings


def test_default_backend_mode_is_local():
    s = Settings()
    assert s.backend_mode == "local"


def test_backend_mode_from_env():
    os.environ["BACKEND_MODE"] = "cloud"
    s = Settings()
    assert s.backend_mode == "cloud"
    del os.environ["BACKEND_MODE"]


def test_invalid_backend_mode_raises():
    os.environ["BACKEND_MODE"] = "invalid"
    with pytest.raises(Exception):
        Settings()
    del os.environ["BACKEND_MODE"]
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_config.py -v
```

Expected: FAIL — `Settings` has no `backend_mode` field.

- [ ] **Step 3: Add `backend_mode` to `src/config.py`**

```python
from typing import Literal
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "data/agent.db"
    skills_dir: str = "skills"
    workspace_dir: str = "workspace"
    agent_timeout_seconds: int = 600
    log_level: str = "INFO"
    backend_mode: Literal["local", "cloud"] = "local"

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

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_config.py -v
```

Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: add backend_mode setting (cloud|local, default local)"
```

---

### Task 3: Add `/health` endpoint with CORS

**Files:**
- Create: `src/gateway/routes/health.py`
- Modify: `src/gateway/app.py`
- Test: `tests/test_gateway/test_health.py` (create)

- [ ] **Step 1: Write the failing test**

Create `tests/test_gateway/test_health.py`:
```python
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock
from src.gateway.app import create_app


@pytest.fixture
def app():
    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


async def test_health_returns_ok(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mode"] in ("local", "cloud")


async def test_health_cors_header(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.options(
            "/health",
            headers={"Origin": "https://example.com", "Access-Control-Request-Method": "GET"},
        )
    assert resp.headers.get("access-control-allow-origin") == "*"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_gateway/test_health.py -v
```

Expected: FAIL — `/health` route does not exist.

- [ ] **Step 3: Create `src/gateway/routes/health.py`**

```python
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from src.config import settings

router = APIRouter()


@router.get("/health")
async def health() -> JSONResponse:
    return JSONResponse(
        content={"status": "ok", "mode": settings.backend_mode},
        headers={"Access-Control-Allow-Origin": "*"},
    )


@router.options("/health")
async def health_preflight() -> JSONResponse:
    return JSONResponse(
        content={},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        },
    )
```

- [ ] **Step 4: Register the router in `src/gateway/app.py`**

Add the import and `include_router` call. Find the block where other routers are included and add:

```python
from src.gateway.routes.health import router as health_router
# ...
app.include_router(health_router)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/test_gateway/test_health.py -v
```

Expected: PASS (2 tests)

- [ ] **Step 6: Commit**

```bash
git add src/gateway/routes/health.py src/gateway/app.py tests/test_gateway/test_health.py
git commit -m "feat: add /health endpoint with CORS for local backend detection"
```

---

### Task 4: Skill gating — disable local-only skills in cloud mode

**Files:**
- Modify: `src/agent/skill_registry.py`
- Modify: `src/config.py` (add `LOCAL_ONLY_SKILLS` constant)
- Test: `tests/test_agent/test_skill_registry.py` (modify)

- [ ] **Step 1: Write the failing test**

Open `tests/test_agent/test_skill_registry.py` and add at the end:

```python
import os
from unittest.mock import patch


def test_cloud_mode_excludes_local_only_skills(tmp_path):
    # Create fake file_ops and web_search skills
    for skill_name in ("file_ops", "web_search"):
        skill_dir = tmp_path / skill_name
        skill_dir.mkdir()
        (skill_dir / "__init__.py").write_text("")
        (skill_dir / "skill.py").write_text(
            f"""
from src.agent.skill_registry import SkillMeta
from langchain_core.tools import tool

SKILL_META = SkillMeta(name="{skill_name}", description="{skill_name} desc")

@tool
def dummy_{skill_name}(x: str) -> str:
    "dummy"
    return x

TOOLS = [dummy_{skill_name}]
"""
        )

    with patch.dict(os.environ, {"BACKEND_MODE": "cloud"}):
        from importlib import reload
        import src.config as cfg_mod
        reload(cfg_mod)
        from src.agent.skill_registry import SkillRegistry
        reg = SkillRegistry(tmp_path)
        reg.load_all()

    tools = reg.get_tools()
    tool_names = [t.name for t in tools]
    assert f"dummy_web_search" in tool_names
    assert f"dummy_file_ops" not in tool_names
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_agent/test_skill_registry.py::test_cloud_mode_excludes_local_only_skills -v
```

Expected: FAIL — `file_ops` is currently loaded regardless of `BACKEND_MODE`.

- [ ] **Step 3: Add `LOCAL_ONLY_SKILLS` to `src/config.py`**

Add after the `Settings` class definition:

```python
LOCAL_ONLY_SKILLS: frozenset[str] = frozenset({"file_ops", "shell"})
```

- [ ] **Step 4: Gate skill loading in `src/agent/skill_registry.py`**

In the `load_all` method, add a guard before calling `_load_skill`:

```python
from src.config import settings, LOCAL_ONLY_SKILLS

def load_all(self) -> None:
    for skill_dir in sorted(self._skills_dir.iterdir()):
        if skill_dir.is_dir() and (skill_dir / "skill.py").exists():
            if settings.backend_mode == "cloud" and skill_dir.name in LOCAL_ONLY_SKILLS:
                logger.info("Skipping local-only skill %s in cloud mode", skill_dir.name)
                continue
            self._load_skill(skill_dir)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/test_agent/test_skill_registry.py -v
```

Expected: PASS (all existing + new test)

- [ ] **Step 6: Commit**

```bash
git add src/config.py src/agent/skill_registry.py tests/test_agent/test_skill_registry.py
git commit -m "feat: gate local-only skills (file_ops, shell) in cloud mode"
```

---

### Task 5: Setup wizard API — save API keys to `.env`

**Files:**
- Create: `src/gateway/routes/setup.py`
- Modify: `src/gateway/app.py`
- Test: `tests/test_gateway/test_setup.py` (create)

- [ ] **Step 1: Write the failing tests**

Create `tests/test_gateway/test_setup.py`:
```python
import os
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock, patch
from src.gateway.app import create_app


@pytest.fixture
def local_app():
    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    with patch.dict(os.environ, {"BACKEND_MODE": "local"}):
        return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


@pytest.fixture
def cloud_app():
    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    with patch.dict(os.environ, {"BACKEND_MODE": "cloud"}):
        return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


async def test_save_keys_writes_env_file(local_app, tmp_path):
    env_path = tmp_path / ".env"
    payload = {"anthropic_api_key": "sk-ant-test", "deepseek_api_key": "", "tavily_api_key": "tv-test"}
    with patch("src.gateway.routes.setup.ENV_FILE_PATH", env_path):
        async with AsyncClient(transport=ASGITransport(app=local_app), base_url="http://test") as client:
            resp = await client.post("/setup/save-keys", json=payload)
    assert resp.status_code == 200
    content = env_path.read_text()
    assert "ANTHROPIC_API_KEY=sk-ant-test" in content
    assert "TAVILY_API_KEY=tv-test" in content


async def test_save_keys_returns_403_in_cloud_mode(cloud_app):
    async with AsyncClient(transport=ASGITransport(app=cloud_app), base_url="http://test") as client:
        resp = await client.post(
            "/setup/save-keys",
            json={"anthropic_api_key": "x", "deepseek_api_key": "", "tavily_api_key": ""},
        )
    assert resp.status_code == 403


async def test_get_setup_status_missing_keys(local_app, tmp_path):
    with patch("src.gateway.routes.setup.ENV_FILE_PATH", tmp_path / ".env"):
        async with AsyncClient(transport=ASGITransport(app=local_app), base_url="http://test") as client:
            resp = await client.get("/setup/status")
    assert resp.status_code == 200
    assert resp.json()["configured"] is False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_gateway/test_setup.py -v
```

Expected: FAIL — `/setup/save-keys` does not exist.

- [ ] **Step 3: Create `src/gateway/routes/setup.py`**

```python
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from src.config import settings

router = APIRouter(prefix="/setup")

ENV_FILE_PATH = Path(".env")


class KeysPayload(BaseModel):
    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""


def _require_local():
    if settings.backend_mode != "local":
        raise HTTPException(status_code=403, detail="Only available in local mode")


@router.post("/save-keys")
async def save_keys(payload: KeysPayload):
    _require_local()
    lines = [
        f"ANTHROPIC_API_KEY={payload.anthropic_api_key}",
        f"DEEPSEEK_API_KEY={payload.deepseek_api_key}",
        f"TAVILY_API_KEY={payload.tavily_api_key}",
    ]
    ENV_FILE_PATH.write_text("\n".join(lines) + "\n")
    return {"ok": True}


@router.get("/status")
async def setup_status():
    _require_local()
    if not ENV_FILE_PATH.exists():
        return {"configured": False}
    content = ENV_FILE_PATH.read_text()
    configured = "ANTHROPIC_API_KEY=" in content and len(
        [l for l in content.splitlines() if l.startswith("ANTHROPIC_API_KEY=") and l.split("=", 1)[1].strip()]
    ) > 0
    return {"configured": configured}
```

- [ ] **Step 4: Register setup router in `src/gateway/app.py`**

```python
from src.gateway.routes.setup import router as setup_router
# ...
app.include_router(setup_router)
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/test_gateway/test_setup.py -v
```

Expected: PASS (3 tests)

- [ ] **Step 6: Run full test suite to check for regressions**

```bash
uv run pytest -v
```

Expected: All existing tests still pass.

- [ ] **Step 7: Commit**

```bash
git add src/gateway/routes/setup.py src/gateway/app.py tests/test_gateway/test_setup.py
git commit -m "feat: add /setup/save-keys and /setup/status endpoints for first-launch wizard"
```

---

## Phase 2 — Frontend Changes

> Frontend tasks don't use pytest. Testing is done by running the dev server and manually verifying behavior. Each task ends with a visual check.

### Task 6: First-launch Setup Wizard page

**Files:**
- Create: `frontend/src/components/setup/SetupPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Create `frontend/src/components/setup/SetupPage.tsx`**

```tsx
import { useState } from 'react'
import { Button } from '@/components/ui/button'

export function SetupPage() {
  const [anthropic, setAnthropic] = useState('')
  const [deepseek, setDeepseek] = useState('')
  const [tavily, setTavily] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const res = await fetch('/setup/save-keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          anthropic_api_key: anthropic,
          deepseek_api_key: deepseek,
          tavily_api_key: tavily,
        }),
      })
      if (!res.ok) throw new Error(await res.text())
      window.location.href = '/ui/'
    } catch (err) {
      setError(String(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <div className="w-full max-w-md space-y-6">
        <div>
          <h1 className="text-2xl font-bold">欢迎使用 ChatBot-Agent</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            请填写你的 API Key，保存后即可开始使用。
          </p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <label className="text-sm font-medium">Anthropic API Key</label>
            <input
              type="password"
              value={anthropic}
              onChange={e => setAnthropic(e.target.value)}
              placeholder="sk-ant-..."
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">DeepSeek API Key（可选）</label>
            <input
              type="password"
              value={deepseek}
              onChange={e => setDeepseek(e.target.value)}
              placeholder="sk-..."
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Tavily API Key（可选）</label>
            <input
              type="password"
              value={tavily}
              onChange={e => setTavily(e.target.value)}
              placeholder="tvly-..."
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            />
          </div>
          {error && <p className="text-sm text-destructive">{error}</p>}
          <Button type="submit" className="w-full" disabled={saving || !anthropic}>
            {saving ? '保存中...' : '保存并开始'}
          </Button>
        </form>
      </div>
    </div>
  )
}
```

- [ ] **Step 2: Add `/setup` route to `frontend/src/App.tsx`**

```tsx
import { Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from '@/components/ui/sonner'
import { AppLayout } from '@/components/layout/AppLayout'
import { ChatPage } from '@/components/chat/ChatPage'
import { SkillsPage } from '@/components/skills/SkillsPage'
import { SetupPage } from '@/components/setup/SetupPage'

export default function App() {
  return (
    <>
      <Routes>
        <Route path="setup" element={<SetupPage />} />
        <Route element={<AppLayout />}>
          <Route index element={<ChatPage />} />
          <Route path="skills" element={<SkillsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
      <Toaster />
    </>
  )
}
```

- [ ] **Step 3: Start dev server and verify**

```bash
cd frontend && npm run dev
```

Visit `http://localhost:5174/ui/setup` — should see the key entry form. Fill in a fake key, click save (it will fail since backend isn't running — that's fine, just verify the form renders).

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/setup/SetupPage.tsx frontend/src/App.tsx
git commit -m "feat: add first-launch setup wizard page at /ui/setup"
```

---

### Task 7: Install Guide page — OS detection + download + local backend detector

**Files:**
- Create: `frontend/src/components/install/InstallPage.tsx`
- Create: `frontend/src/components/install/LocalBackendDetector.tsx`
- Create: `frontend/src/components/install/InstallSteps.tsx`

- [ ] **Step 1: Create `frontend/src/components/install/LocalBackendDetector.tsx`**

```tsx
import { useEffect, useState } from 'react'

type Status = 'checking' | 'detected' | 'not-found'

export function useLocalBackend(): Status {
  const [status, setStatus] = useState<Status>('checking')

  useEffect(() => {
    let cancelled = false

    async function check() {
      try {
        const res = await fetch('http://localhost:8000/health', {
          signal: AbortSignal.timeout(2000),
        })
        if (res.ok && !cancelled) setStatus('detected')
      } catch {
        if (!cancelled) setStatus('not-found')
      }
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

- [ ] **Step 2: Create `frontend/src/components/install/InstallSteps.tsx`**

```tsx
import { Check, Circle } from 'lucide-react'

type Step = { label: string; done: boolean }

export function InstallSteps({ steps }: { steps: Step[] }) {
  return (
    <ol className="space-y-3">
      {steps.map((step, i) => (
        <li key={i} className="flex items-center gap-3 text-sm">
          {step.done ? (
            <Check size={16} className="shrink-0 text-green-500" />
          ) : (
            <Circle size={16} className="shrink-0 text-muted-foreground" />
          )}
          <span className={step.done ? 'line-through text-muted-foreground' : ''}>{step.label}</span>
        </li>
      ))}
    </ol>
  )
}
```

- [ ] **Step 3: Create `frontend/src/components/install/InstallPage.tsx`**

```tsx
import { Button } from '@/components/ui/button'
import { ExternalLink } from 'lucide-react'
import { useLocalBackend } from './LocalBackendDetector'
import { InstallSteps } from './InstallSteps'

function detectOS(): 'mac' | 'windows' | 'linux' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac')) return 'mac'
  if (ua.includes('win')) return 'windows'
  return 'linux'
}

const DOWNLOAD_URLS: Record<'mac' | 'windows' | 'linux', { label: string; url: string }> = {
  mac: { label: '下载 Mac 安装包 (.pkg)', url: '/downloads/chatbot-agent-mac.pkg' },
  windows: { label: '下载 Windows 安装包 (.exe)', url: '/downloads/chatbot-agent-windows.exe' },
  linux: { label: '查看 Linux 安装命令', url: '#linux-install' },
}

const LINUX_CMD = `curl -fsSL https://yourapp.com/install.sh | sh`

export function InstallPage() {
  const os = detectOS()
  const download = DOWNLOAD_URLS[os]
  const localStatus = useLocalBackend()
  const detected = localStatus === 'detected'

  const steps = [
    { label: '下载并运行安装包', done: detected },
    { label: '安装完成后，程序会自动启动并打开配置页面', done: detected },
    { label: '填写 API Key 并保存', done: detected },
    { label: '连接成功', done: detected },
  ]

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">安装本地版后端</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          本地版支持文件读写、Shell 命令等完整功能，所有数据保存在你自己的电脑上。
        </p>
      </div>

      {detected ? (
        <div className="rounded-lg border border-green-500/30 bg-green-500/10 p-4">
          <p className="font-medium text-green-600 dark:text-green-400">✓ 已检测到本地后端正在运行</p>
          <Button asChild className="mt-3 w-full">
            <a href="http://localhost:8000/ui/" target="_blank" rel="noopener noreferrer">
              打开本地版 <ExternalLink size={14} className="ml-1" />
            </a>
          </Button>
        </div>
      ) : (
        <div className="space-y-4">
          {os === 'linux' ? (
            <div className="space-y-2">
              <p className="text-sm font-medium">在终端中运行以下命令：</p>
              <code className="block rounded-md bg-muted px-4 py-3 text-sm">{LINUX_CMD}</code>
            </div>
          ) : (
            <Button asChild size="lg" className="w-full">
              <a href={download.url} download>
                {download.label}
              </a>
            </Button>
          )}
          <p className="text-xs text-muted-foreground text-center">
            等待安装完成后，此页面将自动检测并连接本地后端…
          </p>
        </div>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
```

- [ ] **Step 4: Verify in dev server**

```bash
cd frontend && npm run dev
```

Visit `http://localhost:5174/ui/install` — it will 404 because the route isn't wired yet (that's next task). Instead temporarily import `InstallPage` in `App.tsx` to verify it renders without errors.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/install/
git commit -m "feat: add InstallPage, LocalBackendDetector, InstallSteps components"
```

---

### Task 8: Wire `/install` route + sidebar link

**Files:**
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/components/layout/Sidebar.tsx`

- [ ] **Step 1: Add `/install` route to `frontend/src/App.tsx`**

```tsx
import { Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from '@/components/ui/sonner'
import { AppLayout } from '@/components/layout/AppLayout'
import { ChatPage } from '@/components/chat/ChatPage'
import { SkillsPage } from '@/components/skills/SkillsPage'
import { SetupPage } from '@/components/setup/SetupPage'
import { InstallPage } from '@/components/install/InstallPage'

export default function App() {
  return (
    <>
      <Routes>
        <Route path="setup" element={<SetupPage />} />
        <Route element={<AppLayout />}>
          <Route index element={<ChatPage />} />
          <Route path="skills" element={<SkillsPage />} />
          <Route path="install" element={<InstallPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
      <Toaster />
    </>
  )
}
```

- [ ] **Step 2: Add "本地安装" link to `frontend/src/components/layout/Sidebar.tsx`**

Add the import at the top:
```tsx
import { Download, MessageSquare, PlusCircle, Trash2, Wrench } from 'lucide-react'
```

Inside the `<aside>` header `<div>`, add a "本地安装" `NavLink` next to the existing Skills link:
```tsx
<div className="flex items-center gap-1 border-b p-3">
  <NavLink
    to="/skills"
    className={({ isActive }) =>
      cn(
        'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
        isActive && 'bg-muted'
      )
    }
  >
    <Wrench size={15} /> Skills
  </NavLink>
  <NavLink
    to="/install"
    className={({ isActive }) =>
      cn(
        'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
        isActive && 'bg-muted'
      )
    }
  >
    <Download size={15} /> 本地安装
  </NavLink>
</div>
```

- [ ] **Step 3: Start dev server and verify end-to-end**

```bash
cd frontend && npm run dev
```

1. Visit `http://localhost:5174/ui/` — sidebar should show "Skills" and "本地安装"
2. Click "本地安装" — should navigate to `/install` page showing download button
3. Visit `http://localhost:5174/ui/setup` — should show API key form
4. If local backend is running (`uv run python main.py`), the install page should auto-detect and show the "打开本地版" button

- [ ] **Step 4: Commit**

```bash
git add frontend/src/App.tsx frontend/src/components/layout/Sidebar.tsx
git commit -m "feat: wire /install route and add sidebar link"
```

---

## Phase 3 — Packaging

> Packaging creates the distributable installers. These are build scripts, not application code. No unit tests — each task ends with a manual build verification.

### Task 9: Linux install script

**Files:**
- Create: `packaging/linux/install.sh`

- [ ] **Step 1: Create `packaging/linux/install.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-agent"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
BIN_DIR="$HOME/.local/bin"
RELEASE_BASE_URL="https://yourapp.com/downloads"
TARBALL="$APP_NAME-linux-x64.tar.gz"

echo "Installing $APP_NAME..."

# Download
mkdir -p "$INSTALL_DIR"
curl -fsSL "$RELEASE_BASE_URL/$TARBALL" -o "/tmp/$TARBALL"
tar -xzf "/tmp/$TARBALL" -C "$INSTALL_DIR" --strip-components=1
rm "/tmp/$TARBALL"

# Launcher
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$APP_NAME" <<'EOF'
#!/usr/bin/env bash
INSTALL_DIR="$HOME/.local/share/chatbot-agent"
cd "$INSTALL_DIR"
exec "$INSTALL_DIR/chatbot-agent-bin" --host 127.0.0.1 --port 8000 "$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

echo ""
echo "Installation complete!"
echo "Run: chatbot-agent"
echo "Then open: http://localhost:8000/ui"
```

- [ ] **Step 2: Make executable and commit**

```bash
chmod +x packaging/linux/install.sh
git add packaging/linux/install.sh
git commit -m "feat: add Linux install.sh script"
```

---

### Task 10: Mac packaging script

**Files:**
- Create: `packaging/mac/package.sh`
- Create: `packaging/mac/postinstall`

- [ ] **Step 1: Create `packaging/mac/postinstall`** (runs after pkg install)

```bash
#!/usr/bin/env bash
# Launch the app on first install — opens setup wizard in browser
/Applications/ChatBotAgent/chatbot-agent --host 127.0.0.1 --port 8000 &
sleep 2
open "http://localhost:8000/ui/setup"
```

- [ ] **Step 2: Create `packaging/mac/package.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="$(dirname "$0")/../../dist"
PAYLOAD="$DIST_DIR/mac-payload"
PKG_OUT="$DIST_DIR/chatbot-agent-mac.pkg"

mkdir -p "$PAYLOAD/Applications/ChatBotAgent"

# Copy PyInstaller output
cp -r "$DIST_DIR/chatbot-agent/" "$PAYLOAD/Applications/ChatBotAgent/"

# Scripts dir
SCRIPTS_DIR="$(mktemp -d)"
cp "$(dirname "$0")/postinstall" "$SCRIPTS_DIR/postinstall"
chmod +x "$SCRIPTS_DIR/postinstall"

pkgbuild \
  --root "$PAYLOAD" \
  --scripts "$SCRIPTS_DIR" \
  --identifier "com.yourapp.chatbot-agent" \
  --version "1.0.0" \
  --install-location "/" \
  "$PKG_OUT"

echo "Built: $PKG_OUT"
```

- [ ] **Step 3: Commit**

```bash
chmod +x packaging/mac/package.sh packaging/mac/postinstall
git add packaging/mac/
git commit -m "feat: add Mac .pkg packaging script"
```

---

### Task 11: Windows Inno Setup script

**Files:**
- Create: `packaging/windows/installer.iss`

- [ ] **Step 1: Create `packaging/windows/installer.iss`**

```iss
[Setup]
AppName=ChatBot-Agent
AppVersion=1.0.0
DefaultDirName={autopf}\ChatBotAgent
DefaultGroupName=ChatBot-Agent
OutputBaseFilename=chatbot-agent-windows
OutputDir=..\..\dist
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\..\dist\chatbot-agent\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\ChatBot-Agent"; Filename: "{app}\chatbot-agent.exe"
Name: "{commondesktop}\ChatBot-Agent"; Filename: "{app}\chatbot-agent.exe"

[Run]
Filename: "{app}\chatbot-agent.exe"; Parameters: "--host 127.0.0.1 --port 8000"; \
  Flags: nowait postinstall runhidden; Description: "启动 ChatBot-Agent"
Filename: "{browserdoc}"; Parameters: "http://localhost:8000/ui/setup"; \
  Flags: postinstall shellexec; Description: "打开配置页面"
```

- [ ] **Step 2: Commit**

```bash
git add packaging/windows/installer.iss
git commit -m "feat: add Windows Inno Setup installer script"
```

---

### Task 12: Unified build script

**Files:**
- Create: `packaging/build.sh`

- [ ] **Step 1: Create `packaging/build.sh`**

```bash
#!/usr/bin/env bash
# Build frontend, then PyInstaller bundle for the current platform.
# Usage: bash packaging/build.sh [mac|windows|linux]
set -euo pipefail

PLATFORM="${1:-$(uname -s | tr '[:upper:]' '[:lower:]')}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/dist"

echo "=== Building frontend ==="
cd "$ROOT/frontend"
npm run build
cd "$ROOT"

echo "=== Building Python bundle ==="
uv run pyinstaller \
  --name chatbot-agent \
  --onedir \
  --add-data "frontend/dist:frontend/dist" \
  --add-data "skills:skills" \
  --hidden-import uvicorn.lifespan.on \
  --hidden-import uvicorn.protocols.http.auto \
  main.py

echo "=== Packaging for $PLATFORM ==="
case "$PLATFORM" in
  darwin|mac)
    bash "$ROOT/packaging/mac/package.sh"
    ;;
  linux)
    tar -czf "$DIST/chatbot-agent-linux-x64.tar.gz" -C "$DIST" chatbot-agent
    echo "Built: $DIST/chatbot-agent-linux-x64.tar.gz"
    ;;
  windows|mingw*|msys*)
    echo "Run Inno Setup compiler on packaging/windows/installer.iss"
    ;;
esac

echo "=== Done ==="
```

- [ ] **Step 2: Make executable and commit**

```bash
chmod +x packaging/build.sh
git add packaging/build.sh
git commit -m "feat: add unified build.sh for frontend + PyInstaller + platform packaging"
```

---

## Phase 4 — Integration & Branch Completion

### Task 13: Run full test suite and verify

**Files:**
- No new files

- [ ] **Step 1: Run all backend tests**

```bash
uv run pytest -v
```

Expected: All tests pass, no regressions.

- [ ] **Step 2: Build frontend and start local backend**

```bash
cd frontend && npm run build && cd ..
uv run python main.py
```

Visit `http://localhost:8000/ui/` — should serve the full app.

- [ ] **Step 3: Verify setup wizard flow**

With no `.env` file present:
1. Visit `http://localhost:8000/ui/setup`
2. Fill in a fake Anthropic key (e.g. `sk-ant-test`)
3. Click "保存并开始"
4. Should redirect to `http://localhost:8000/ui/`
5. Check that `.env` was written: `cat .env`

- [ ] **Step 4: Verify install guide detection**

1. Visit `http://localhost:8000/ui/install`
2. Should show "已检测到本地后端正在运行" (local backend is running)
3. "打开本地版" link should be present

- [ ] **Step 5: Test cloud mode skill gating**

```bash
BACKEND_MODE=cloud uv run python -c "
from src.config import settings
from src.agent.skill_registry import SkillRegistry
from pathlib import Path
reg = SkillRegistry(Path('skills'))
reg.load_all()
names = [t.name for t in reg.get_tools()]
print('Tools:', names)
assert not any('file' in n for n in names), 'file_ops should be excluded in cloud mode'
print('Cloud mode skill gating OK')
"
```

Expected: Output shows file_ops tools are absent, prints "Cloud mode skill gating OK".

- [ ] **Step 6: Final commit and push branch**

```bash
git status
git push -u origin feature/local-backend-installer
```

---

## Self-Review Notes

- `LOCAL_ONLY_SKILLS` is defined in `src/config.py` and imported in `skill_registry.py` — consistent.
- `/health` OPTIONS handler is explicit (no reliance on FastAPI CORS middleware) to ensure only this endpoint gets wildcard CORS.
- `ENV_FILE_PATH` in `setup.py` is module-level so tests can patch it without monkey-patching the file system.
- Download URLs in `InstallPage.tsx` use `/downloads/...` paths — these need to be served by the cloud backend or a CDN; this is intentionally left as a deployment concern (the URLs are easy to update).
- `packaging/build.sh` requires `pyinstaller` — add it to dev dependencies: `uv add --dev pyinstaller`.
