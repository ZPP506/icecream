import importlib
from io import BytesIO

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def upload_app(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path))
    import src.config as cfg_mod
    importlib.reload(cfg_mod)
    import src.gateway.routes.upload as upload_mod
    importlib.reload(upload_mod)
    app = FastAPI()
    app.include_router(upload_mod.router)
    return app, tmp_path


async def test_upload_valid_txt(upload_app):
    app, tmp_path = upload_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("notes.txt", BytesIO(b"hello world"), "text/plain")},
        )
    assert resp.status_code == 200
    body = resp.json()
    import src.config as cfg_mod
    assert body["path"] == f"{cfg_mod.settings.upload_dir}/notes.txt"
    assert body["size"] == len(b"hello world")
    assert (tmp_path / "uploads" / "notes.txt").read_bytes() == b"hello world"


async def test_upload_disallowed_extension(upload_app):
    app, _ = upload_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("run.exe", BytesIO(b"MZ"), "application/octet-stream")},
        )
    assert resp.status_code == 415


async def test_upload_duplicate_gets_timestamp_suffix(upload_app):
    app, tmp_path = upload_app
    (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)
    (tmp_path / "uploads" / "doc.txt").write_text("existing")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("doc.txt", BytesIO(b"new content"), "text/plain")},
        )
    assert resp.status_code == 200
    assert resp.json()["path"] != "uploads/doc.txt"


async def test_upload_filename_sanitized(upload_app):
    app, tmp_path = upload_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("my report.pdf", BytesIO(b"%PDF"), "application/pdf")},
        )
    assert resp.status_code == 200
    assert " " not in resp.json()["path"]


async def test_upload_file_too_large(upload_app, monkeypatch):
    app, _ = upload_app
    import src.config as cfg_mod
    monkeypatch.setattr(cfg_mod.settings, "upload_max_bytes", 5)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/upload",
            files={"file": ("small.txt", BytesIO(b"x" * 100), "text/plain")},
        )
    assert resp.status_code == 413
