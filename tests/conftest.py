import pytest
from src.store.session_store import SessionStore


@pytest.fixture
async def store(tmp_path):
    db_path = str(tmp_path / "test.db")
    s = SessionStore(db_path)
    await s.init()
    yield s
    await s.close()
