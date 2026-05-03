import json
import pytest
import skills.reminders.skill as m


@pytest.fixture(autouse=True)
def isolate_index(tmp_path, monkeypatch):
    """Point _INDEX_PATH to a temp dir for every test."""
    monkeypatch.setattr(m, "_INDEX_PATH", tmp_path / "reminders" / "index.json")


def test_read_index_returns_empty_list_when_file_missing():
    assert m._read_index() == []


def test_write_then_read_index_roundtrip():
    entries = [{"id": "abc", "message": "test"}]
    m._write_index(entries)
    assert m._read_index() == entries


def test_write_index_creates_parent_dirs():
    m._write_index([])
    assert m._INDEX_PATH.exists()


def test_generate_id_returns_8_char_hex():
    rid = m._generate_id()
    assert len(rid) == 8
    int(rid, 16)  # raises ValueError if not valid hex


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


def test_delete_reminder_removes_at_job_and_index_entry():
    m._write_index([
        {"id": "a1b2c3d4", "message": "买车", "scheduled_at": "2099-05-04T09:00:00",
         "at_job_id": 42, "scheduler": "at", "created_at": "2026-05-03T10:00:00"},
    ])
    with patch("subprocess.run", return_value=_cron_ok()) as mock_run:
        result = m.delete_reminder.invoke({"reminder_id": "a1b2c3d4"})
    assert "a1b2c3d4" in result or "买车" in result
    cmd = mock_run.call_args[0][0]
    assert "atrm" in cmd  # works for both str and list
    assert "42" in str(cmd)  # convert list to str for the check
    assert m._read_index() == []


def test_delete_reminder_unknown_id():
    m._write_index([])
    result = m.delete_reminder.invoke({"reminder_id": "nonexistent"})
    assert "找不到" in result


def test_delete_cron_reminder_removes_script_file():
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


def test_reminders_skill_discovered_by_registry():
    from src.agent.skill_registry import SkillRegistry
    registry = SkillRegistry(skills_dir="skills")
    registry.load_all()
    tool_names = [t.name for t in registry.get_tools()]
    assert "create_reminder" in tool_names
    assert "list_reminders" in tool_names
    assert "delete_reminder" in tool_names
