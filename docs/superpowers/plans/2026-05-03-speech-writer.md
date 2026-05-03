# Speech Writer Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `speech_writer` skill with three tools — `outline_speech`, `write_speech`, `revise_section` — that call DeepSeek internally to generate and save speech scripts to the workspace.

**Architecture:** Each tool resolves paths through the same workspace sandbox as `doc_parser`/`file_ops`, reads reference files, calls DeepSeek via `ChatOpenAI`, and saves output as a Markdown file. Tests mock `ChatOpenAI` so no real API calls are made.

**Tech Stack:** Python, `langchain_openai.ChatOpenAI`, `langchain_core.tools.tool`, DeepSeek API

---

## File Map

| Action | Path | Responsibility |
|--------|------|----------------|
| Create | `skills/speech_writer/__init__.py` | Package marker |
| Create | `skills/speech_writer/skill.py` | All three tools + helpers |
| Create | `tests/test_skills/test_speech_writer.py` | Unit tests (mock LLM) |

---

## Task 1: `outline_speech` tool (TDD)

**Files:**
- Create: `skills/speech_writer/__init__.py`
- Create: `skills/speech_writer/skill.py`
- Create: `tests/test_skills/test_speech_writer.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_skills/test_speech_writer.py`:

```python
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
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/test_skills/test_speech_writer.py -v
```

Expected: `ModuleNotFoundError` — `skills.speech_writer` does not exist yet.

- [ ] **Step 3: Create the package marker**

Create `skills/speech_writer/__init__.py` as an empty file.

- [ ] **Step 4: Implement skills/speech_writer/skill.py (scaffold + outline_speech)**

```python
import re
from pathlib import Path

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="speech_writer",
    description="Generate speech scripts from a topic and reference files. Tools: outline_speech, write_speech, revise_section.",
    version="1.0.0",
)


def _resolve(path: str) -> Path | None:
    workspace = settings.workspace_path.resolve()
    target = (workspace / path).resolve()
    try:
        target.relative_to(workspace)
    except ValueError:
        return None
    return target


def _llm() -> ChatOpenAI:
    return ChatOpenAI(
        model="deepseek-chat",
        api_key=settings.deepseek_api_key,
        base_url="https://api.deepseek.com",
        timeout=120,
        max_retries=2,
    )


def _read_files(paths: list[str]) -> tuple[str, str | None]:
    parts = []
    for p in paths:
        resolved = _resolve(p)
        if resolved is None:
            return "", f"Error: path not allowed: {p}"
        if not resolved.exists():
            return "", f"Error: file not found: {p}"
        parts.append(f"--- {p} ---\n{resolved.read_text(encoding='utf-8')}")
    return "\n\n".join(parts) if parts else "（无）", None


def _slug(text: str) -> str:
    return re.sub(r'[\\/:*?"<>|\s]', "_", text.strip())[:50]


@tool
def outline_speech(
    topic: str,
    style: str = "通用",
    duration_minutes: int = 20,
    output_path: str = "",
    files: list[str] | None = None,
) -> str:
    """Generate a structured speech outline and save it to the workspace.
    topic: speech topic. style: speech style (e.g. 正式演讲, 技术分享, 通用). duration_minutes: target duration in minutes. output_path: workspace-relative save path (default: speeches/<topic>_outline.md). files: optional list of workspace-relative reference file paths."""
    file_contents, err = _read_files(files or [])
    if err:
        return err

    prompt = (
        f"你是一位专业的演讲撰稿人。请根据以下信息生成演讲大纲。\n\n"
        f"主题：{topic}\n风格：{style}\n时长：{duration_minutes} 分钟\n\n"
        f"参考材料：\n{file_contents}\n\n"
        "请用 Markdown 格式输出大纲，包含：\n"
        "- 演讲标题\n- 各章节标题及预计时长\n- 每节的 3-5 个核心要点\n- 章节间过渡提示"
    )
    try:
        content = _llm().invoke(prompt).content
    except Exception as exc:
        return f"Error: LLM call failed: {exc}"

    save_path = output_path or f"speeches/{_slug(topic)}_outline.md"
    out = _resolve(save_path)
    if out is None:
        return "Error: output path not allowed (must be inside workspace)"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return save_path


TOOLS = [outline_speech]
```

- [ ] **Step 5: Run tests to confirm they pass**

```bash
uv run pytest tests/test_skills/test_speech_writer.py -v
```

Expected: all 4 tests PASS.

- [ ] **Step 6: Commit**

```bash
git add skills/speech_writer/ tests/test_skills/test_speech_writer.py
git commit -m "feat: add speech_writer skill with outline_speech tool"
```

---

## Task 2: `write_speech` tool (TDD)

**Files:**
- Modify: `skills/speech_writer/skill.py`
- Modify: `tests/test_skills/test_speech_writer.py`

- [ ] **Step 1: Append failing tests to test file**

Add to the end of `tests/test_skills/test_speech_writer.py`:

```python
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
```

- [ ] **Step 2: Run new tests to confirm they fail**

