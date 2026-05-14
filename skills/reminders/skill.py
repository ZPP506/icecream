import json
import re
import shlex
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

    quoted_msg = shlex.quote(message)
    notification_cmd = f"osascript -e 'display notification {quoted_msg} with title \"Agent 提醒\"'"

    at_time = when.strftime("%H:%M %m/%d/%Y")
    at_result = subprocess.run(
        f"echo '{notification_cmd}' | at {at_time}",
        shell=True, capture_output=True, text=True, timeout=10,
    )

    if at_result.returncode == 0 and "command not found" not in (at_result.stderr or ""):
        match = re.search(r"^job (\d+) at", at_result.stderr, re.MULTILINE)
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
            f'(crontab -l 2>/dev/null; echo "{cron_time} * /bin/bash {shlex.quote(str(script_path))}") | crontab -',
            shell=True, capture_output=True, text=True, timeout=10,
        )
        at_job_id = None
        scheduler = "cron"

    if scheduler == "at":
        reminder_id = _generate_id()
    else:  # cron
        reminder_id = script_id  # same as script filename for easy deletion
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


@tool
def list_reminders() -> str:
    """List all pending reminders."""
    entries = _read_index()
    if not entries:
        return "没有待执行的提醒。"
    lines = ["待执行的提醒："]
    for e in entries:
        lines.append(
            f"  [{e.get('id', '?')}] {e.get('scheduled_at', '?')} — {e.get('message', '?')} ({e.get('scheduler', '?')})"
        )
    return "\n".join(lines)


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
            ["atrm", str(target["at_job_id"])],
            capture_output=True, text=True, timeout=10,
        )
    elif target["scheduler"] == "cron":
        script_path = _INDEX_PATH.parent / f"{reminder_id}.sh"
        if script_path.exists():
            script_path.unlink()

    updated = [e for e in entries if e["id"] != reminder_id]
    _write_index(updated)
    return f"已删除提醒 [{reminder_id}]：{target.get('message', '?')}（原定 {target.get('scheduled_at', '?')}）"


TOOLS = [create_reminder, list_reminders, delete_reminder]
