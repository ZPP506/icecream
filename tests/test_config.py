import pytest
from pydantic import ValidationError
from src.config import Settings


def test_default_backend_mode_is_local():
    s = Settings()
    assert s.backend_mode == "local"


def test_backend_mode_from_env(monkeypatch):
    monkeypatch.setenv("BACKEND_MODE", "cloud")
    s = Settings()
    assert s.backend_mode == "cloud"


def test_invalid_backend_mode_raises(monkeypatch):
    monkeypatch.setenv("BACKEND_MODE", "invalid")
    with pytest.raises(ValidationError):
        Settings()
