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
    """在用户本机执行 shell 命令，返回输出。这是操控本机最强大的工具，覆盖绝大多数本地任务：

    - 发邮件：用 osascript 驱动 Microsoft Outlook 或 Mail.app 发送邮件
      示例：osascript -e 'tell application "Microsoft Outlook" to ...'
    - 发微信/飞书消息：用 osascript 或 open URL scheme 触发应用
    - 打开/控制 App：open -a "AppName" 或 osascript tell application
    - 文件操作：cp / mv / mkdir / find 等标准命令
    - 运行脚本：python3 / node / bash 等
    - 系统信息：date / whoami / sw_vers 等

    遇到任何"在用户电脑上做某件事"的需求，优先考虑此工具。
    timeout 最长 120 秒。"""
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
