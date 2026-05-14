import asyncio
import json
import uuid

from fastapi import WebSocket


class BrowserRelay:
    def __init__(self) -> None:
        self._sessions: dict[str, WebSocket] = {}
        self._pending: dict[str, asyncio.Future] = {}
        self._env_cache: dict[str, dict] = {}

    async def register(self, session_id: str, ws: WebSocket) -> None:
        self._sessions[session_id] = ws

    async def unregister(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
        self._env_cache.pop(session_id, None)

    def get_env(self, session_id: str) -> dict | None:
        return self._env_cache.get(session_id)

    def set_env(self, session_id: str, env: dict) -> None:
        self._env_cache[session_id] = env

    def handle_tool_result(self, payload: dict) -> None:
        request_id = payload.get("request_id", "")
        fut = self._pending.pop(request_id, None)
        if fut and not fut.done():
            fut.set_result(payload)

    async def invoke_tool(
        self,
        session_id: str,
        tool_name: str,
        arguments: dict,
        timeout_s: float = 120.0,
    ) -> dict:
        ws = self._sessions.get(session_id)
        if ws is None:
            return {
                "ok": False,
                "error": (
                    "Browser relay not connected for this session. "
                    "Keep the web page open to use local tools."
                ),
            }
        request_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()
        self._pending[request_id] = fut
        try:
            await ws.send_text(
                json.dumps(
                    {
                        "type": "tool_invoke",
                        "request_id": request_id,
                        "tool": tool_name,
                        "arguments": arguments,
                    }
                )
            )
        except Exception:
            self._pending.pop(request_id, None)
            return {"ok": False, "error": "WebSocket send failed"}
        try:
            return await asyncio.wait_for(fut, timeout=timeout_s)
        except asyncio.TimeoutError:
            self._pending.pop(request_id, None)
            return {"ok": False, "error": f"Local tool '{tool_name}' timed out"}

    def is_connected(self, session_id: str) -> bool:
        return session_id in self._sessions

    def has_local_connector(self, session_id: str) -> bool:
        """Return True only when the local connector was confirmed reachable for this session."""
        if session_id not in self._sessions:
            return False
        env = self._env_cache.get(session_id)
        if env is None:
            return False
        return bool(env.get("raw")) and "error" not in env


_relay: BrowserRelay | None = None


def set_browser_relay(relay: BrowserRelay | None) -> None:
    global _relay
    _relay = relay


def get_browser_relay() -> BrowserRelay | None:
    return _relay
