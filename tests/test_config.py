import os
import pytest
from src.config import Settings


def test_default_backend_mode_is_local():
    s = Settings()
    assert s.backend_mode == "local"


def test_backend_mode_from_env():
    os.environ["BACKEND_MODE"] = "cloud"
    s = Settings()
    assert s.backend_mode == "cloud"
    del os.environ["BACKEND_MODE"]


def test_invalid_backend_mode_raises():
    os.environ["BACKEND_MODE"] = "invalid"
    with pytest.raises(Exception):
        Settings()
    del os.environ["BACKEND_MODE"]
