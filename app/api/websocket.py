"""
WebSocket API route - real-time ride status updates.
Clients connect with their JWT token for authentication.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.services.auth_service import decode_access_token
from app.services.websocket_service import manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT token for authentication"),
):
    """
    WebSocket endpoint for real-time ride updates.

    Connect with: ws://host/ws?token=<jwt_token>

    Messages sent to the client:
    - new_ride_request: When a new ride is assigned to a driver
    - ride_update: When a ride status changes (accepted, ongoing, completed, cancelled)

    The client can send heartbeat pings to keep the connection alive.
    """
    # Validate token
    try:
        payload = decode_access_token(token)
        user_id = payload.get("user_id")
        if user_id is None:
            await websocket.close(code=4001, reason="Invalid token")
            return
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    # Register the connection
    await manager.connect(websocket, user_id)

    try:
        # Keep the connection alive and handle incoming messages
        while True:
            data = await websocket.receive_text()
            # Echo back acknowledgment (clients can send pings)
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(user_id)
