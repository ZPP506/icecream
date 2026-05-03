import importlib
import pytest
from pathlib import Path

from skills.doc_parser.skill import _TRUNCATE_AT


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
    assert len(result) <= _TRUNCATE_AT + 100
    assert "truncated" in result


def test_unsupported_file_type(workspace):
    tmp_path, m = workspace
    (tmp_path / "binary.exe").write_bytes(b"\x00\x01")
    result = m.parse_document.invoke({"path": "binary.exe"})
    assert "error" in result.lower()
    assert "unsupported" in result.lower()
