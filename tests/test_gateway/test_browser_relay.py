import asyncio
import json
import pytest
from unittest.mock import AsyncMock
from src.gateway.browser_relay import BrowserRelay

pytestmark = pytest.mark.anyio


async def test_invoke_tool_no_browser():
    relay = BrowserRelay()
    result = await relay.invoke_tool("sess-1", "run_shell", {"command": "ls"})
    assert result["ok"] is False
    assert "not connected" in result["error"].lower()


async def test_invoke_tool_sends_and_receives():
    relay = BrowserRelay()
    ws = AsyncMock()

    await relay.register("sess-1", ws)

    async def fake_result():
        await asyncio.sleep(0)
        call_args = ws.send_text.call_args[0][0]
        payload = json.loads(call_args)
        relay.handle_tool_result({
            "type": "tool_result",
            "request_id": payload["request_id"],
            "ok": True,
            "output": "file contents",
        })

    asyncio.create_task(fake_result())
    result = await relay.invoke_tool("sess-1", "read_file", {"path": "test.txt"})
    assert result["ok"] is True
    assert result["output"] == "file contents"


async def test_invoke_tool_timeout():
    relay = BrowserRelay()
    ws = AsyncMock()
    await relay.register("sess-1", ws)
    result = await relay.invoke_tool("sess-1", "run_shell", {"command": "sleep 99"}, timeout_s=0.05)
    assert result["ok"] is False
    assert "timed out" in result["error"]


async def test_unregister_clears_session():
    relay = BrowserRelay()
    ws = AsyncMock()
    await relay.register("sess-1", ws)
    assert relay.is_connected("sess-1")
    await relay.unregister("sess-1")
    assert not relay.is_connected("sess-1")


async def test_global_set_get():
    from src.gateway.browser_relay import set_browser_relay, get_browser_relay
    relay = BrowserRelay()
    set_browser_relay(relay)
    assert get_browser_relay() is relay
    set_browser_relay(None)


async def test_handle_unknown_request_id_is_silent():
    relay = BrowserRelay()
    relay.handle_tool_result({"request_id": "nonexistent", "ok": True})  # must not raise
