"""
Driver API routes - availability, ride management, and driver-specific endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User, UserRole
from app.schemas.driver import DriverAvailability, DriverResponse
from app.schemas.ride import RideResponse, RideAccept
from app.services.auth_service import get_current_user, require_role
from app.services.driver_service import (
    toggle_availability,
    get_driver_rides,
    accept_ride,
    reject_ride,
    start_ride,
    complete_ride,
)
from app.services.websocket_service import manager

router = APIRouter(prefix="/driver", tags=["Driver"])


@router.post("/availability", response_model=DriverResponse)
def set_availability(
    availability_data: DriverAvailability,
    current_user: User = Depends(require_role(UserRole.DRIVER)),
    db: Session = Depends(get_db),
):
    """
    Toggle driver availability (online/offline).
    Optionally update current location.
    """
    driver = toggle_availability(availability_data, current_user, db)
    return driver


@router.get("/rides", response_model=list[RideResponse])
def list_driver_rides(
    current_user: User = Depends(require_role(UserRole.DRIVER)),
    db: Session = Depends(get_db),
):
    """
    Get all rides assigned to the current driver.
    """
    rides = get_driver_rides(current_user, db)
    return rides


@router.post("/accept-ride", response_model=RideResponse)
async def accept_ride_endpoint(
    ride_data: RideAccept,
    current_user: User = Depends(require_role(UserRole.DRIVER)),
    db: Session = Depends(get_db),
):
    """
    Accept a ride request. Only the assigned driver can accept.
    Sends real-time status update to the passenger via WebSocket.
    """
    ride = accept_ride(ride_data.ride_id, current_user, db)

    # Notify passenger that ride was accepted
    await manager.broadcast_ride_update(
        ride_id=ride.id,
        ride_status=ride.status.value,
        passenger_id=ride.user_id,
        driver_user_id=current_user.id,
        extra_data={"message": "Your ride has been accepted by the driver"},
    )

    return ride


@router.post("/reject-ride", response_model=RideResponse)
async def reject_ride_endpoint(
    ride_data: RideAccept,
    current_user: User = Depends(require_role(UserRole.DRIVER)),
    db: Session = Depends(get_db),
):
    """
    Reject a ride request. System will try to assign another driver.
    If no other driver is available, the ride will be cancelled.
    """
    ride = reject_ride(ride_data.ride_id, current_user, db)

    # Notify passenger about the update
    driver_user_id = None
    if ride.driver_id and ride.driver:
        driver_user_id = ride.driver.user_id
        # Notify new driver about the ride request
        await manager.send_ride_request_to_driver(
            driver_user_id=driver_user_id,
            ride_id=ride.id,
            pickup_address=ride.pickup_address,
            drop_address=ride.drop_address,
            fare=ride.fare,
            distance=ride.distance,
        )

    await manager.broadcast_ride_update(
        ride_id=ride.id,
        ride_status=ride.status.value,
        passenger_id=ride.user_id,
        driver_user_id=driver_user_id,
    )

    return ride


@router.post("/start-ride", response_model=RideResponse)
async def start_ride_endpoint(
    ride_data: RideAccept,
    current_user: User = Depends(require_role(UserRole.DRIVER)),
    db: Session = Depends(get_db),
):
    """
    Start a ride (mark as ongoing). Ride must be in 'accepted' status.
    """
    ride = start_ride(ride_data.ride_id, current_user, db)

    await manager.broadcast_ride_update(
        ride_id=ride.id,
        ride_status=ride.status.value,
        passenger_id=ride.user_id,
        driver_user_id=current_user.id,
        extra_data={"message": "Your ride is now ongoing"},
    )

    return ride


@router.post("/complete-ride", response_model=RideResponse)
async def complete_ride_endpoint(
    ride_data: RideAccept,
    current_user: User = Depends(require_role(UserRole.DRIVER)),
    db: Session = Depends(get_db),
):
    """
    Complete a ride. Ride must be in 'ongoing' status.
    Makes the driver available again for new rides.
    """
    ride = complete_ride(ride_data.ride_id, current_user, db)

    # Notify both parties that ride is completed
    await manager.broadcast_ride_update(
        ride_id=ride.id,
        ride_status=ride.status.value,
        passenger_id=ride.user_id,
        driver_user_id=current_user.id,
        extra_data={
            "message": "Ride completed",
            "fare": ride.fare,
            "distance": ride.distance,
        },
    )

    return ride
