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


@tool
async def refresh_local_environment() -> str:
    """重新探测用户电脑的本地环境信息并更新缓存。

    当用户刚安装了新工具/App、或怀疑环境信息已过时时调用。
    探测完成后自动更新缓存，后续 check_local_environment 将返回最新结果。
    """
    from src.agent.run_context import get_current_session_id
    from src.gateway.browser_relay import get_browser_relay

    session_id = get_current_session_id()
    relay = get_browser_relay()

    if not relay or not session_id:
        return "本地环境刷新不可用（未连接本地服务）"

    script = (
        "echo '=== system ==='; uname -a; sw_vers 2>/dev/null || cat /etc/os-release 2>/dev/null | head -6; "
        "echo '=== shell ==='; echo \"SHELL=$SHELL  HOME=$HOME  PATH=$PATH\"; "
        "echo '=== cli tools ==='; for t in git python3 python node npm npx yarn brew docker kubectl ffmpeg curl wget jq fzf rg fd tmux vim nvim code; do which \"$t\" 2>/dev/null && echo \"$t OK\"; done; "
        "echo '=== brew formulas ==='; brew list 2>/dev/null | tr '\\n' ' '; echo; "
        "echo '=== brew casks ==='; brew list --cask 2>/dev/null | tr '\\n' ' '; echo; "
        "echo '=== apps /Applications ==='; ls /Applications 2>/dev/null | grep '\\.app$'; "
        "echo '=== apps ~/Applications ==='; ls ~/Applications 2>/dev/null | grep '\\.app$'; "
        "echo '=== node global ==='; npm list -g --depth=0 2>/dev/null | tail -n +2 | head -30; "
        "echo '=== configs ==='; for f in ~/.gitconfig ~/.zshrc ~/.bashrc ~/.ssh/config; do [ -f \"$f\" ] && echo \"$f exists\"; done"
    )

    result = await relay.invoke_tool(session_id, "run_shell", {"command": script, "timeout": 60}, timeout_s=75)
    if result.get("ok"):
        relay.set_env(session_id, {"raw": result.get("output", "")})
        return "本地环境已重新探测并更新缓存。\n\n" + result.get("output", "")
    else:
        error = result.get("error", "未知错误")
        relay.set_env(session_id, {"raw": "", "error": error})
        return f"探测失败：{error}"


TOOLS = [check_local_environment, refresh_local_environment]
