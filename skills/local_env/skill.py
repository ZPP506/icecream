from langchain_core.tools import tool

from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="local_env",
    description="查看用户电脑的本地环境信息（工具、App、配置文件等）",
    version="1.0.0",
)


@tool
def check_local_environment() -> str:
    """查看当前用户电脑的本地环境信息，包括已安装的 CLI 工具、/Applications 里的 App、
    常用配置文件（.gitconfig/.zshrc 等）以及 OS 版本。

    在执行需要本地工具或文件操作的任务之前调用，了解用户电脑上已有哪些资源，
    然后优先利用现有工具和 App 制定执行方案，而不是假设工具存在或要求用户安装。
    结果来自连接建立时的一次性探测缓存，不会重新扫描。
    """
    from src.agent.run_context import get_current_session_id
    from src.gateway.browser_relay import get_browser_relay

    session_id = get_current_session_id()
    relay = get_browser_relay()

    if not relay or not session_id:
        return "本地环境信息暂不可用（当前为本地模式或未连接本地服务）"

    env_data = relay.get_env(session_id)
    if env_data is None:
        return "本地环境尚未探测完成，请稍后重试（通常在网页连接后约 1 秒内就绪）"

    raw = env_data.get("raw", "").strip()
    if not raw:
        error = env_data.get("error", "未知错误")
        return f"本地环境探测失败：{error}"

    return raw


TOOLS = [check_local_environment]
