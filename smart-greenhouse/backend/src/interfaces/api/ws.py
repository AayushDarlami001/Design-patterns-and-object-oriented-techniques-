from fastapi import (
    APIRouter,
    WebSocket,
    WebSocketDisconnect,
)

from src.application.realtime.connection_manager import (
    dashboard_connection_manager,
)


router = APIRouter()


@router.websocket("/api/ws")
async def dashboard_websocket(
    websocket: WebSocket,
) -> None:
    await dashboard_connection_manager.connect(
        websocket
    )

    try:
        # Keep the connection alive.
        # The dashboard does not need to send
        # application commands through this socket.
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        dashboard_connection_manager.disconnect(
            websocket
        )

    except Exception:
        dashboard_connection_manager.disconnect(
            websocket
        )
        raise