import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from src.config import settings

router = APIRouter()

_ALLOWED_SUFFIXES = {".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt", ".md"}


def _sanitize(name: str) -> str:
    name = Path(name).name
    name = name.replace(" ", "_")
    name = re.sub(r"[^A-Za-z0-9._-]", "", name)
    return name or "upload"


@router.post("/api/upload")
async def upload_file(file: UploadFile) -> JSONResponse:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in _ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {suffix}")

    content = await file.read()
    if len(content) > settings.upload_max_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    safe_name = _sanitize(file.filename or "upload")
    upload_dir = (settings.workspace_path / settings.upload_dir).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)

    dest = upload_dir / safe_name
    if dest.exists():
        stem = Path(safe_name).stem
        ts = datetime.now().strftime("%Y%m%dT%H%M%S")
        safe_name = f"{stem}_{ts}{suffix}"
        dest = upload_dir / safe_name

    dest.write_bytes(content)
    return JSONResponse({"path": f"{settings.upload_dir}/{safe_name}", "size": len(content)})
