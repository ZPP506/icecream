from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/sessions/{session_id}/history")
async def get_history(session_id: str, request: Request):
    messages = await request.app.state.store.get_messages(session_id)
    return {"messages": messages}
