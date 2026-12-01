import asyncio
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """
    Keeps track of connected dashboard WebSocket clients.

    Domain/application events may be published from FastAPI
    worker threads, so broadcast scheduling must be safe from
    outside the main asyncio event loop.
    """

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(
        self,
        loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        """
        Bind the manager to the API's main event loop.

        Called once during FastAPI startup.
        """
        if loop is None:
            loop = asyncio.get_running_loop()

        self._loop = loop

    async def connect(
        self,
        websocket: WebSocket,
    ) -> None:
        await websocket.accept()

        if websocket not in self._connections:
            self._connections.append(websocket)

    def disconnect(
        self,
        websocket: WebSocket,
    ) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)

    async def broadcast(
        self,
        message: dict[str, Any],
    ) -> None:
        """
        Send one JSON message to every connected dashboard.
        Dead connections are removed automatically.
        """
        disconnected: list[WebSocket] = []

        for websocket in list(
            self._connections
        ):
            try:
                await websocket.send_json(
                    message
                )

            except Exception:
                disconnected.append(
                    websocket
                )

        for websocket in disconnected:
            self.disconnect(websocket)

    def schedule_broadcast(
        self,
        message: dict[str, Any],
    ) -> None:
        """
        Schedule a broadcast from either the asyncio loop
        or a FastAPI worker thread.

        If the application event loop has not started yet,
        silently do nothing. This also keeps unit tests that
        publish domain events without running the API safe.
        """
        loop = self._loop

        if loop is None or loop.is_closed():
            return

        try:
            running_loop = (
                asyncio.get_running_loop()
            )
        except RuntimeError:
            running_loop = None

        if running_loop is loop:
            loop.create_task(
                self.broadcast(message)
            )
            return

        asyncio.run_coroutine_threadsafe(
            self.broadcast(message),
            loop,
        )

    @property
    def connection_count(self) -> int:
        return len(self._connections)


dashboard_connection_manager = (
    ConnectionManager()
)