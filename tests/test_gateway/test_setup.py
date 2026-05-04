import os
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock, patch
from src.gateway.app import create_app


@pytest.fixture
def local_app(monkeypatch):
    monkeypatch.setenv("BACKEND_MODE", "local")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    import src.gateway.routes.setup as setup_mod
    reload(setup_mod)

    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


@pytest.fixture
def cloud_app(monkeypatch):
    monkeypatch.setenv("BACKEND_MODE", "cloud")
    from importlib import reload
    import src.config as cfg_mod
    reload(cfg_mod)
    import src.gateway.routes.setup as setup_mod
    reload(setup_mod)

    store = AsyncMock()
    runner = AsyncMock()
    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[])
    channel_router = MagicMock()
    return create_app(store=store, runner=runner, registry=registry, channel_router=channel_router)


async def test_save_keys_writes_env_file(local_app, tmp_path):
    env_path = tmp_path / ".env"
    payload = {"anthropic_api_key": "sk-ant-test", "deepseek_api_key": "", "tavily_api_key": "tv-test"}
    with patch("src.gateway.routes.setup.ENV_FILE_PATH", env_path):
        async with AsyncClient(transport=ASGITransport(app=local_app), base_url="http://test") as client:
            resp = await client.post("/setup/save-keys", json=payload)
    assert resp.status_code == 200
    content = env_path.read_text()
    assert "ANTHROPIC_API_KEY=sk-ant-test" in content
    assert "TAVILY_API_KEY=tv-test" in content


async def test_save_keys_returns_403_in_cloud_mode(cloud_app):
    async with AsyncClient(transport=ASGITransport(app=cloud_app), base_url="http://test") as client:
        resp = await client.post(
            "/setup/save-keys",
            json={"anthropic_api_key": "x", "deepseek_api_key": "", "tavily_api_key": ""},
        )
    assert resp.status_code == 403


async def test_get_setup_status_missing_keys(local_app, tmp_path):
    with patch("src.gateway.routes.setup.ENV_FILE_PATH", tmp_path / ".env"):
        async with AsyncClient(transport=ASGITransport(app=local_app), base_url="http://test") as client:
            resp = await client.get("/setup/status")
    assert resp.status_code == 200
    assert resp.json()["configured"] is False


async def test_save_keys_rejects_empty_anthropic_key(local_app, tmp_path):
    with patch("src.gateway.routes.setup.ENV_FILE_PATH", tmp_path / ".env"):
        async with AsyncClient(transport=ASGITransport(app=local_app), base_url="http://test") as client:
            resp = await client.post("/setup/save-keys", json={"anthropic_api_key": "", "deepseek_api_key": "", "tavily_api_key": ""})
    assert resp.status_code == 422


async def test_get_setup_status_returns_403_in_cloud_mode(cloud_app):
    async with AsyncClient(transport=ASGITransport(app=cloud_app), base_url="http://test") as client:
        resp = await client.get("/setup/status")
    assert resp.status_code == 403
