import importlib
import pytest
from pathlib import Path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path))
    import src.config as cfg_mod
    importlib.reload(cfg_mod)
    import skills.file_ops.skill as skill_mod
    importlib.reload(skill_mod)
    return tmp_path, skill_mod


def test_write_then_read(workspace):
    _, m = workspace
    result = m.write_file.invoke({"path": "notes.txt", "content": "hello world"})
    assert "written" in result.lower()
    content = m.read_file.invoke({"path": "notes.txt"})
    assert content == "hello world"


def test_list_dir(workspace):
    tmp_path, m = workspace
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    result = m.list_dir.invoke({"path": "."})
    assert "a.txt" in result
    assert "b.txt" in result


def test_path_traversal_blocked(workspace):
    _, m = workspace
    result = m.read_file.invoke({"path": "../../etc/passwd"})
    assert "not allowed" in result.lower() or "error" in result.lower()


def test_read_missing_file(workspace):
    _, m = workspace
    result = m.read_file.invoke({"path": "does_not_exist.txt"})
    assert "not found" in result.lower() or "error" in result.lower()
