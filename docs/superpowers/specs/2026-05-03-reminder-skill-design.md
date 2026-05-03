# Reminder Skill & Agent Autonomy Design

**Date:** 2026-05-03  
**Status:** Approved

## Problem

The agent immediately says "I can't connect to your calendar" when asked to set a reminder, without attempting to use available tools (shell, file_ops) to solve the problem. Root causes:

1. **System prompt too conservative** — no instruction to try tools before giving up
2. **No dedicated reminder tool** — agent would have to improvise cron/osascript syntax every time, which is unreliable

## Solution: Approach B

Rewrite the system prompt + add a `reminders` skill with a clean API.

---

## 1. System Prompt Rewrite

**File:** `src/agent/graph.py` — `_SYSTEM_PROMPT`

Replace the 3-sentence placeholder with a directive that:

- Instructs the agent to always explore tool-based solutions before declining
- Names the available tool categories (shell, file ops, web, reminders, memory)
- Specifies that combining tools (write script → save → execute) is a valid approach
- Restricts "I can't do this" to cases where all tool paths have been genuinely exhausted, with an explanation of what was tried

---

## 2. Reminders Skill

**File:** `skills/reminders/skill.py`

### Tools

**`create_reminder(message: str, when_iso: str) -> str`**
- `message`: the reminder text
- `when_iso`: ISO 8601 datetime, e.g. `"2026-05-04T09:00:00"` — the LLM converts natural language ("tomorrow", "明天") to this format before calling the tool
- Creates an OS-level scheduled job via `at` command
- Writes metadata to `workspace/reminders/index.json`
- Returns confirmation with `reminder_id` and scheduled time
- Fallback: if `at` is unavailable, writes a cron entry instead, and notes this in the return message

**`list_reminders() -> str`**
- Reads `workspace/reminders/index.json`
- Returns a formatted list of all pending reminders (id, message, scheduled time)
- Returns empty-state message if no reminders exist

**`delete_reminder(reminder_id: str) -> str`**
- Looks up `at_job_id` from `index.json`
- Runs `atrm <at_job_id>` to remove from OS scheduler
- Removes entry from `index.json`
- Returns confirmation or error if reminder not found

### Notification Mechanism

When the scheduled time arrives, the `at` job executes:
```sh
osascript -e 'display notification "<message>" with title "Agent 提醒"'
```

### Persistence Format

`workspace/reminders/index.json`:
```json
[
  {
    "id": "a1b2c3",
    "at_job_id": 42,
    "message": "买车",
    "scheduled_at": "2026-05-04T09:00:00",
    "created_at": "2026-05-03T10:30:00",
    "scheduler": "at"
  }
]
```

---

## 3. Data Flow

```
User: "明天提醒我买车"
  │
  ▼
LLM (new system prompt)
  ├─ decides: reminders tool available, use it
  ├─ resolves "明天" → "2026-05-04T09:00:00"
  └─ calls create_reminder("买车", "2026-05-04T09:00:00")
       │
       ▼
  reminders skill
  ├─ validates: when_iso is in the future ✓
  ├─ formats at command: echo "osascript ..." | at 09:00 05/04/2026
  ├─ runs via run_shell (or subprocess directly)
  ├─ parses at_job_id from output
  ├─ appends entry to index.json (creates file if missing)
  └─ returns "已设置提醒：买车，时间：2026-05-04 09:00（at job #42）"
       │
       ▼
LLM confirms to user
```

---

## 4. Error Handling

| Situation | Behavior |
|---|---|
| `when_iso` is in the past | Return error string; LLM tells user to pick a future time |
| `at` command not found | Fall back to cron; note scheduler type in metadata and return message |
| `index.json` missing | Auto-create on first write |
| `delete_reminder` with unknown id | Return clear error; don't crash |
| `at` output parsing fails | Return raw output so LLM can relay it to user |

---

## 5. Out of Scope

- Server-restart-safe in-process scheduling (Approach C)
- Cross-platform support (Linux/Windows) — macOS only
- Push to chat session when reminder fires (requires server-initiated WebSocket messages)

---

## 6. Files Changed

| File | Change |
|---|---|
| `src/agent/graph.py` | Rewrite `_SYSTEM_PROMPT` |
| `skills/reminders/__init__.py` | New (empty) |
| `skills/reminders/skill.py` | New — 3 tools + metadata helpers |
