# Doc Parser Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add document upload + parsing capability to ChatBot-Agent so users can upload files through the frontend and the Agent can extract their text via a `parse_document` tool.

**Architecture:** A new `POST /api/upload` FastAPI endpoint saves uploaded files to `workspace/uploads/`. A new `doc_parser` skill exposes a single `parse_document(path)` LangChain tool powered by MarkItDown that converts any supported file to Markdown. The frontend `ChatInput` gains a paperclip button that uploads the file and pre-fills a parse prompt.

**Tech Stack:** Python `markitdown[all]`, FastAPI `UploadFile`, LangChain `@tool`, React + lucide-react

---

## File Map

| Action | Path | Responsibility |
|--------|------|----------------|
| Modify | `pyproject.toml` | Add `markitdown[all]` dependency |
| Modify | `src/config.py` | Add `upload_max_bytes` + `upload_dir` settings |
| Create | `skills/doc_parser/__init__.py` | Package marker |
| Create | `skills/doc_parser/skill.py` | `parse_document` tool + `SKILL_META` + `TOOLS` |
| Create | `src/gateway/routes/upload.py` | `POST /api/upload` route |
| Modify | `src/gateway/app.py` | Register upload router |
| Modify | `frontend/src/api/client.ts` | Add `uploadFile` API function |
| Modify | `frontend/src/components/chat/ChatInput.tsx` | Add paperclip upload button |
| Create | `tests/test_skills/test_doc_parser.py` | Skill unit tests |
| Create | `tests/test_gateway/test_upload.py` | Upload route integration tests |

---

## Task 1: Add dependency and settings

**Files:**
- Modify: `pyproject.toml`
- Modify: `src/config.py`

- [ ] **Step 1: Add markitdown to pyproject.toml**

In `pyproject.toml`, add to the `dependencies` list after `"watchdog>=6.0.0",`:

```toml
    "markitdown[all]>=0.1.0",
```

- [ ] **Step 2: Install the new dependency**

```bash
uv sync
```

Expected: resolves and installs `markitdown` and its extras without errors.

- [ ] **Step 3: Add upload settings to src/config.py**

Replace the `Settings` class body so it reads:

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "data/agent.db"
    skills_dir: str = "skills"
    workspace_dir: str = "workspace"
    upload_dir: str = "uploads"
    upload_max_bytes: int = 20_971_520  # 20 MB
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
```

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml uv.lock src/config.py
git commit -m "feat: add markitdown dependency and upload settings"
```

---

## Task 2: doc_parser skill (TDD)

**Files:**
- Create: `skills/doc_parser/__init__.py`
- Create: `skills/doc_parser/skill.py`
- Create: `tests/test_skills/test_doc_parser.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_skills/test_doc_parser.py`:

```python
import importlib
import pytest
from pathlib import Path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path))
    import src.config as cfg_mod
    importlib.reload(cfg_mod)
    import skills.doc_parser.skill as skill_mod
    importlib.reload(skill_mod)
    return tmp_path, skill_mod


def test_parse_text_file(workspace):
    tmp_path, m = workspace
    (tmp_path / "hello.txt").write_text("Hello, world!")
    result = m.parse_document.invoke({"path": "hello.txt"})
    assert "Hello" in result


def test_parse_csv_file(workspace):
    tmp_path, m = workspace
    (tmp_path / "data.csv").write_text("name,age\nAlice,30\nBob,25")
    result = m.parse_document.invoke({"path": "data.csv"})
    assert "Alice" in result


def test_path_traversal_blocked(workspace):
    _, m = workspace
    result = m.parse_document.invoke({"path": "../../etc/passwd"})
    assert "error" in result.lower()


def test_missing_file(workspace):
    _, m = workspace
    result = m.parse_document.invoke({"path": "ghost.pdf"})
    assert "error" in result.lower()


def test_output_truncated_at_50k(workspace):
    tmp_path, m = workspace
    (tmp_path / "big.txt").write_text("x" * 60_000)
    result = m.parse_document.invoke({"path": "big.txt"})
    assert len(result) <= 50_200
    assert "truncated" in result
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/test_skills/test_doc_parser.py -v
```

Expected: `ModuleNotFoundError` or `ImportError` — `skills.doc_parser` does not exist yet.

- [ ] **Step 3: Create the skill package**

Create `skills/doc_parser/__init__.py` (empty file).

