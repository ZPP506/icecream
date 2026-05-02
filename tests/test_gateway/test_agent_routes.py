import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock
from src.gateway.app import create_app


@pytest.fixture
def app():
    store = AsyncMock()
    store.get_run_by_idempotency_key = AsyncMock(return_value=None)
    store.get_session = AsyncMock(return_value={"session_id": "sess-1"})
    store.create_session = AsyncMock(return_value={"session_id": "sess-1"})
    store.create_run = AsyncMock(
        return_value={"run_id": "run-abc", "status": "pending", "created_at": 0}
    )
    store.get_run = AsyncMock(
        return_value={"run_id": "run-abc", "status": "done", "started_at": 1, "ended_at": 2}
    )
    store.get_messages = AsyncMock(return_value=[])

    runner = AsyncMock()
    runner.enqueue = AsyncMock()

    registry = MagicMock()
    registry.list_skills = MagicMock(return_value=[
        {"name": "web_search", "description": "Search", "version": "1.0.0", "enabled": True}
    ])

    channel_router = MagicMock()

    return create_app(
        store=store, runner=runner,
        registry=registry, channel_router=channel_router,
    )


async def test_post_agent_returns_202(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/agent", json={"message": "hello", "session_id": "sess-1"}
        )
    assert resp.status_code == 202
    body = resp.json()
    assert "run_id" in body
    assert body["status"] == "accepted"


async def test_post_agent_idempotency_returns_existing(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        # Lifespan has run; app.state.store is the injected mock — override method now
        app.state.store.get_run_by_idempotency_key = AsyncMock(
            return_value={"run_id": "existing-run", "created_at": 99}
        )
        resp = await client.post(
            "/agent",
            json={"message": "hello", "idempotency_key": "my-key"},
        )
    assert resp.status_code == 202
    assert resp.json()["run_id"] == "existing-run"


async def test_get_run_returns_200(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/runs/run-abc")
    assert resp.status_code == 200
    assert resp.json()["run_id"] == "run-abc"


async def test_get_run_404_for_missing(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        app.state.store.get_run = AsyncMock(return_value=None)
        resp = await client.get("/runs/nonexistent")
    assert resp.status_code == 404


async def test_get_skills_returns_list(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/skills")
    assert resp.status_code == 200
    data = resp.json()
    assert "skills" in data
    assert data["skills"][0]["enabled"] is True


async def test_get_session_history(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/sessions/sess-1/history")
    assert resp.status_code == 200
    assert "messages" in resp.json()
