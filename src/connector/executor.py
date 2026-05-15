import json
import time
from pathlib import Path

from src.config import settings

from skills.file_ops.skill import list_dir, read_file, write_file
from skills.reminders.skill import create_reminder, delete_reminder, list_reminders
from skills.secrets.skill import delete_secret, get_secret, list_secrets, set_secret
from skills.shell.skill import run_shell
from skills.speech_writer.skill import outline_speech, revise_section, write_speech


class ConnectorExecutor:
    def __init__(self) -> None:
        self._audit_file = Path(settings.workspace_dir) / "connector" / "audit.log"
        self._audit_file.parent.mkdir(parents=True, exist_ok=True)
        self._handlers = {
            "read_file": self._read_file,
            "write_file": self._write_file,
            "list_dir": self._list_dir,
            "run_shell": self._run_shell,
            "create_reminder": self._create_reminder,
            "list_reminders": self._list_reminders,
            "delete_reminder": self._delete_reminder,
            "list_secrets": self._list_secrets,
            "get_secret": self._get_secret,
            "set_secret": self._set_secret,
            "delete_secret": self._delete_secret,
            "outline_speech": self._outline_speech,
            "write_speech": self._write_speech,
            "revise_section": self._revise_section,
        }

    def execute(self, tool_name: str, arguments: dict) -> dict:
        handler = self._handlers.get(tool_name)
        if handler is None:
            return {"ok": False, "error": f"unknown tool: {tool_name}"}
        try:
            output = handler(arguments)
            self._audit(tool_name, arguments, True, output[:500])
            return {"ok": True, "output": output}
        except Exception as exc:
            self._audit(tool_name, arguments, False, str(exc))
            return {"ok": False, "error": str(exc)}

    def _audit(self, tool_name: str, arguments: dict, ok: bool, message: str) -> None:
        rec = {
            "ts": int(time.time() * 1000),
            "tool": tool_name,
            "ok": ok,
            "arguments": arguments,
            "message": message,
        }
        with self._audit_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def _read_file(self, arguments: dict) -> str:
        return read_file.invoke({"path": arguments["path"]})

    def _write_file(self, arguments: dict) -> str:
        return write_file.invoke(
            {"path": arguments["path"], "content": arguments.get("content", "")}
        )

    def _list_dir(self, arguments: dict) -> str:
        return list_dir.invoke({"path": arguments.get("path", ".")})

    def _run_shell(self, arguments: dict) -> str:
        timeout = int(arguments.get("timeout", settings.shell_timeout_seconds))
        cwd = arguments.get("cwd", "")
        return run_shell.invoke({"command": arguments["command"], "timeout": timeout, "cwd": cwd})

    def _create_reminder(self, arguments: dict) -> str:
        return create_reminder.invoke(
            {"message": arguments["message"], "when_iso": arguments["when_iso"]}
        )

    def _list_reminders(self, arguments: dict) -> str:
        _ = arguments
        return list_reminders.invoke({})

    def _delete_reminder(self, arguments: dict) -> str:
        return delete_reminder.invoke({"reminder_id": arguments["reminder_id"]})

    def _list_secrets(self, arguments: dict) -> str:
        return list_secrets.invoke({})

    def _get_secret(self, arguments: dict) -> str:
        return get_secret.invoke({"name": arguments["name"]})

    def _set_secret(self, arguments: dict) -> str:
        return set_secret.invoke({
            "name": arguments["name"],
            "value": arguments["value"],
            "description": arguments.get("description", ""),
        })

    def _delete_secret(self, arguments: dict) -> str:
        return delete_secret.invoke({"name": arguments["name"]})

    def _outline_speech(self, arguments: dict) -> str:
        return outline_speech.invoke({
            "topic": arguments["topic"],
            "style": arguments.get("style", "通用"),
            "duration_minutes": int(arguments.get("duration_minutes", 20)),
            "output_path": arguments.get("output_path", ""),
            "files": arguments.get("files"),
        })

    def _write_speech(self, arguments: dict) -> str:
        return write_speech.invoke({
            "outline_path": arguments["outline_path"],
            "files": arguments.get("files"),
            "output_path": arguments.get("output_path", ""),
        })

    def _revise_section(self, arguments: dict) -> str:
        return revise_section.invoke({
            "speech_path": arguments["speech_path"],
            "section": arguments["section"],
            "instruction": arguments["instruction"],
            "output_path": arguments.get("output_path", ""),
        })
