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
    p = Path(path).expanduser()
    if p.is_absolute():
        return p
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
        timeout=180,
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
    return "\n\n".join(parts), None


def _slug(text: str) -> str:
    s = re.sub(r'[\\/:*?"<>|\s]', "_", text.strip())
    return re.sub(r"_+", "_", s).strip("_")[:50]


@tool
def outline_speech(
    topic: str,
    style: str = "通用",
    duration_minutes: int = 20,
    output_path: str = "",
    files: list[str] | None = None,
) -> str:
    """Generate a structured speech outline and save it as a Markdown file in the workspace. Returns the saved file path on success, or an error string on failure. topic: speech subject. style: presentation style such as 正式演讲, 技术分享, or 通用 (default). duration_minutes: target length in minutes (default 20). output_path: workspace-relative destination, default speeches/<topic>_outline.md. files: optional workspace-relative reference file paths."""
    file_contents, err = _read_files(files or [])
    if err:
        return err

    prompt = (
        f"你是一位专业的演讲撰稿人。请根据以下信息生成演讲大纲。\n\n"
        f"主题：{topic}\n风格：{style}\n时长：{duration_minutes} 分钟\n\n"
        f"参考材料：\n{file_contents if file_contents else '（无）'}\n\n"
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
    return f"已保存至：{out}\n\n{content}"


@tool
def write_speech(
    outline_path: str,
    files: list[str] | None = None,
    output_path: str = "",
) -> str:
    """Write a full speech from an outline file and save it to the workspace. Returns the saved file path on success, or an error string on failure. outline_path: workspace-relative path to the outline Markdown file. output_path: workspace-relative save path (default: outline_path with _outline.md suffix replaced by .md, or _speech.md appended). files: optional workspace-relative reference file paths."""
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
        f"参考材料：\n{file_contents if file_contents else '（无）'}\n\n"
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
    return f"已保存至：{out}\n\n{content}"


@tool
def revise_section(
    speech_path: str,
    section: str,
    instruction: str,
    output_path: str = "",
) -> str:
    """Revise a specific section of a speech file and save the result. Returns the saved file path on success, or an error string on failure. speech_path: workspace-relative path to the speech Markdown file. section: heading name to revise (without # prefix, e.g. '开场'). instruction: how to revise the section. output_path: workspace-relative save path (default: overwrites speech_path)."""
    p = _resolve(speech_path)
    if p is None:
        return "Error: path not allowed (must be inside workspace)"
    if not p.exists():
        return f"Error: file not found: {speech_path}"

    speech_content = p.read_text(encoding="utf-8")
    headings = [h.rstrip() for h in re.findall(r"^#{1,3}\s+(.+)$", speech_content, re.MULTILINE)]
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
    return f"已保存至：{out}\n\n{content}"


TOOLS = [outline_speech, write_speech, revise_section]
