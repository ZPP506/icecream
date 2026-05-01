import uuid
import asyncio
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

router = APIRouter()


class AgentRequest(BaseModel):
    message: str
    session_id: str | None = None
    idempotency_key: str | None = None
    model: str = "claude-sonnet-4-6"


@router.post("/agent", status_code=202)
async def post_agent(req: AgentRequest, request: Request):
    store = request.app.state.store
    runner = request.app.state.runner

    if req.idempotency_key:
        existing = await store.get_run_by_idempotency_key(req.idempotency_key)
        if existing:
            return {
                "run_id": existing["run_id"],
                "status": "accepted",
                "accepted_at": existing["created_at"],
            }

    session_id = req.session_id or str(uuid.uuid4())
    await store.create_session(session_id)
    run_id = str(uuid.uuid4())
    run = await store.create_run(run_id, session_id, idempotency_key=req.idempotency_key)
    await runner.enqueue(run_id, session_id, req.message, req.model)

    return {"run_id": run_id, "status": "accepted", "accepted_at": run["created_at"]}


@router.get("/runs/{run_id}")
async def get_run(run_id: str, request: Request):
    run = await request.app.state.store.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/stream/{run_id}")
async def stream_run(run_id: str, request: Request):
    channel_router = request.app.state.channel_router
    q = channel_router.register_sse(run_id)

    async def generate():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield event.to_sse()
                    if event.type in ("done", "error"):
                        break
                except asyncio.TimeoutError:
                    yield 'data: {"type":"ping"}\n\n'
        finally:
            channel_router.unregister_sse(run_id, q)

    return StreamingResponse(generate(), media_type="text/event-stream")
