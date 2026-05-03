# Reminder Skill & Agent Autonomy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rewrite the agent system prompt to enforce tool-first problem solving, and add a `reminders` skill that creates macOS system notification reminders via the `at` command (with cron fallback).

**Architecture:** Two independent changes — (1) update `_SYSTEM_PROMPT` in `graph.py` so the LLM exhausts all tool options before declining; (2) create `skills/reminders/skill.py` with three tools (`create_reminder`, `list_reminders`, `delete_reminder`) backed by the macOS `at` command and a JSON metadata file at `workspace/reminders/index.json`.

**Tech Stack:** Python 3.12+, LangChain `@tool`, macOS `at`/`cron`/`osascript`, `subprocess`, `pytest`.

---

## File Map

| Action | File | Responsibility |
|---|---|---|
| Modify | `src/agent/graph.py` | Rewrite `_SYSTEM_PROMPT` |
| Create | `skills/reminders/__init__.py` | Package marker (empty) |
| Create | `skills/reminders/skill.py` | 3 tools + metadata helpers |
| Create | `tests/test_skills/test_reminders.py` | Unit tests for all 3 tools + registry smoke test |

---

### Task 1: Rewrite system prompt

**Files:**
- Modify: `src/agent/graph.py:9-13`

- [ ] **Step 1: Replace `_SYSTEM_PROMPT`**

Open `src/agent/graph.py`. Replace lines 9–13 (the old 3-sentence prompt) with:

```python
_SYSTEM_PROMPT = (
    "You are a resourceful AI agent with access to the following tools: "
    "shell (run any shell command), file operations (read/write/list files), "
    "web search, web fetch, memory (persistent key-value store), and "
    "reminders (create/list/delete macOS system notifications).\n\n"
    "Core rules:\n"
    "1. When given any request, first think: which tool or combination of tools can solve this? "
    "Shell + file ops can write and execute arbitrary scripts. "
    "Reminders can schedule macOS notifications. Web search can find APIs you don't know.\n"
    "2. Combining tools is valid: write a script, save it, then run it via shell.\n"
    "3. Only tell the user you cannot complete something after genuinely trying all relevant "
    "tools and hitting a hard limit. When you do decline, explain what you tried and where it failed.\n"
    "4. Be concise. Show results, not commentary about using tools."
)
```

- [ ] **Step 2: Verify the change**

```bash
grep -c "Core rules" src/agent/graph.py
```

Expected output: `1`

- [ ] **Step 3: Commit**

```bash
git add src/agent/graph.py
git commit -m "feat: rewrite system prompt to enforce tool-first problem solving"
```

---

### Task 2: Scaffold reminders skill with metadata helpers

**Files:**
- Create: `skills/reminders/__init__.py`
- Create: `skills/reminders/skill.py` (helpers + empty TOOLS list)
- Create: `tests/test_skills/test_reminders.py` (metadata helper tests)

- [ ] **Step 1: Write failing tests for metadata helpers**

Create `tests/test_skills/test_reminders.py`:

```python
import json
import pytest
import skills.reminders.skill as m


@pytest.fixture(autouse=True)
def isolate_index(tmp_path, monkeypatch):
    """Point _INDEX_PATH to a temp dir for every test."""
    monkeypatch.setattr(m, "_INDEX_PATH", tmp_path / "reminders" / "index.json")


def test_read_index_returns_empty_list_when_file_missing():
    assert m._read_index() == []


def test_write_then_read_index_roundtrip(tmp_path):
    entries = [{"id": "abc", "message": "test"}]
    m._write_index(entries)
    assert m._read_index() == entries


def test_write_index_creates_parent_dirs(tmp_path):
    m._write_index([])
    assert m._INDEX_PATH.exists()


def test_generate_id_returns_8_char_hex():
    rid = m._generate_id()
    assert len(rid) == 8
    int(rid, 16)  # raises ValueError if not valid hex
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_skills/test_reminders.py -v
```

Expected: `ModuleNotFoundError: No module named 'skills.reminders'`

- [ ] **Step 3: Create the package files**

Create `skills/reminders/__init__.py` (empty file — just create it):

```bash
touch skills/reminders/__init__.py
```

Create `skills/reminders/skill.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_skills/test_reminders.py -v
```

Expected: 4 PASS

