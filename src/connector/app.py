# src/connector/app.py
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

from src.connector.executor import ConnectorExecutor


class _PrivateNetworkMiddleware(BaseHTTPMiddleware):
    """Allow Chrome Private Network Access requests (public page → 127.0.0.1)."""

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            headers = {
                "Access-Control-Allow-Origin": request.headers.get("Origin", "*"),
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Private-Network": "true",
            }
            return Response(status_code=204, headers=headers)
        response = await call_next(request)
        response.headers["Access-Control-Allow-Private-Network"] = "true"
        return response


def create_connector_app() -> FastAPI:
    executor = ConnectorExecutor()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(title="ChatBot-Agent Connector", lifespan=lifespan)
    app.add_middleware(_PrivateNetworkMiddleware)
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
