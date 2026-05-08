import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.agent.runner import AgentRunner
from src.agent.skill_registry import SkillRegistry
from src.channels.router import ChannelRouter
from src.config import settings
from src.gateway.connector_router import ConnectorRouter, set_connector_router
from src.gateway.routes.agent import router as agent_router
from src.gateway.routes.connector import router as connector_status_router
from src.gateway.routes.health import router as health_router
from src.gateway.routes.sessions import router as sessions_router
from src.gateway.routes.setup import router as setup_router
from src.gateway.routes.skills import router as skills_router
from src.gateway.ws_connector import router as connector_ws_router
from src.gateway.ws import websocket_handler
from src.store.session_store import SessionStore


def create_app(
    store: SessionStore | None = None,
    runner: AgentRunner | None = None,
    registry: SkillRegistry | None = None,
    channel_router: ChannelRouter | None = None,
) -> FastAPI:
    _injected = {
        "store": store,
        "runner": runner,
        "registry": registry,
        "channel_router": channel_router,
    }

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        s = _injected["store"] or SessionStore(str(settings.db_path))
        if _injected["store"] is None:
            await s.init()

        reg = _injected["registry"] or SkillRegistry(settings.skills_path)
        if _injected["registry"] is None:
            reg.load_all()

        cr = _injected["channel_router"] or ChannelRouter()

        run = _injected["runner"] or AgentRunner(s, reg, cr)
        if _injected["runner"] is None:
            await run.start()
        connector_router = ConnectorRouter()
        set_connector_router(connector_router)

        app.state.store = s
        app.state.runner = run
        app.state.registry = reg
        app.state.channel_router = cr
        app.state.connector_router = connector_router

        yield

        if _injected["runner"] is None:
            await run.stop()
        if _injected["store"] is None:
            await s.close()

    app = FastAPI(title="ChatBot-Agent", lifespan=lifespan)

    # Pre-populate app.state with injected dependencies so tests using
    # ASGITransport (which does not trigger lifespan) work correctly.
    if store is not None:
        app.state.store = store
    if runner is not None:
        app.state.runner = runner
    if registry is not None:
        app.state.registry = registry
    if channel_router is not None:
        app.state.channel_router = channel_router

    app.include_router(health_router)
    app.include_router(agent_router)
    app.include_router(sessions_router)
    app.include_router(setup_router)
    app.include_router(skills_router)
    app.include_router(connector_status_router)
    app.include_router(connector_ws_router)

    @app.websocket("/ws/{session_id}")
    async def ws_endpoint(websocket: WebSocket, session_id: str):
        await websocket_handler(websocket, session_id)

    _bundle = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(".")
    frontend = _bundle / "frontend/dist"
    if frontend.exists():
        app.mount("/ui/assets", StaticFiles(directory=str(frontend / "assets")), name="frontend-assets")

        @app.get("/ui")
        @app.get("/ui/{path:path}")
        async def serve_spa(path: str = "") -> FileResponse:
            return FileResponse(str(frontend / "index.html"))

    return app
