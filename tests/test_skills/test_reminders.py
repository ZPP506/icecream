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
