"""
Ride API routes - ride request, status, and cancellation endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.schemas.ride import RideRequest, RideResponse, RideCancel
from app.services.auth_service import get_current_user
from app.services.ride_service import create_ride, get_ride_by_id, cancel_ride
from app.services.websocket_service import manager

router = APIRouter(tags=["Rides"])


@router.post("/request-ride", response_model=RideResponse, status_code=201)
async def request_ride(
    ride_data: RideRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Request a new ride. System calculates distance, fare, and assigns nearest driver.
    Sends real-time notification to the assigned driver via WebSocket.
    """
    ride = create_ride(ride_data, current_user, db)

    # Send real-time notification to the assigned driver
    if ride.driver_id and ride.driver:
        await manager.send_ride_request_to_driver(
            driver_user_id=ride.driver.user_id,
            ride_id=ride.id,
            pickup_address=ride.pickup_address,
            drop_address=ride.drop_address,
            fare=ride.fare,
            distance=ride.distance,
        )

    return ride


@router.get("/ride/{ride_id}", response_model=RideResponse)
def get_ride(
    ride_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get ride details by ID. Accessible to the passenger, assigned driver, or admin.
    """
    ride = get_ride_by_id(ride_id, db)
    return ride


@router.post("/cancel-ride", response_model=RideResponse)
async def cancel_ride_endpoint(
    cancel_data: RideCancel,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Cancel a ride. Only the passenger or assigned driver can cancel.
    Sends real-time status update via WebSocket.
    """
    ride = cancel_ride(cancel_data.ride_id, current_user, db)

    # Broadcast cancellation update
    driver_user_id = None
    if ride.driver_id and ride.driver:
        driver_user_id = ride.driver.user_id

    await manager.broadcast_ride_update(
        ride_id=ride.id,
        ride_status=ride.status.value,
        passenger_id=ride.user_id,
        driver_user_id=driver_user_id,
    )

    return ride
