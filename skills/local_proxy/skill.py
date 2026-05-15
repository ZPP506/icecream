# skills/local_proxy/skill.py
from langchain_core.tools import tool

from src.agent.run_context import get_current_session_id
from src.agent.skill_registry import SkillMeta
from src.gateway.browser_relay import get_browser_relay

SKILL_META = SkillMeta(
    name="local_proxy",
    description="Proxy local-only tools to Local Connector via browser relay",
    version="2.0.0",
)


async def _invoke(tool_name: str, arguments: dict) -> str:
    relay = get_browser_relay()
    if relay is None:
        return "Error: browser relay not initialized"
    session_id = get_current_session_id()
    if not session_id:
        return "Error: missing session context for local relay"
    # Give relay slightly more time than the subprocess timeout so it doesn't
    # race; fall back to 120 s if no timeout specified in arguments.
    relay_timeout = float(arguments.get("timeout", 120)) + 10
    resp = await relay.invoke_tool(session_id, tool_name, arguments, timeout_s=relay_timeout)
    if resp.get("ok"):
        return str(resp.get("output", ""))
    return f"Error: {resp.get('error', 'local tool failed')}"


@tool
async def read_file(path: str) -> str:
    """Read a local file through Local Connector."""
    return await _invoke("read_file", {"path": path})


@tool
async def write_file(path: str, content: str) -> str:
    """Write a local file through Local Connector."""
    return await _invoke("write_file", {"path": path, "content": content})


@tool
async def list_dir(path: str = ".") -> str:
    """List a local directory through Local Connector."""
    return await _invoke("list_dir", {"path": path})


@tool
async def run_shell(command: str, timeout: int = 60, cwd: str = "") -> str:
    """在用户本机执行任意 shell 命令，返回输出结果。

    这是完成一切本地任务的通用执行器——只要能在终端里做到的，都能通过这个工具完成。
    如果完成任务需要某个工具但用户尚未安装，可以先用此工具安装它（如 brew install ...）。

    注意：每次调用是独立的 shell 进程，不保留上次的 cd / 环境变量。
    需要在特定目录执行时，用 cwd 参数指定工作目录，或在命令里用 cd xxx && ...。
    安装软件等耗时操作请把 timeout 设置得大一些（如 300）。"""
    args: dict = {"command": command, "timeout": timeout}
    if cwd:
        args["cwd"] = cwd
    return await _invoke("run_shell", args)


@tool
async def list_secrets() -> str:
    """列出用户在本机配置的所有密钥/账号名称和描述（不含实际值），返回 JSON 数组。
    执行任何需要第三方服务凭据的任务前先调用，了解用户配置了哪些可用密钥。"""
    return await _invoke("list_secrets", {})


@tool
async def get_secret(name: str) -> str:
    """获取指定名称的密钥值（API Key、Token、密码等）。
    仅在确定需要使用该凭据执行任务时调用。"""
    return await _invoke("get_secret", {"name": name})


@tool
async def create_reminder(message: str, when_iso: str) -> str:
    """Create a local reminder through Local Connector."""
    return await _invoke("create_reminder", {"message": message, "when_iso": when_iso})


@tool
async def list_reminders() -> str:
    """List local reminders through Local Connector."""
    return await _invoke("list_reminders", {})


@tool
async def delete_reminder(reminder_id: str) -> str:
    """Delete a local reminder through Local Connector."""
    return await _invoke("delete_reminder", {"reminder_id": reminder_id})


@tool
async def outline_speech(
    topic: str,
    style: str = "通用",
    duration_minutes: int = 20,
    output_path: str = "",
    files: list[str] | None = None,
) -> str:
    """Generate a structured speech outline and save it to the user's local workspace. Returns the saved file path. topic: speech subject. style: e.g. 正式演讲, 技术分享, 通用. duration_minutes: target length in minutes. output_path: workspace-relative path (default speeches/<topic>_outline.md). files: optional reference file paths."""
    args: dict = {"topic": topic, "style": style, "duration_minutes": duration_minutes, "output_path": output_path}
    if files:
        args["files"] = files
    return await _invoke("outline_speech", args)


@tool
async def write_speech(
    outline_path: str,
    files: list[str] | None = None,
    output_path: str = "",
) -> str:
    """Write a full speech from a local outline file and save it to the user's local workspace. Returns the saved file path. outline_path: workspace-relative path to the outline Markdown file. output_path: workspace-relative save path."""
    args: dict = {"outline_path": outline_path, "output_path": output_path}
    if files:
        args["files"] = files
    return await _invoke("write_speech", args)


@tool
async def revise_section(
    speech_path: str,
    section: str,
    instruction: str,
    output_path: str = "",
) -> str:
    """Revise a specific section of a local speech file. Returns the saved file path. speech_path: workspace-relative path to the speech file. section: heading name to revise (without # prefix). instruction: how to revise."""
    return await _invoke("revise_section", {
        "speech_path": speech_path,
        "section": section,
        "instruction": instruction,
        "output_path": output_path,
    })


TOOLS = [
    read_file,
    write_file,
    list_dir,
    run_shell,
    create_reminder,
    list_reminders,
    delete_reminder,
    list_secrets,
    get_secret,
    outline_speech,
    write_speech,
    revise_section,
]