- [ ] **Step 5: Commit**

```bash
git add skills/reminders/ tests/test_skills/test_reminders.py
git commit -m "feat: scaffold reminders skill with metadata helpers"
```

---

### Task 3: Implement `create_reminder` tool

**Files:**
- Modify: `skills/reminders/skill.py` — add `create_reminder`, update `TOOLS`
- Modify: `tests/test_skills/test_reminders.py` — add 5 tests

- [ ] **Step 1: Write failing tests**

Append to `tests/test_skills/test_reminders.py`:

```python
from unittest.mock import MagicMock, patch


def _at_success(job_id: int = 42) -> MagicMock:
    r = MagicMock()
    r.returncode = 0
    r.stderr = f"job {job_id} at Mon May  4 09:00:00 2099"
    r.stdout = ""
    return r


def _at_not_found() -> MagicMock:
    r = MagicMock()
    r.returncode = 127
    r.stderr = "at: command not found"
    r.stdout = ""
    return r


def _cron_ok() -> MagicMock:
    r = MagicMock()
    r.returncode = 0
    r.stderr = ""
    r.stdout = ""
    return r


def test_create_reminder_rejects_past_time():
    result = m.create_reminder.invoke({"message": "test", "when_iso": "2020-01-01T00:00:00"})
    assert "past" in result.lower()


def test_create_reminder_rejects_invalid_iso():
    result = m.create_reminder.invoke({"message": "test", "when_iso": "not-a-date"})
    assert "invalid" in result.lower()


def test_create_reminder_uses_at_command():
    with patch("subprocess.run", return_value=_at_success(42)) as mock_run:
        result = m.create_reminder.invoke({"message": "买车", "when_iso": "2099-05-04T09:00:00"})
    assert "2099-05-04" in result
    assert "买车" in result
    cmd = mock_run.call_args[0][0]
    assert "at" in cmd
    assert "osascript" in cmd


def test_create_reminder_writes_to_index():
    with patch("subprocess.run", return_value=_at_success(42)):
        m.create_reminder.invoke({"message": "买车", "when_iso": "2099-05-04T09:00:00"})
    entries = m._read_index()
    assert len(entries) == 1
    assert entries[0]["message"] == "买车"
    assert entries[0]["at_job_id"] == 42
    assert entries[0]["scheduler"] == "at"


def test_create_reminder_falls_back_to_cron_when_at_unavailable():
    with patch("subprocess.run", side_effect=[_at_not_found(), _cron_ok(), _cron_ok()]):
        result = m.create_reminder.invoke({"message": "买车", "when_iso": "2099-05-04T09:00:00"})
    entries = m._read_index()
    assert entries[0]["scheduler"] == "cron"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_skills/test_reminders.py -k "create_reminder" -v
```

Expected: `AttributeError` — `create_reminder` not yet defined.

- [ ] **Step 3: Implement `create_reminder`**

In `skills/reminders/skill.py`, replace `TOOLS = []` with the following implementation and updated TOOLS:

```python
@tool
def create_reminder(message: str, when_iso: str) -> str:
    """Create a macOS system notification reminder.

    Args:
        message: The reminder text to display in the notification.
        when_iso: ISO 8601 datetime string, e.g. '2026-05-04T09:00:00'.
                  Convert natural language like 'tomorrow 9am' to this format before calling.
    """
    try:
        when = datetime.fromisoformat(when_iso)
    except ValueError:
        return f"Error: invalid datetime format '{when_iso}'. Use ISO 8601, e.g. '2026-05-04T09:00:00'"

    if when <= datetime.now():
        return f"Error: reminder time {when_iso} is in the past. Please provide a future time."

    safe_msg = message.replace("'", "\\'").replace('"', '\\"')
    notification_cmd = f'osascript -e \'display notification "{safe_msg}" with title "Agent 提醒"\''

    at_time = when.strftime("%H:%M %m/%d/%Y")
    at_result = subprocess.run(
        f"echo '{notification_cmd}' | at {at_time}",
        shell=True, capture_output=True, text=True, timeout=10,
    )

    if at_result.returncode == 0 and "command not found" not in (at_result.stderr or ""):
        match = re.search(r"job (\d+)", at_result.stderr)
        at_job_id = int(match.group(1)) if match else None
        scheduler = "at"
        script_id = None
    else:
        script_id = _generate_id()
        script_path = _INDEX_PATH.parent / f"{script_id}.sh"
        _INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(
            f"#!/bin/bash\n"
            f"{notification_cmd}\n"
            f'crontab -l | grep -v "{script_path}" | crontab -\n'
        )
        cron_time = when.strftime("%M %H %d %m")
        subprocess.run(
            f'(crontab -l 2>/dev/null; echo "{cron_time} * /bin/bash {script_path}") | crontab -',
            shell=True, capture_output=True, text=True, timeout=10,
        )
        at_job_id = None
        scheduler = "cron"

    reminder_id = script_id or _generate_id()
    entry = {
        "id": reminder_id,
        "at_job_id": at_job_id,
        "message": message,
        "scheduled_at": when_iso,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "scheduler": scheduler,
    }
    entries = _read_index()
    entries.append(entry)
    _write_index(entries)

    scheduled_str = when.strftime("%Y-%m-%d %H:%M")
    job_info = f"at job #{at_job_id}" if scheduler == "at" else "cron job"
    return f"已设置提醒：{message}，时间：{scheduled_str}（{job_info}，id: {reminder_id}）"


TOOLS = [create_reminder]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_skills/test_reminders.py -k "create_reminder" -v
```

