from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.config import settings

router = APIRouter(prefix="/setup")

ENV_FILE_PATH = Path(".env")


class KeysPayload(BaseModel):
    anthropic_api_key: str = ""
    deepseek_api_key: str = ""
    tavily_api_key: str = ""


def _require_local():
    if settings.backend_mode != "local":
        raise HTTPException(status_code=403, detail="Only available in local mode")


@router.post("/save-keys")
async def save_keys(payload: KeysPayload):
    _require_local()
    if not payload.anthropic_api_key.strip():
        raise HTTPException(status_code=422, detail="anthropic_api_key is required")
    lines = [
        f"ANTHROPIC_API_KEY={payload.anthropic_api_key}",
        f"DEEPSEEK_API_KEY={payload.deepseek_api_key}",
        f"TAVILY_API_KEY={payload.tavily_api_key}",
    ]
    ENV_FILE_PATH.write_text("\n".join(lines) + "\n")
    return {"ok": True}


@router.get("/status")
async def setup_status():
    _require_local()
    if not ENV_FILE_PATH.exists():
        return {"configured": False}
    content = ENV_FILE_PATH.read_text()
    configured = any(
        line.startswith("ANTHROPIC_API_KEY=") and line.split("=", 1)[1].strip()
        for line in content.splitlines()
    )
    return {"configured": configured}
