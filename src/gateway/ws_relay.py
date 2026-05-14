import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.gateway.browser_relay import get_browser_relay

router = APIRouter()


async def _collect_env(relay, session_id: str) -> None:
    """Run once on connection to collect local machine environment info."""
    logger = logging.getLogger(__name__)
    try:
        await asyncio.sleep(0.8)  # let browser finish setting up connector forwarding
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
        result = await relay.invoke_tool(
            session_id, "run_shell", {"command": script, "timeout": 40}
        )
        if result.get("ok"):
            relay.set_env(session_id, {"raw": result.get("output", "")})
            logger.info("env collected for session %s", session_id)
        else:
            relay.set_env(session_id, {"raw": "", "error": result.get("error", "")})
            logger.warning("env collection failed for session %s: %s", session_id, result.get("error"))
    except Exception:
        logger.warning("env collection exception for session %s", session_id, exc_info=True)


@router.websocket("/ws/relay/{session_id}")
async def relay_ws(websocket: WebSocket, session_id: str) -> None:
    relay = get_browser_relay()
    if relay is None:
        await websocket.close(code=1011)
        return

    await websocket.accept()
    await relay.register(session_id, websocket)
    asyncio.create_task(_collect_env(relay, session_id))

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                payload = json.loads(raw)
            except (json.JSONDecodeError, AttributeError):
                continue
            if payload.get("type") == "tool_result":
                relay.handle_tool_result(payload)
    except WebSocketDisconnect:
        pass
    finally:
        await relay.unregister(session_id)
