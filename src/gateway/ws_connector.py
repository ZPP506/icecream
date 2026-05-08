import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.config import settings
from src.gateway.connector_router import get_connector_router

router = APIRouter()


@router.websocket("/ws/connector")
async def connector_ws(websocket: WebSocket):
    token = websocket.query_params.get("token", "")
    connector_id = websocket.query_params.get("connector_id", "").strip()
    if token != settings.connector_token or not connector_id:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    connector_router = get_connector_router()
    if connector_router is None:
        await websocket.close(code=1011)
        return
    await connector_router.register(connector_id, websocket)

    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            await connector_router.handle_message(connector_id, payload)
    except WebSocketDisconnect:
        pass
    finally:
        await connector_router.unregister(connector_id)
