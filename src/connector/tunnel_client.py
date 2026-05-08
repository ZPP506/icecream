import asyncio
import json
import logging
from urllib.parse import urlencode

import websockets

from src.config import settings
from src.connector.auth import connector_identity
from src.connector.executor import ConnectorExecutor

logger = logging.getLogger(__name__)


class TunnelClient:
    def __init__(self, executor: ConnectorExecutor) -> None:
        self._executor = executor
        self._stopped = asyncio.Event()

    async def run_forever(self) -> None:
        connector_id, token = connector_identity()
        query = urlencode({"connector_id": connector_id, "token": token})
        ws_url = f"{settings.connector_ws_url}?{query}"
        while not self._stopped.is_set():
            try:
                async with websockets.connect(ws_url, ping_interval=20, ping_timeout=20) as ws:
                    logger.info("Connector linked: %s", connector_id)
                    await self._serve(ws)
            except Exception as exc:
                logger.warning("Connector tunnel disconnected: %s", exc)
                await asyncio.sleep(2)

    async def stop(self) -> None:
        self._stopped.set()

    async def _serve(self, ws) -> None:
        while not self._stopped.is_set():
            raw = await ws.recv()
            payload = json.loads(raw)
            if payload.get("type") != "invoke":
                continue
            req_id = payload.get("request_id", "")
            tool_name = payload.get("tool", "")
            arguments = payload.get("arguments", {})
            result = self._executor.execute(tool_name, arguments)
            result["request_id"] = req_id
            await ws.send(json.dumps(result, ensure_ascii=False))
