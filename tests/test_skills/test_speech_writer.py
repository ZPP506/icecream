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
    assert result == "speeches/人工智能_outline.md"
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


def test_outline_speech_no_files(workspace):
    tmp_path, m = workspace
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 大纲"
        result = m.outline_speech.invoke({
            "topic": "测试", "style": "通用",
            "duration_minutes": 10, "output_path": "speeches/test.md",
        })
    assert result == "speeches/test.md"
    assert (tmp_path / "speeches" / "test.md").exists()


def test_outline_speech_blocks_path_traversal(workspace):
    _, m = workspace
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


def test_outline_speech_blocks_output_path_traversal(workspace):
    _, m = workspace
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 大纲"
        result = m.outline_speech.invoke({
            "topic": "test", "style": "通用",
            "duration_minutes": 20, "output_path": "../../evil.md",
        })
    assert "error" in result.lower()


def test_write_speech_saves_file(workspace):
    tmp_path, m = workspace
    (tmp_path / "speeches").mkdir(parents=True, exist_ok=True)
    (tmp_path / "speeches" / "ai_outline.md").write_text(
        "# 大纲\n## 开场\n要点", encoding="utf-8"
    )
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 讲稿\n## 开场\n大家好..."
        result = m.write_speech.invoke({
            "outline_path": "speeches/ai_outline.md",
            "output_path": "",
        })
    assert result == "speeches/ai.md"
    assert (tmp_path / result).exists()
    assert "大家好" in (tmp_path / result).read_text(encoding="utf-8")


def test_write_speech_missing_outline(workspace):
    _, m = workspace
    result = m.write_speech.invoke({
        "outline_path": "speeches/nonexistent.md",
        "output_path": "",
    })
    assert "error" in result.lower()
    assert "not found" in result.lower()


def test_write_speech_custom_output_path(workspace):
    tmp_path, m = workspace
    (tmp_path / "outline.md").write_text("# 大纲\n## 第一节", encoding="utf-8")
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 讲稿内容"
        result = m.write_speech.invoke({
            "outline_path": "outline.md",
            "output_path": "speeches/custom.md",
        })
    assert result == "speeches/custom.md"
    assert (tmp_path / "speeches" / "custom.md").exists()


def test_write_speech_derives_path_from_non_outline(workspace):
    tmp_path, m = workspace
    (tmp_path / "speeches").mkdir(parents=True, exist_ok=True)
    (tmp_path / "speeches" / "talk.md").write_text("# 大纲\n## 开场", encoding="utf-8")
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 讲稿"
        result = m.write_speech.invoke({
            "outline_path": "speeches/talk.md",
            "output_path": "",
        })
    assert result == "speeches/talk_speech.md"
    assert (tmp_path / "speeches" / "talk_speech.md").exists()


def test_revise_section_updates_file(workspace):
    tmp_path, m = workspace
    speech = "# 我的演讲\n\n## 开场\n大家好。\n\n## 结尾\n谢谢大家。"
    (tmp_path / "speech.md").write_text(speech, encoding="utf-8")
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = (
            "# 我的演讲\n\n## 开场\n修改后的开场内容。\n\n## 结尾\n谢谢大家。"
        )
        result = m.revise_section.invoke({
            "speech_path": "speech.md",
            "section": "开场",
            "instruction": "更有力，加入具体数据",
            "output_path": "",
        })
    assert result == "speech.md"
    updated = (tmp_path / "speech.md").read_text(encoding="utf-8")
    assert "修改后的开场内容" in updated


def test_revise_section_not_found(workspace):
    tmp_path, m = workspace
    (tmp_path / "speech.md").write_text(
        "# 演讲\n\n## 开场\n内容。\n\n## 结尾\n再见。", encoding="utf-8"
    )
    result = m.revise_section.invoke({
        "speech_path": "speech.md",
        "section": "不存在的章节",
        "instruction": "修改",
        "output_path": "",
    })
    assert "error" in result.lower()
    assert "not found" in result.lower()
    assert "开场" in result


def test_revise_section_missing_file(workspace):
    _, m = workspace
    result = m.revise_section.invoke({
        "speech_path": "ghost.md",
        "section": "开场",
        "instruction": "修改",
        "output_path": "",
    })
    assert "error" in result.lower()
    assert "not found" in result.lower()


def test_revise_section_custom_output_path(workspace):
    tmp_path, m = workspace
    speech = "# 演讲\n\n## 开场\n内容。"
    (tmp_path / "speech.md").write_text(speech, encoding="utf-8")
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 演讲\n\n## 开场\n新内容。"
        result = m.revise_section.invoke({
            "speech_path": "speech.md",
            "section": "开场",
            "instruction": "改写",
            "output_path": "speeches/revised.md",
        })
    assert result == "speeches/revised.md"
    assert (tmp_path / "speeches" / "revised.md").exists()


def test_revise_section_blocks_path_traversal(workspace):
    _, m = workspace
    result = m.revise_section.invoke({
        "speech_path": "../../etc/passwd",
        "section": "开场",
        "instruction": "修改",
        "output_path": "",
    })
    assert "error" in result.lower()
    assert "not allowed" in result.lower()


def test_revise_section_blocks_output_path_traversal(workspace):
    tmp_path, m = workspace
    (tmp_path / "speech.md").write_text("# 演讲\n\n## 开场\n内容。", encoding="utf-8")
    with patch("skills.speech_writer.skill.ChatOpenAI") as mock_cls:
        mock_cls.return_value.invoke.return_value.content = "# 演讲\n\n## 开场\n新内容。"
        result = m.revise_section.invoke({
            "speech_path": "speech.md",
            "section": "开场",
            "instruction": "改写",
            "output_path": "../../evil.md",
        })
    assert "error" in result.lower()
    assert "not allowed" in result.lower()