Expected: 5 PASS

- [ ] **Step 5: Commit**

```bash
git add skills/reminders/skill.py tests/test_skills/test_reminders.py
git commit -m "feat: implement create_reminder tool with at/cron scheduler"
```

---

### Task 4: Implement `list_reminders` tool

**Files:**
- Modify: `skills/reminders/skill.py` — add `list_reminders`, update `TOOLS`
- Modify: `tests/test_skills/test_reminders.py` — add 2 tests

- [ ] **Step 1: Write failing tests**

Append to `tests/test_skills/test_reminders.py`:

```python
def test_list_reminders_empty():
    result = m.list_reminders.invoke({})
    assert "没有" in result


def test_list_reminders_shows_entries():
    m._write_index([
        {"id": "a1b2c3d4", "message": "买车", "scheduled_at": "2099-05-04T09:00:00",
         "at_job_id": 42, "scheduler": "at", "created_at": "2026-05-03T10:00:00"},
        {"id": "e5f6a7b8", "message": "买菜", "scheduled_at": "2099-05-05T08:00:00",
         "at_job_id": 43, "scheduler": "at", "created_at": "2026-05-03T11:00:00"},
    ])
    result = m.list_reminders.invoke({})
    assert "买车" in result
    assert "买菜" in result
    assert "a1b2c3d4" in result
    assert "e5f6a7b8" in result
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_skills/test_reminders.py -k "list_reminders" -v
```

Expected: `AttributeError` — `list_reminders` not yet defined.

- [ ] **Step 3: Implement `list_reminders`**

In `skills/reminders/skill.py`, add after `create_reminder` and before `TOOLS`:

```python
@tool
def list_reminders() -> str:
    """List all pending reminders."""
    entries = _read_index()
    if not entries:
        return "没有待执行的提醒。"
    lines = ["待执行的提醒："]
    for e in entries:
        lines.append(
            f"  [{e['id']}] {e['scheduled_at']} — {e['message']} ({e['scheduler']})"
        )
    return "\n".join(lines)
```

Update `TOOLS`:

```python
TOOLS = [create_reminder, list_reminders]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_skills/test_reminders.py -k "list_reminders" -v
```

Expected: 2 PASS

- [ ] **Step 5: Commit**

```bash
git add skills/reminders/skill.py tests/test_skills/test_reminders.py
git commit -m "feat: implement list_reminders tool"
```

---

### Task 5: Implement `delete_reminder` tool

**Files:**
- Modify: `skills/reminders/skill.py` — add `delete_reminder`, update `TOOLS`
- Modify: `tests/test_skills/test_reminders.py` — add 3 tests

- [ ] **Step 1: Write failing tests**

Append to `tests/test_skills/test_reminders.py`:

