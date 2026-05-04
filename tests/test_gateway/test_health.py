import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock
from src.gateway.app import create_app


@pytest.fixture
def app():
    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


async def test_health_returns_ok(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mode"] in ("local", "cloud")


async def test_health_cors_header(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.options(
            "/health",
            headers={"Origin": "https://example.com", "Access-Control-Request-Method": "GET"},
        )
    assert resp.headers.get("access-control-allow-origin") == "*"


async def test_health_get_cors_header(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get(
            "/health",
            headers={"Origin": "https://example.com"},
        )
    assert resp.headers.get("access-control-allow-origin") == "*"
