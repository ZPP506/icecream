import asyncio
import logging
import time
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage

from src.agent.graph import build_graph
from src.agent.run_context import reset_current_session_id, set_current_session_id
from src.agent.skill_registry import SkillRegistry
from src.agent.state import AgentEvent
from src.channels.router import ChannelRouter
from src.config import settings
from src.gateway.browser_relay import get_browser_relay
from src.store.session_store import SessionStore

logger = logging.getLogger(__name__)


class AgentRunner:
    def __init__(
        self,
        session_store: SessionStore,
        skill_registry: SkillRegistry,
        channel_router: ChannelRouter,
    ) -> None:
        self._store = session_store
        self._registry = skill_registry
        self._router = channel_router
        self._queue: asyncio.Queue = asyncio.Queue()
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        self._task = asyncio.create_task(self._consume_loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def enqueue(
        self,
        run_id: str,
        session_id: str,
        message: str,
        model: str = "deepseek-v4-flash",
    ) -> None:
        await self._queue.put((run_id, session_id, message, model))

    async def _consume_loop(self) -> None:
        while True:
            run_id, session_id, message, model = await self._queue.get()
            try:
                await asyncio.wait_for(
                    self._execute_run(run_id, session_id, message, model),
                    timeout=settings.agent_timeout_seconds,
                )
            except asyncio.TimeoutError:
                await self._store.update_run(run_id, status="error", error="timeout")
                await self._router.emit(
                    run_id, AgentEvent(type="error", run_id=run_id, message="timeout")
                )
            except Exception as exc:
                logger.exception("Run %s failed", run_id)
                await self._store.update_run(run_id, status="error", error=str(exc))
                await self._router.emit(
                    run_id, AgentEvent(type="error", run_id=run_id, message=str(exc))
                )
            finally:
                self._queue.task_done()

    async def _execute_run(
        self, run_id: str, session_id: str, message: str, model: str
    ) -> None:
        start_ms = int(time.time() * 1000)
        await self._store.update_run(run_id, status="running")

        history = await self._store.get_messages(session_id)
        prior = [
            HumanMessage(content=m["content"]) if m["role"] == "user"
            else AIMessage(content=m["content"])
            for m in history
        ]
        await self._store.save_message(session_id, run_id, role="user", content=message)

        llm = ChatOpenAI(
            model=model,
            api_key=settings.deepseek_api_key,
            base_url="https://api.deepseek.com",
            timeout=60,
            max_retries=2,
        )
        include_proxy = True
        if settings.backend_mode == "cloud":
            relay = get_browser_relay()
            include_proxy = relay is not None and relay.has_local_connector(session_id)
        tools = self._registry.get_tools(include_proxy=include_proxy)
        graph = build_graph(llm=llm, tools=tools)

        state = {
            "run_id": run_id,
            "session_id": session_id,
            "messages": prior + [HumanMessage(content=message)],
            "status": "running",
            "error": None,
        }

        ctx_token = set_current_session_id(session_id)
        try:
            async for chunk in graph.astream(state, stream_mode="updates"):
                for node, node_state in chunk.items():
                    if node == "call_model":
                        for msg in node_state.get("messages", []):
                            if getattr(msg, "tool_calls", None):
                                for tc in msg.tool_calls:
                                    await self._router.emit(
                                        run_id,
                                        AgentEvent(
                                            type="tool_call",
                                            run_id=run_id,
                                            name=tc["name"],
                                            input=tc["args"],
                                        ),
                                    )
                            elif getattr(msg, "content", None):
                                await self._router.emit(
                                    run_id,
                                    AgentEvent(
                                        type="assistant_delta",
                                        run_id=run_id,
                                        content=msg.content,
                                    ),
                                )
                                await self._store.save_message(
                                    session_id, run_id,
                                    role="assistant", content=msg.content,
                                )
                    elif node == "execute_tools":
                        for msg in node_state.get("messages", []):
                            await self._router.emit(
                                run_id,
                                AgentEvent(
                                    type="tool_result",
                                    run_id=run_id,
                                    name=getattr(msg, "name", None),
                                    output=str(msg.content),
                                ),
                            )
        finally:
            reset_current_session_id(ctx_token)

        duration_ms = int(time.time() * 1000) - start_ms
        await self._store.update_run(run_id, status="done")
        await self._router.emit(
            run_id,
            AgentEvent(type="done", run_id=run_id, duration_ms=duration_ms),
        )