- [ ] **Step 4: Implement skills/doc_parser/skill.py**

```python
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


def _resolve(path: str) -> Path | None:
    workspace = settings.workspace_path.resolve()
    target = (workspace / path).resolve()
    if not str(target).startswith(str(workspace)):
        return None
    return target


@tool
def parse_document(path: str) -> str:
    """Parse a document in the workspace and return its content as Markdown text.
    Path is relative to the workspace root."""
    p = _resolve(path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    if not p.exists():
        return f"Error: file not found: {path}"
    if p.suffix.lower() not in _ALLOWED_SUFFIXES:
        return f"Error: unsupported file type: {p.suffix}"
    try:
        result = MarkItDown().convert(str(p))
        text = result.text_content
        if len(text) > _TRUNCATE_AT:
            text = text[:_TRUNCATE_AT] + "\n\n[… output truncated at 50 000 chars]"
        return text
    except Exception as exc:
        return f"Error: failed to parse document: {exc}"


TOOLS = [parse_document]
```

- [ ] **Step 5: Run tests to confirm they pass**

```bash
uv run pytest tests/test_skills/test_doc_parser.py -v
```

Expected: all 5 tests PASS.

- [ ] **Step 6: Commit**

```bash
git add skills/doc_parser/ tests/test_skills/test_doc_parser.py
git commit -m "feat: add doc_parser skill using MarkItDown"
```

---

## Task 3: Upload route (TDD)

**Files:**
- Create: `src/gateway/routes/upload.py`
- Modify: `src/gateway/app.py`
- Create: `tests/test_gateway/test_upload.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_gateway/test_upload.py`:

```python
import importlib
from io import BytesIO

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def upload_app(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path))
    import src.config as cfg_mod
    importlib.reload(cfg_mod)
    import src.gateway.routes.upload as upload_mod
    importlib.reload(upload_mod)
    app = FastAPI()
    app.include_router(upload_mod.router)
    return app, tmp_path


async def test_upload_valid_txt(upload_app):
    app, tmp_path = upload_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("notes.txt", BytesIO(b"hello world"), "text/plain")},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["path"] == "uploads/notes.txt"
    assert body["size"] == len(b"hello world")
    assert (tmp_path / "uploads" / "notes.txt").read_bytes() == b"hello world"


async def test_upload_disallowed_extension(upload_app):
    app, _ = upload_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("run.exe", BytesIO(b"MZ"), "application/octet-stream")},
        )
    assert resp.status_code == 415


async def test_upload_duplicate_gets_timestamp_suffix(upload_app):
    app, tmp_path = upload_app
    (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
    (tmp_path / "uploads" / "doc.txt").write_text("existing")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("doc.txt", BytesIO(b"new content"), "text/plain")},
        )
    assert resp.status_code == 200
    assert resp.json()["path"] != "uploads/doc.txt"


async def test_upload_filename_sanitized(upload_app):
    app, tmp_path = upload_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("my report.pdf", BytesIO(b"%PDF"), "application/pdf")},
        )
    assert resp.status_code == 200
    assert " " not in resp.json()["path"]
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/test_gateway/test_upload.py -v
```

Expected: `ImportError` — `src.gateway.routes.upload` does not exist yet.

- [ ] **Step 3: Implement src/gateway/routes/upload.py**

```python
import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from src.config import settings

router = APIRouter()

_ALLOWED_SUFFIXES = {".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt", ".md"}


def _sanitize(name: str) -> str:
    name = Path(name).name
    name = name.replace(" ", "_")
    name = re.sub(r"[^A-Za-z0-9._-]", "", name)
    return name or "upload"


@router.post("/api/upload")
async def upload_file(file: UploadFile) -> JSONResponse:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in _ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {suffix}")

    content = await file.read()
    if len(content) > settings.upload_max_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    safe_name = _sanitize(file.filename or "upload")
    upload_dir = (settings.workspace_path / settings.upload_dir).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)

    dest = upload_dir / safe_name
    if dest.exists():
        stem = Path(safe_name).stem
        ts = datetime.now().strftime("%Y%m%dT%H%M%S")
        safe_name = f"{stem}_{ts}{suffix}"
        dest = upload_dir / safe_name

    dest.write_bytes(content)
    return JSONResponse({"path": f"{settings.upload_dir}/{safe_name}", "size": len(content)})
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
uv run pytest tests/test_gateway/test_upload.py -v
```

