# Doc Parser Feature Design

**Date:** 2026-05-03  
**Status:** Approved

## Overview

Add document parsing capability to ChatBot-Agent. Users upload files through the frontend; the backend stores them in the workspace and exposes a `parse_document` LangChain tool that the Agent can call to extract plain text (as Markdown) from the uploaded file.

Parsing is powered by [MarkItDown](https://github.com/microsoft/markitdown), a Microsoft library that converts PDF, Word, Excel, PowerPoint, CSV, and plain text files to Markdown in a single unified interface.

---

## Supported Formats

`.pdf`, `.docx`, `.xlsx`, `.pptx`, `.csv`, `.txt`, `.md`

---

## Architecture

```
User (browser)
  │  POST /api/upload  (multipart/form-data)
  ▼
src/gateway/routes/upload.py
  │  saves file → workspace/uploads/<sanitized-name>
  │  returns {"path": "uploads/<name>", "size": <bytes>}
  ▼
ChatInput.tsx (frontend)
  │  pre-fills textarea: "已上传文件 `uploads/<name>`，请帮我解析"
  ▼
Agent (LangGraph)
  │  calls tool: parse_document("uploads/<name>")
  ▼
skills/doc_parser/skill.py  (MarkItDown)
  │  returns Markdown string (truncated at 50 000 chars if needed)
  ▼
Claude — answers user's question about the document
```

---

## Backend

### 1. Settings additions (`src/config.py`)

Two new fields:

| Field | Default | Purpose |
|---|---|---|
| `upload_max_bytes` | `20971520` (20 MB) | Reject files exceeding this size |
| `upload_dir` | `"uploads"` | Sub-directory under workspace for uploaded files |

The resolved upload path is `settings.workspace_path / settings.upload_dir`.

### 2. Upload route (`src/gateway/routes/upload.py`)

```
POST /api/upload
Content-Type: multipart/form-data
Body: file=<binary>
```

**Behaviour:**

1. Reject if `Content-Length` > `upload_max_bytes` → HTTP 413.
2. Reject if extension not in allowed set → HTTP 415.
3. Sanitize filename: strip path components, replace spaces with `_`, keep only `[A-Za-z0-9._-]`. If the sanitized name already exists in `uploads/`, append a timestamp suffix (e.g. `report_20260503T142301.pdf`).
4. Save to `workspace/uploads/<name>` (create directory if absent).
5. Return `{"path": "uploads/<name>", "size": <bytes>}`.

Register this router in `src/gateway/app.py` alongside the existing routers.

### 3. `doc_parser` skill (`skills/doc_parser/`)

```
skills/doc_parser/
  __init__.py      (empty)
  skill.py
```

`skill.py` exports:

```python
SKILL_META = SkillMeta(
    name="doc_parser",
    description="Parse documents (PDF, Word, Excel, CSV, etc.) and return their content as Markdown text",
    version="1.0.0",
)

TOOLS = [parse_document]
```

**`parse_document(path: str) -> str`**

- `path` is relative to the workspace root (same sandbox rules as `file_ops`).
- Resolves path through `_resolve()` (path-traversal check identical to `file_ops`).
- Calls `MarkItDown().convert(str(absolute_path))` and returns `result.text_content`.
- Truncates output at **50 000 characters** and appends `\n\n[… output truncated at 50 000 chars]` when the limit is hit.
- Returns a plain error string (never raises) on: file not found, extension not supported by MarkItDown, or any parse exception.

### 4. Dependency

Add to `pyproject.toml` `[project] dependencies`:

```
"markitdown[all]>=0.1.0",
```

---

## Frontend (`frontend/src/components/chat/ChatInput.tsx`)

Add an upload button (paperclip icon from `lucide-react`) to the left of the Textarea:

- A hidden `<input type="file">` ref is triggered on click.
- `accept` attribute lists the allowed extensions.
- On file selected: POST to `/api/upload` with `FormData`.
  - While uploading: button shows a spinner and is disabled.
  - On success: pre-fill the textarea with `已上传文件 \`uploads/<name>\`，请帮我解析` (user can edit before sending).
  - On failure: show a brief inline error below the input (`text-destructive text-xs`).
- The upload button is disabled when `disabled` prop is true (same condition as the Send button).

No new state management store is needed — local component state (`useState`) is sufficient for upload progress and error.

---

## Testing

### `tests/test_skills/test_doc_parser.py`

- Creates a small plaintext file in a temporary workspace directory.
- Calls `parse_document` with a valid relative path → asserts returned string contains expected text.
- Calls `parse_document` with a path outside workspace → asserts error string returned.
- Calls `parse_document` with a non-existent path → asserts error string returned.

### `tests/test_gateway/test_upload.py`

- POST a small valid file → assert 200, `path` starts with `uploads/`, `size` matches.
- POST a file with disallowed extension → assert 415.
- POST with `Content-Length` exceeding limit → assert 413.
- POST same filename twice → assert second response has a different (timestamped) path.

---

## Out of Scope (future)

- OCR for scanned PDFs.
- Chunking / vector search (RAG).
- Reading documents from remote URLs.
- Structured extraction (tables as JSON).
