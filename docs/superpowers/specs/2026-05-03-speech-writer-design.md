# Speech Writer Skill Design

**Date:** 2026-05-03  
**Status:** Approved

## Overview

A `speech_writer` skill that lets the Agent generate professional speech scripts. Users provide a topic, optional reference files from the workspace, a style, and a target duration. The skill exposes three tools covering the full writing lifecycle: outline → full draft → section revision.

Each tool calls DeepSeek internally and saves its output to the workspace. The outer Agent only orchestrates tool selection and order.

---

## Tools

### `outline_speech`

**Signature:**
```python
outline_speech(
    topic: str,
    files: list[str] = [],
    style: str = "通用",
    duration_minutes: int = 20,
    output_path: str = "",
) -> str
```

**Behaviour:**
1. Resolve and read each path in `files` (workspace-relative). Return an error string if any file is missing or outside the sandbox.
2. Build a prompt asking DeepSeek to produce a Markdown outline with: title, per-section time estimates, key points, and suggested transitions.
3. If `output_path` is empty, default to `speeches/<slug>_outline.md` where `<slug>` is `topic` lowercased with spaces replaced by `_`.
4. Create parent directories as needed; save the outline.
5. Return the saved path on success, or an error string on failure.

**Prompt template:**
```
你是一位专业的演讲撰稿人。请根据以下信息生成演讲大纲。

主题：{topic}
风格：{style}
时长：{duration_minutes} 分钟

参考材料：
{file_contents}  # "（无）" if files is empty

请用 Markdown 格式输出大纲，包含：
- 演讲标题
- 各章节标题及预计时长
- 每节的 3-5 个核心要点
- 章节间过渡提示
```

---

### `write_speech`

**Signature:**
```python
write_speech(
    outline_path: str,
    files: list[str] = [],
    output_path: str = "",
) -> str
```

**Behaviour:**
1. Resolve and read `outline_path`. Return an error string if missing or outside sandbox.
2. Resolve and read each path in `files`.
3. Build a prompt asking DeepSeek to expand the outline into a full speech in natural spoken Chinese, including an opening hook, section transitions, and a strong conclusion.
4. If `output_path` is empty, derive it from `outline_path` by replacing the `_outline.md` suffix with `.md`. If `outline_path` does not end in `_outline.md`, append `_speech.md`.
5. Save and return path, or return error string.

**Prompt template:**
```
你是一位专业的演讲撰稿人。请根据大纲和参考材料撰写完整讲稿。

大纲：
{outline_content}

参考材料：
{file_contents}  # "（无）" if files is empty

要求：
- 使用自然的口语化表达
- 开场要有吸引力的钩子
- 每节之间有流畅的过渡语
- 结尾有力，给听众留下深刻印象
- 保持与大纲一致的章节结构（使用相同的 Markdown 标题）
```

---

### `revise_section`

**Signature:**
```python
revise_section(
    speech_path: str,
    section: str,
    instruction: str,
    output_path: str = "",
) -> str
```

**Behaviour:**
1. Resolve and read `speech_path`. Return error if missing or outside sandbox.
2. Locate the section by matching a Markdown heading (`## section` or `# section`). Return an error string if the section is not found — list available headings to help the user.
3. Build a prompt asking DeepSeek to revise only that section according to `instruction`, returning the **complete** updated speech.
4. If `output_path` is empty, overwrite `speech_path`.
5. Save and return path, or return error string.

**Prompt template:**
```
你是一位专业的演讲撰稿人。请按照修改指令修订讲稿中的指定章节，其余章节保持原样不变。

完整讲稿：
{speech_content}

需要修改的章节：{section}
修改要求：{instruction}

请返回修改后的完整讲稿（Markdown 格式）。
```

---

## File Structure

```
skills/speech_writer/
  __init__.py      (empty)
  skill.py
```

`skill.py` exports:
```python
SKILL_META = SkillMeta(
    name="speech_writer",
    description="Generate speech scripts from a topic and reference files. Tools: outline_speech, write_speech, revise_section.",
    version="1.0.0",
)

TOOLS = [outline_speech, write_speech, revise_section]
```

---

## Internal LLM

```python
from langchain_openai import ChatOpenAI
from src.config import settings

def _llm() -> ChatOpenAI:
    return ChatOpenAI(
        model="deepseek-chat",
        api_key=settings.deepseek_api_key,
        base_url="https://api.deepseek.com",
        timeout=120,
        max_retries=2,
    )
```

A new instance is created per tool call. `timeout=120` gives DeepSeek enough time for long-form generation.

---

## Path Safety

Same `_resolve()` as `doc_parser` and `file_ops`:

```python
def _resolve(path: str) -> Path | None:
    workspace = settings.workspace_path.resolve()
    target = (workspace / path).resolve()
    try:
        target.relative_to(workspace)
    except ValueError:
        return None
    return target
```

Applied to every input path. Output paths also go through `_resolve()` before writing.

---

## Error Handling

All tools return plain error strings and never raise. Error cases:
- Path outside sandbox → `"Error: path not allowed (must be inside workspace)"`
- File not found → `"Error: file not found: <path>"`
- Section not found → `"Error: section '<name>' not found. Available sections: <list>"`
- LLM call fails → `"Error: LLM call failed: <reason>"`

---

## Testing

`tests/test_skills/test_speech_writer.py` — mocks `ChatOpenAI` to avoid real API calls.

**Fixture:** `monkeypatch` sets `WORKSPACE_DIR` to `tmp_path`, reloads `src.config` and `skills.speech_writer.skill`.

**Tests:**
- `test_outline_speech_saves_file` — mock LLM returns fake outline; assert file created at default path, return value is path string
- `test_outline_speech_with_files` — write a reference file in tmp workspace; assert tool reads it (mock receives content in prompt)
- `test_outline_speech_path_traversal` — `files=["../../etc/passwd"]` → error string returned
- `test_write_speech_saves_file` — mock outline file exists; mock LLM; assert speech file created
- `test_write_speech_missing_outline` — non-existent outline path → error string
- `test_revise_section_updates_file` — write a speech file with known sections; mock LLM returns revised content; assert file updated
- `test_revise_section_not_found` — request a section that doesn't exist → error string listing available headings
