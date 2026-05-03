import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from src.config import settings

router = APIRouter()

_ALLOWED_SUFFIXES = {".pdf", ".docx", ".xlsx", ".pptx", ".csv", ".txt", ".md"}


def _sanitize(name: str) -> str:
    name = Path(name).name
    name = name.replace(" ", "_")
    name = re.sub(r"[^A-Za-z0-9._-]", "", name)
    return name if Path(name).stem.lstrip(".") else "upload"


@router.post("/api/upload")
async def upload_file(request: Request, file: UploadFile) -> JSONResponse:
    cl = request.headers.get("content-length")
    if cl and int(cl) > settings.upload_max_bytes:
        raise HTTPException(status_code=413, detail="File too large")
    raw_suffix = Path(file.filename or "").suffix.lower()
    if raw_suffix not in _ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {raw_suffix}")

    content = await file.read()
    if len(content) > settings.upload_max_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    safe_name = _sanitize(file.filename or "upload")
    suffix = Path(safe_name).suffix
    upload_dir = (settings.workspace_path / settings.upload_dir).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)

    dest = upload_dir / safe_name
    if dest.exists():
        stem = Path(safe_name).stem
        ts = datetime.now().strftime("%Y%m%dT%H%M%S%f")
        safe_name = f"{stem}_{ts}{suffix}"
        dest = upload_dir / safe_name

    dest.write_bytes(content)
    return JSONResponse({"path": f"{settings.upload_dir}/{safe_name}", "size": len(content)})
