# src/connector/app.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.connector.executor import ConnectorExecutor


def create_connector_app() -> FastAPI:
    executor = ConnectorExecutor()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(title="ChatBot-Agent Connector", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    class InvokeReq(BaseModel):
        tool: str
        arguments: dict = {}

    @app.post("/invoke")
    async def invoke(req: InvokeReq):
        return executor.execute(req.tool, req.arguments)

    return app
