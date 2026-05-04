from fastapi import APIRouter
from fastapi.responses import JSONResponse
from src.config import settings

router = APIRouter()


@router.get("/health")
async def health() -> JSONResponse:
    return JSONResponse(
        content={"status": "ok", "mode": settings.backend_mode},
        headers={"Access-Control-Allow-Origin": "*"},
    )


@router.options("/health")
async def health_preflight() -> JSONResponse:
    return JSONResponse(
        content={},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        },
    )
