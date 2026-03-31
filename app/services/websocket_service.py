"""
WebSocket service - manages real-time connections for ride updates.
Drivers and passengers can subscribe to ride status changes.
"""

from fastapi import WebSocket
from typing import Optional
import json


class ConnectionManager:
    """
    Manages WebSocket connections for real-time ride updates.
    Connections are tracked by user_id for targeted messaging.
    """

    def __init__(self):
        # Maps user_id to their WebSocket connection
        self.active_connections: dict[int, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        """Accept a WebSocket connection and register it."""
        await websocket.accept()
        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: int):
        """Remove a WebSocket connection."""
        self.active_connections.pop(user_id, None)

    async def send_personal_message(self, message: dict, user_id: int):
        """Send a JSON message to a specific user."""
        websocket = self.active_connections.get(user_id)
        if websocket:
            try:
                await websocket.send_json(message)
            except Exception:
                # Connection might be closed; clean up
                self.disconnect(user_id)

    async def broadcast_ride_update(
        self,
        ride_id: int,
        ride_status: str,
        passenger_id: int,
        driver_user_id: Optional[int] = None,
        extra_data: Optional[dict] = None,
    ):
        """
        Broadcast a ride status update to both passenger and driver.

        Args:
            ride_id: The ride ID
            ride_status: Current ride status
            passenger_id: User ID of the passenger
            driver_user_id: User ID of the driver (if assigned)
            extra_data: Additional data to include in the message
        """
        message = {
            "type": "ride_update",
            "ride_id": ride_id,
            "status": ride_status,
        }
        if extra_data:
            message.update(extra_data)

        # Notify passenger
        await self.send_personal_message(message, passenger_id)

        # Notify driver if assigned
        if driver_user_id:
            await self.send_personal_message(message, driver_user_id)

    async def send_ride_request_to_driver(
        self,
        driver_user_id: int,
        ride_id: int,
        pickup_address: str | None,
        drop_address: str | None,
        fare: float | None,
        distance: float | None,
    ):
        """
        Send a new ride request notification to a driver.

        Args:
            driver_user_id: User ID of the driver
            ride_id: The ride ID
            pickup_address: Pickup location description
            drop_address: Drop location description
            fare: Estimated fare
            distance: Estimated distance in km
        """
        message = {
            "type": "new_ride_request",
            "ride_id": ride_id,
            "pickup_address": pickup_address,
            "drop_address": drop_address,
            "fare": fare,
            "distance": distance,
        }
        await self.send_personal_message(message, driver_user_id)


# Singleton connection manager instance
manager = ConnectionManager()
