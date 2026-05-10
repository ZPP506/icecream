# tests/test_agent/test_local_proxy_skill.py
import pytest
from unittest.mock import AsyncMock
from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.agent.run_context import set_current_session_id, reset_current_session_id

pytestmark = pytest.mark.anyio


async def test_invoke_without_relay_returns_error():
    set_browser_relay(None)
    from skills.local_proxy.skill import _invoke
    result = await _invoke("run_shell", {"command": "ls"})
    assert "not initialized" in result.lower()


async def test_invoke_without_session_returns_error():
    relay = BrowserRelay()
    set_browser_relay(relay)
    # No session set in context — get_current_session_id() returns None
    from skills.local_proxy.skill import _invoke
    result = await _invoke("run_shell", {"command": "ls"})
    assert "session" in result.lower()


async def test_invoke_routes_through_relay():
    relay = BrowserRelay()
    relay.invoke_tool = AsyncMock(return_value={"ok": True, "output": "result-text"})
    set_browser_relay(relay)

    token = set_current_session_id("sess-relay")
    try:
        from skills.local_proxy.skill import _invoke
        result = await _invoke("run_shell", {"command": "ls"})
    finally:
        reset_current_session_id(token)

    assert result == "result-text"
    relay.invoke_tool.assert_called_once_with("sess-relay", "run_shell", {"command": "ls"})


async def test_invoke_relay_error_propagates():
    relay = BrowserRelay()
    relay.invoke_tool = AsyncMock(return_value={"ok": False, "error": "timed out"})
    set_browser_relay(relay)

    token = set_current_session_id("sess-err")
    try:
        from skills.local_proxy.skill import _invoke
        result = await _invoke("run_shell", {"command": "ls"})
    finally:
        reset_current_session_id(token)

    assert "timed out" in result
