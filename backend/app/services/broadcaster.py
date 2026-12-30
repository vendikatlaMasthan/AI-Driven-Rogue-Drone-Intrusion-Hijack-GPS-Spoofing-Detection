"""Thread-safe WebSocket broadcaster bridged cleanly onto FastAPI's asyncio event loop."""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketBroadcaster:
    """Manages active WebSocket clients and delivers JSON messages safely from any thread."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._lock = threading.RLock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._queue: asyncio.Queue[dict[str, Any]] | None = None
        self._drain_task: asyncio.Task | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        self._queue = asyncio.Queue()
        self._drain_task = loop.create_task(self._drain_loop())

    async def shutdown(self) -> None:
        if self._drain_task and not self._drain_task.done():
            self._drain_task.cancel()
            try:
                await self._drain_task
            except asyncio.CancelledError:
                pass
        with self._lock:
            clients = list(self._clients)
            self._clients.clear()
        for ws in clients:
            try:
                await ws.close()
            except Exception:
                pass

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        with self._lock:
            self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        with self._lock:
            self._clients.discard(ws)

    def publish(self, msg_type: str, data: Any) -> None:
        """Non-blocking publish safe to call from the simulator background thread or sync routes."""
        message = {"type": msg_type, "data": data}
        loop = self._loop
        queue = self._queue
        if loop is None or queue is None or loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(queue.put_nowait, message)
        except RuntimeError:
            pass

    async def broadcast_now(self, msg_type: str, data: Any) -> None:
        await self._send_to_all({"type": msg_type, "data": data})

    async def _drain_loop(self) -> None:
        assert self._queue is not None
        while True:
            message = await self._queue.get()
            await self._send_to_all(message)

    async def _send_to_all(self, message: dict[str, Any]) -> None:
        with self._lock:
            clients = list(self._clients)
        if not clients:
            return
        stale: list[WebSocket] = []
        for ws in clients:
            try:
                await ws.send_json(message)
            except Exception:
                stale.append(ws)
        if stale:
            with self._lock:
                for ws in stale:
                    self._clients.discard(ws)
