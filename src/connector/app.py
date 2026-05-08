import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.config import settings
from src.connector.executor import ConnectorExecutor
from src.connector.tunnel_client import TunnelClient


def create_connector_app() -> FastAPI:
    executor = ConnectorExecutor()
    client = TunnelClient(executor)
    task: asyncio.Task | None = None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal task
        task = asyncio.create_task(client.run_forever())
        app.state.tunnel_task = task
        yield
        await client.stop()
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    app = FastAPI(title="ChatBot-Agent Connector", lifespan=lifespan)

    @app.get("/health")
    async def health():
        return {
            "status": "ok",
            "connector_id": settings.connector_id,
            "ws_url": settings.connector_ws_url,
        }

    return app
