import pytest
from src.store.session_store import SessionStore

pytestmark = pytest.mark.anyio


async def test_create_and_get_session(store: SessionStore):
    session = await store.create_session("sess-1")
    assert session["session_id"] == "sess-1"
    fetched = await store.get_session("sess-1")
    assert fetched["session_id"] == "sess-1"


async def test_create_session_is_idempotent(store: SessionStore):
    first = await store.create_session("sess-1")
    second = await store.create_session("sess-1")  # must not raise or create duplicate
    assert second is not None
    assert second["created_at"] == first["created_at"]


async def test_create_and_get_run(store: SessionStore):
    await store.create_session("sess-1")
    run = await store.create_run("run-1", "sess-1")
    assert run["run_id"] == "run-1"
    assert run["status"] == "pending"


async def test_update_run_status_to_running(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1")
    await store.update_run("run-1", status="running")
    run = await store.get_run("run-1")
    assert run["status"] == "running"
    assert run["started_at"] is not None


async def test_update_run_status_to_done(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1")
    await store.update_run("run-1", status="done")
    run = await store.get_run("run-1")
    assert run["status"] == "done"
    assert run["ended_at"] is not None


async def test_idempotency_key_lookup(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1", idempotency_key="idem-1")
    found = await store.get_run_by_idempotency_key("idem-1")
    assert found["run_id"] == "run-1"


async def test_idempotency_key_missing_returns_none(store: SessionStore):
    result = await store.get_run_by_idempotency_key("nonexistent")
    assert result is None


async def test_save_and_get_messages(store: SessionStore):
    await store.create_session("sess-1")
    await store.create_run("run-1", "sess-1")
    await store.save_message("sess-1", "run-1", role="user", content="hello")
    await store.save_message("sess-1", "run-1", role="assistant", content="hi")
    messages = await store.get_messages("sess-1")
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"
