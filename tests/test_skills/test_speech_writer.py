import importlib
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path))
    import src.config as cfg_mod
    importlib.reload(cfg_mod)
    import skills.speech_writer.skill as skill_mod
    importlib.reload(skill_mod)
    return tmp_path, skill_mod


def test_outline_speech_saves_file(workspace):
    tmp_path, m = workspace
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 测试大纲\n## 开场\n要点一"
        result = m.outline_speech.invoke({
            "topic": "人工智能", "style": "通用",
            "duration_minutes": 20, "output_path": "",
        })
    assert "speeches/" in result
    assert (tmp_path / result).exists()
    assert (tmp_path / result).read_text(encoding="utf-8") == "# 测试大纲\n## 开场\n要点一"


def test_outline_speech_reads_reference_files(workspace):
    tmp_path, m = workspace
    (tmp_path / "notes.txt").write_text("机器学习笔记内容", encoding="utf-8")
    captured = {}

    def fake_invoke(prompt):
        captured["prompt"] = prompt
        r = MagicMock()
        r.content = "# 大纲"
        return r

    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.side_effect = fake_invoke
        m.outline_speech.invoke({
            "topic": "ML", "files": ["notes.txt"],
            "style": "通用", "duration_minutes": 20, "output_path": "",
        })
    assert "机器学习笔记内容" in captured["prompt"]


def test_outline_speech_blocks_path_traversal(workspace):
    _, m = workspace
    with patch("skills.speech_writer.skill.ChatOpenAI"):
        result = m.outline_speech.invoke({
            "topic": "test", "files": ["../../etc/passwd"],
            "style": "通用", "duration_minutes": 20, "output_path": "",
        })
    assert "error" in result.lower()


def test_outline_speech_missing_reference_file(workspace):
    _, m = workspace
    with patch("skills.speech_writer.skill.ChatOpenAI"):
        result = m.outline_speech.invoke({
            "topic": "test", "files": ["ghost.txt"],
            "style": "通用", "duration_minutes": 20, "output_path": "",
        })
    assert "error" in result.lower()
    assert "not found" in result.lower()
