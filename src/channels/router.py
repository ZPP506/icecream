import asyncio
from src.agent.state import AgentEvent


class ChannelRouter:
    """Routes AgentEvents to SSE queues registered per run_id."""

    def __init__(self) -> None:
        self._sse_queues: dict[str, list[asyncio.Queue]] = {}

    def register_sse(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._sse_queues.setdefault(run_id, []).append(q)
        return q

    def unregister_sse(self, run_id: str, q: asyncio.Queue) -> None:
        queues = self._sse_queues.get(run_id, [])
        if q in queues:
            queues.remove(q)
        if not queues:
            self._sse_queues.pop(run_id, None)

    async def emit(self, run_id: str, event: AgentEvent) -> None:
        for q in list(self._sse_queues.get(run_id, [])):
            await q.put(event)