```bash
uv run pytest tests/test_skills/test_speech_writer.py::test_write_speech_saves_file -v
```

Expected: `AttributeError` — `write_speech` does not exist yet.

- [ ] **Step 3: Add write_speech to skills/speech_writer/skill.py**

Insert after the `outline_speech` function (before `TOOLS = [outline_speech]`), then update `TOOLS`:

```python
@tool
def write_speech(
    outline_path: str,
    output_path: str = "",
    files: list[str] | None = None,
) -> str:
    """Write a full speech from an outline file and save it to the workspace.
    outline_path: workspace-relative path to the outline file. output_path: save path (default: outline_path with _outline.md replaced by .md). files: optional list of workspace-relative reference file paths."""
    p = _resolve(outline_path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    if not p.exists():
        return f"Error: file not found: {outline_path}"

    outline_content = p.read_text(encoding="utf-8")
    file_contents, err = _read_files(files or [])
    if err:
        return err

    prompt = (
        "你是一位专业的演讲撰稿人。请根据大纲和参考材料撰写完整讲稿。\n\n"
        f"大纲：\n{outline_content}\n\n"
        f"参考材料：\n{file_contents}\n\n"
        "要求：\n"
        "- 使用自然的口语化表达\n"
        "- 开场要有吸引力的钩子\n"
        "- 每节之间有流畅的过渡语\n"
        "- 结尾有力，给听众留下深刻印象\n"
        "- 保持与大纲一致的章节结构（使用相同的 Markdown 标题）"
    )
    try:
        content = _llm().invoke(prompt).content
    except Exception as exc:
        return f"Error: LLM call failed: {exc}"

    if not output_path:
        if outline_path.endswith("_outline.md"):
            output_path = outline_path[: -len("_outline.md")] + ".md"
        else:
            base = outline_path[:-3] if outline_path.endswith(".md") else outline_path
            output_path = base + "_speech.md"

    out = _resolve(output_path)
    if out is None:
        return "Error: output path not allowed (must be inside workspace)"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return output_path


TOOLS = [outline_speech, write_speech]
```

- [ ] **Step 4: Run all tests to confirm they pass**

```bash
uv run pytest tests/test_skills/test_speech_writer.py -v
```

Expected: all 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/speech_writer/skill.py tests/test_skills/test_speech_writer.py
git commit -m "feat: add write_speech tool to speech_writer skill"
```

---

## Task 3: `revise_section` tool (TDD)

**Files:**
- Modify: `skills/speech_writer/skill.py`
- Modify: `tests/test_skills/test_speech_writer.py`

- [ ] **Step 1: Append failing tests to test file**

Add to the end of `tests/test_skills/test_speech_writer.py`:

```python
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
```

- [ ] **Step 2: Run new tests to confirm they fail**

```bash
uv run pytest tests/test_skills/test_speech_writer.py::test_revise_section_updates_file -v
```

Expected: `AttributeError` — `revise_section` does not exist yet.

- [ ] **Step 3: Add revise_section to skills/speech_writer/skill.py**

Insert after `write_speech` (before `TOOLS = [outline_speech, write_speech]`), then update `TOOLS`:

```python
@tool
def revise_section(
    speech_path: str,
    section: str,
    instruction: str,
    output_path: str = "",
) -> str:
    """Revise a specific section of a speech file.
    speech_path: workspace-relative path to the speech file. section: Markdown heading name to revise (without # prefix, e.g. '开场'). instruction: revision instruction. output_path: save path (default: overwrites speech_path)."""
    p = _resolve(speech_path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    if not p.exists():
        return f"Error: file not found: {speech_path}"

    speech_content = p.read_text(encoding="utf-8")
    headings = re.findall(r"^#{1,3}\s+(.+)$", speech_content, re.MULTILINE)
    if section not in headings:
        available = ", ".join(f"'{h}'" for h in headings) if headings else "（无标题）"
        return f"Error: section '{section}' not found. Available sections: {available}"

    prompt = (
        "你是一位专业的演讲撰稿人。请按照修改指令修订讲稿中的指定章节，其余章节保持原样不变。\n\n"
        f"完整讲稿：\n{speech_content}\n\n"
        f"需要修改的章节：{section}\n"
        f"修改要求：{instruction}\n\n"
        "请返回修改后的完整讲稿（Markdown 格式）。"
    )
    try:
        content = _llm().invoke(prompt).content
    except Exception as exc:
        return f"Error: LLM call failed: {exc}"

    save_path = output_path or speech_path
    out = _resolve(save_path)
    if out is None:
        return "Error: output path not allowed (must be inside workspace)"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return save_path


TOOLS = [outline_speech, write_speech, revise_section]
```

- [ ] **Step 4: Run all tests to confirm they pass**

```bash
uv run pytest tests/test_skills/test_speech_writer.py -v
```

Expected: all 11 tests PASS.

- [ ] **Step 5: Run full test suite to confirm no regressions**

```bash
uv run pytest tests/ -v
```

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add skills/speech_writer/skill.py tests/test_skills/test_speech_writer.py
git commit -m "feat: add revise_section tool, complete speech_writer skill"
```