Expected: all 4 tests PASS.

- [ ] **Step 5: Register the upload router in src/gateway/app.py**

Add the import after the existing router imports (around line 13):

```python
from src.gateway.routes.upload import router as upload_router
```

Add the `include_router` call after the existing three routers (around line 75):

```python
    app.include_router(upload_router)
```

- [ ] **Step 6: Run full test suite to confirm no regressions**

```bash
uv run pytest -v
```

Expected: all tests PASS.

- [ ] **Step 7: Commit**

```bash
git add src/gateway/routes/upload.py src/gateway/app.py tests/test_gateway/test_upload.py
git commit -m "feat: add POST /api/upload endpoint"
```

---

## Task 4: Frontend upload button

**Files:**
- Modify: `frontend/src/api/client.ts`
- Modify: `frontend/src/components/chat/ChatInput.tsx`

- [ ] **Step 1: Add uploadFile to frontend/src/api/client.ts**

Append to the end of the file:

```typescript
export async function uploadFile(file: File): Promise<{ path: string; size: number }> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch('/api/upload', { method: 'POST', body: form })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}
```

- [ ] **Step 2: Rewrite frontend/src/components/chat/ChatInput.tsx**

Replace the entire file content with:

```tsx
import { useRef, useState, type ChangeEvent, type KeyboardEvent } from 'react'
import { Loader2, Paperclip, Send } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { uploadFile } from '@/api/client'

const ALLOWED = '.pdf,.docx,.xlsx,.pptx,.csv,.txt,.md'

interface Props {
  onSend: (text: string) => void
  disabled?: boolean
}

export function ChatInput({ onSend, disabled }: Props) {
  const textRef = useRef<HTMLTextAreaElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)

  const submit = () => {
    const text = textRef.current?.value.trim() ?? ''
    if (!text || disabled) return
    onSend(text)
    if (textRef.current) textRef.current.value = ''
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    e.target.value = ''
    setUploadError(null)
    setUploading(true)
    try {
      const { path } = await uploadFile(file)
      if (textRef.current) {
        textRef.current.value = `已上传文件 \`${path}\`，请帮我解析`
        textRef.current.focus()
      }
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : '上传失败')
    } finally {
      setUploading(false)
    }
  }

  const busy = disabled || uploading

  return (
    <div className="border-t px-4 py-3">
      <div className="mx-auto flex max-w-3xl flex-col gap-1">
        <div className="flex items-end gap-2">
          <input
            ref={fileRef}
            type="file"
            accept={ALLOWED}
            className="hidden"
            onChange={handleFileChange}
          />
          <Button
            size="icon"
            variant="ghost"
            onClick={() => fileRef.current?.click()}
            disabled={busy}
            className="shrink-0"
            title="上传文件"
          >
            {uploading ? <Loader2 size={16} className="animate-spin" /> : <Paperclip size={16} />}
          </Button>
          <Textarea
            ref={textRef}
            rows={1}
            placeholder="Message… (Enter to send, Shift+Enter for new line)"
            className="max-h-36 min-h-[44px] resize-none"
            onKeyDown={handleKeyDown}
            disabled={busy}
          />
          <Button size="icon" onClick={submit} disabled={busy} className="shrink-0">
            {disabled ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Send size={16} />
            )}
          </Button>
        </div>
        {uploadError && (
          <p className="text-xs text-destructive">{uploadError}</p>
        )}
      </div>
    </div>
  )
}
```

- [ ] **Step 3: Build the frontend**

```bash
cd frontend && npm run build
```

Expected: build succeeds with no TypeScript errors.

- [ ] **Step 4: Start the backend and test manually**

```bash
cd /path/to/ChatBot-Agent && uv run python main.py
```

Open `http://localhost:8000/ui` in a browser. Click the paperclip icon, select a `.txt` or `.csv` file. Verify:
- The textarea pre-fills with `已上传文件 \`uploads/<filename>\`，请帮我解析`
- The file appears in the `workspace/uploads/` directory
- Sending the message causes the Agent to call `parse_document` and return the file content

- [ ] **Step 5: Commit**

```bash
git add frontend/src/api/client.ts frontend/src/components/chat/ChatInput.tsx
git commit -m "feat: add file upload button to ChatInput"
```
