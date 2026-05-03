import re
from pathlib import Path

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from src.agent.skill_registry import SkillMeta
from src.config import settings

SKILL_META = SkillMeta(
    name="speech_writer",
    description="Generate speech scripts from a topic and reference files. Currently provides outline_speech.",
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
    return save_path


TOOLS = [outline_speech]
