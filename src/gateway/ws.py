import asyncio
import json
import uuid
from fastapi import WebSocket, WebSocketDisconnect


async def websocket_handler(websocket: WebSocket, session_id: str) -> None:
    store = websocket.app.state.store
    runner = websocket.app.state.runner
    channel_router = websocket.app.state.channel_router

    await websocket.accept()
    await store.create_session(session_id)

    try:
        while True:
            raw = await websocket.receive_text()
            payload = json.loads(raw)
            message = payload.get("message", "")
            model = payload.get("model", "claude-sonnet-4-6")

            run_id = str(uuid.uuid4())
            await store.create_run(run_id, session_id)
            q = channel_router.register_sse(run_id)
            await runner.enqueue(run_id, session_id, message, model)

            try:
                while True:
                    event = await asyncio.wait_for(q.get(), timeout=600)
                    await websocket.send_text(event.to_sse().strip())
                    if event.type in ("done", "error"):
                        break
            finally:
                channel_router.unregister_sse(run_id, q)

    except WebSocketDisconnect:
        pass
