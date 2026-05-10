import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.browser_relay import BrowserRelay, set_browser_relay
from src.gateway.ws_relay import router


@pytest.fixture
def relay_app():
    relay = BrowserRelay()
    set_browser_relay(relay)
    app = FastAPI()
    app.include_router(router)
    app.state.relay = relay
    return app, relay


def test_relay_ws_registers_and_routes_tool_result(relay_app):
    app, relay = relay_app
    with TestClient(app) as client:
        with client.websocket_connect("/ws/relay/sess-x") as ws:
            assert relay.is_connected("sess-x")
            # Send a tool_result
            ws.send_text(json.dumps({
                "type": "tool_result",
                "request_id": "req-123",
                "ok": True,
                "output": "hello",
            }))
    # After disconnect, session is unregistered
    assert not relay.is_connected("sess-x")


def test_relay_ws_rejects_when_no_relay():
    from src.gateway.browser_relay import set_browser_relay
    set_browser_relay(None)
    app = FastAPI()
    app.include_router(router)
    with TestClient(app) as client:
        with pytest.raises(Exception):
            with client.websocket_connect("/ws/relay/sess-y") as ws:
                ws.receive_text()  # should not get here
