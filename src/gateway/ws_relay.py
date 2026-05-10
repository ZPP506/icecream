import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.gateway.browser_relay import get_browser_relay

router = APIRouter()


@router.websocket("/ws/relay/{session_id}")
async def relay_ws(websocket: WebSocket, session_id: str) -> None:
    relay = get_browser_relay()
    if relay is None:
        await websocket.close(code=1011)
        return

    await websocket.accept()
    await relay.register(session_id, websocket)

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
