# tests/test_gateway/test_connector.py
import pytest
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock

from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.gateway.routes.connector import router as connector_router

pytestmark = pytest.mark.anyio


@pytest.fixture
def app():
    relay = BrowserRelay()
    set_browser_relay(relay)
    a = FastAPI()
    a.include_router(connector_router)
    return a, relay


async def test_status_no_session(app):
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/status")
    assert resp.status_code == 200
    assert resp.json()["connected"] is False


async def test_status_session_not_relayed(app):
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/status", params={"session_id": "sess-1"})
    assert resp.status_code == 200
    assert resp.json()["connected"] is False


async def test_status_session_connected(app):
    a, relay = app
    await relay.register("sess-2", AsyncMock())
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/status", params={"session_id": "sess-2"})
    assert resp.status_code == 200
    assert resp.json()["connected"] is True


async def test_install_info_no_version(app):
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/install-info")
    assert resp.status_code == 200
    data = resp.json()
    assert "install_scripts" in data
    assert data["downloads"] is None


async def test_install_info_with_version(app, monkeypatch):
    from unittest.mock import MagicMock
    import src.gateway.routes.connector as conn_mod
    mock_settings = MagicMock()
    mock_settings.connector_public_base_url = "https://example.com"
    mock_settings.connector_package_version = "1.2.3"
    monkeypatch.setattr(conn_mod, "settings", mock_settings)
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/install-info")
    assert resp.status_code == 200
    data = resp.json()
    assert data["downloads"] is not None
    assert "mac_arm64" in data["downloads"]
    assert "1.2.3" in data["downloads"]["mac_arm64"]


async def test_install_info_pkg_urls(app, monkeypatch):
    from unittest.mock import MagicMock
    import src.gateway.routes.connector as conn_mod
    mock_settings = MagicMock()
    mock_settings.connector_public_base_url = "https://example.com"
    mock_settings.connector_package_version = "1.2.3"
    monkeypatch.setattr(conn_mod, "settings", mock_settings)
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/install-info")
    assert resp.status_code == 200
    data = resp.json()
    downloads = data["downloads"]
    assert downloads is not None
    assert "mac_arm64_pkg" in downloads
    assert "mac_x86_64_pkg" in downloads
    pkg_base = "https://example.com/-/packages/generic/chatbot-connector/1.2.3/"
    assert downloads["mac_arm64_pkg"] == f"{pkg_base}chatbot-connector-mac-arm64.pkg"
    assert downloads["mac_x86_64_pkg"] == f"{pkg_base}chatbot-connector-mac-x86_64.pkg"