```python
def test_delete_reminder_removes_at_job_and_index_entry():
    m._write_index([
        {"id": "a1b2c3d4", "message": "买车", "scheduled_at": "2099-05-04T09:00:00",
         "at_job_id": 42, "scheduler": "at", "created_at": "2026-05-03T10:00:00"},
    ])
    with patch("subprocess.run", return_value=_cron_ok()) as mock_run:
        result = m.delete_reminder.invoke({"reminder_id": "a1b2c3d4"})
    assert "a1b2c3d4" in result or "买车" in result
    cmd = mock_run.call_args[0][0]
    assert "atrm" in cmd and "42" in cmd
    assert m._read_index() == []


def test_delete_reminder_unknown_id():
    m._write_index([])
    result = m.delete_reminder.invoke({"reminder_id": "nonexistent"})
    assert "找不到" in result


def test_delete_cron_reminder_removes_script_file(tmp_path):
    script_path = m._INDEX_PATH.parent / "a1b2c3d4.sh"
    m._INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text("#!/bin/bash\necho hi\n")
    m._write_index([
        {"id": "a1b2c3d4", "message": "买车", "scheduled_at": "2099-05-04T09:00:00",
         "at_job_id": None, "scheduler": "cron", "created_at": "2026-05-03T10:00:00"},
    ])
    with patch("subprocess.run", return_value=_cron_ok()):
        m.delete_reminder.invoke({"reminder_id": "a1b2c3d4"})
    assert not script_path.exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_skills/test_reminders.py -k "delete_reminder" -v
```

Expected: `AttributeError` — `delete_reminder` not yet defined.

- [ ] **Step 3: Implement `delete_reminder`**

In `skills/reminders/skill.py`, add after `list_reminders` and before `TOOLS`:

```python
@tool
def delete_reminder(reminder_id: str) -> str:
    """Delete a pending reminder by its id.

    Args:
        reminder_id: The 8-character id returned when the reminder was created.
                     Use list_reminders() to see all ids.
    """
    entries = _read_index()
    target = next((e for e in entries if e["id"] == reminder_id), None)
    if target is None:
        return f"找不到 id 为 {reminder_id!r} 的提醒。"

    if target["scheduler"] == "at" and target.get("at_job_id") is not None:
        subprocess.run(
            f"atrm {target['at_job_id']}",
            shell=True, capture_output=True, text=True, timeout=10,
        )
    elif target["scheduler"] == "cron":
        script_path = _INDEX_PATH.parent / f"{reminder_id}.sh"
        if script_path.exists():
            script_path.unlink()

    updated = [e for e in entries if e["id"] != reminder_id]
    _write_index(updated)
    return f"已删除提醒 [{reminder_id}]：{target['message']}（原定 {target['scheduled_at']}）"
```

Update `TOOLS`:

```python
TOOLS = [create_reminder, list_reminders, delete_reminder]
```

- [ ] **Step 4: Run all tests to verify they pass**

```bash
pytest tests/test_skills/test_reminders.py -v
```

Expected: all tests PASS

- [ ] **Step 5: Commit**

```bash
git add skills/reminders/skill.py tests/test_skills/test_reminders.py
git commit -m "feat: implement delete_reminder tool"
```

---

### Task 6: Verify skill auto-discovery and check for regressions

The `SkillRegistry` scans `skills/` and loads any subdirectory containing `skill.py` that exports `SKILL_META` and `TOOLS`. No manual registration needed.

**Files:**
- Modify: `tests/test_skills/test_reminders.py` — add 1 smoke test

- [ ] **Step 1: Write the smoke test**

Append to `tests/test_skills/test_reminders.py`:

```python
def test_reminders_skill_discovered_by_registry():
    from src.agent.skill_registry import SkillRegistry
    registry = SkillRegistry(skills_dir="skills")
    registry.load_all()
    tool_names = [t.name for t in registry.get_tools()]
    assert "create_reminder" in tool_names
    assert "list_reminders" in tool_names
    assert "delete_reminder" in tool_names
```

- [ ] **Step 2: Run the smoke test**

```bash
pytest tests/test_skills/test_reminders.py::test_reminders_skill_discovered_by_registry -v
```

Expected: PASS

- [ ] **Step 3: Run the full test suite**

```bash
pytest tests/ -v
```

Expected: all pre-existing tests PASS, all new reminder tests PASS, zero regressions.

- [ ] **Step 4: Commit**

```bash
git add tests/test_skills/test_reminders.py
git commit -m "test: verify reminders skill auto-discovery by SkillRegistry"
```
