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
    resp = await relay.invoke_tool(session_id, tool_name, arguments)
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
async def run_shell(command: str, timeout: int = 30) -> str:
    """在用户本机执行任意 shell 命令，返回输出结果。

    这是完成一切本地任务的通用执行器——只要能在终端里做到的，都能通过这个工具完成。
    如果完成任务需要某个工具但用户尚未安装，可以先用此工具安装它（如 brew install ...）。
    timeout 默认 30 秒，最长 120 秒。"""
    return await _invoke("run_shell", {"command": command, "timeout": timeout})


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


TOOLS = [
    read_file,
    write_file,
    list_dir,
    run_shell,
    create_reminder,
    list_reminders,
    delete_reminder,
]
