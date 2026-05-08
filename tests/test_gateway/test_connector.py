import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock

from src.gateway.app import create_app
from src.gateway.connector_router import ConnectorRouter, set_connector_router


@pytest.fixture
def app():
    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    set_connector_router(ConnectorRouter())
    return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


async def test_connector_status_default_disconnected(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/connector/status")
    assert resp.status_code == 200
    assert resp.json()["connected"] is False


async def test_connector_install_info(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/connector/install-info")
    assert resp.status_code == 200
    data = resp.json()
    assert "connector_ws_url" in data
    assert data["connector_ws_url"].endswith("/ws/connector")
    assert "install_scripts" in data
    assert "curl_install" in data
