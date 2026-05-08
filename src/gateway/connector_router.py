import asyncio
import json
import uuid
from dataclasses import dataclass

from fastapi import WebSocket


@dataclass
class _ConnectorSession:
    connector_id: str
    websocket: WebSocket


class ConnectorRouter:
    def __init__(self) -> None:
        self._sessions: dict[str, _ConnectorSession] = {}
        self._pending: dict[str, asyncio.Future] = {}
        self._lock = asyncio.Lock()

    async def register(self, connector_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            self._sessions[connector_id] = _ConnectorSession(
                connector_id=connector_id, websocket=websocket
            )

    async def unregister(self, connector_id: str) -> None:
        async with self._lock:
            self._sessions.pop(connector_id, None)

    async def handle_message(self, connector_id: str, payload: dict) -> None:
        request_id = payload.get("request_id")
        if not request_id:
            return
        fut = self._pending.pop(request_id, None)
        if fut and not fut.done():
            fut.set_result(payload)

    async def invoke_tool(
        self,
        connector_id: str,
        tool_name: str,
        arguments: dict,
        timeout_s: int = 35,
    ) -> dict:
        session = self._sessions.get(connector_id)
        if session is None:
            return {
                "ok": False,
                "error": (
                    f"Local Connector '{connector_id}' is offline. "
                    "Please install and start the local connector."
                ),
            }

        request_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        self._pending[request_id] = fut
        await session.websocket.send_text(
            json.dumps(
                {
                    "type": "invoke",
                    "request_id": request_id,
                    "tool": tool_name,
                    "arguments": arguments,
                }
            )
        )
        try:
            return await asyncio.wait_for(fut, timeout=timeout_s)
        except asyncio.TimeoutError:
            self._pending.pop(request_id, None)
            return {"ok": False, "error": f"Local tool '{tool_name}' timed out"}

    def status(self, connector_id: str) -> dict:
        return {
            "connector_id": connector_id,
            "connected": connector_id in self._sessions,
        }


_router: ConnectorRouter | None = None


def set_connector_router(router: ConnectorRouter) -> None:
    global _router
    _router = router


def get_connector_router() -> ConnectorRouter | None:
    return _router
