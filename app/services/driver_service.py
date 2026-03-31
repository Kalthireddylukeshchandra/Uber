"""
Driver service - handles driver-specific operations like availability toggle,
ride acceptance/rejection, and ride completion.
"""

from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.driver import Driver
from app.models.ride import Ride, RideStatus
from app.models.user import User
from app.schemas.driver import DriverAvailability


def toggle_availability(
    availability_data: DriverAvailability,
    user: User,
    db: Session,
) -> Driver:
    """
    Toggle driver online/offline status and update current location.

    Args:
        availability_data: Contains is_available flag and optional location
        user: The driver user
        db: Database session

    Returns:
        Updated Driver object
    """
    driver = db.query(Driver).filter(Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found",
        )

    driver.is_available = availability_data.is_available

    # Update location if provided
    if availability_data.current_lat is not None:
        driver.current_lat = availability_data.current_lat
    if availability_data.current_lng is not None:
        driver.current_lng = availability_data.current_lng

    db.commit()
    db.refresh(driver)
    return driver


def get_driver_rides(user: User, db: Session) -> list[Ride]:
    """
    Get all rides assigned to the current driver.

    Returns:
        List of Ride objects assigned to the driver
    """
    driver = db.query(Driver).filter(Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found",
        )

    rides = db.query(Ride).filter(Ride.driver_id == driver.id).all()
    return rides


def accept_ride(ride_id: int, user: User, db: Session) -> Ride:
    """
    Driver accepts a ride request.
    Only the assigned driver can accept, and the ride must be in 'requested' status.

    Args:
        ride_id: ID of the ride to accept
        user: The driver user
        db: Database session

    Returns:
        Updated Ride object

    Raises:
        HTTPException: If ride not found, unauthorized, or invalid status
    """
    driver = db.query(Driver).filter(Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found",
        )

    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found",
        )

    # Verify the driver is assigned to this ride
    if ride.driver_id != driver.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this ride",
        )

    # Only accept rides in 'requested' status
    if ride.status != RideStatus.REQUESTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot accept ride with status: {ride.status.value}",
        )

    ride.status = RideStatus.ACCEPTED
    ride.updated_at = datetime.now(timezone.utc)

    # Mark driver as unavailable while on a ride
    driver.is_available = False

    db.commit()
    db.refresh(ride)
    return ride


def reject_ride(ride_id: int, user: User, db: Session) -> Ride:
    """
    Driver rejects a ride request.
    The system will try to find the next nearest available driver.

    Args:
        ride_id: ID of the ride to reject
        user: The driver user
        db: Database session

    Returns:
        Updated Ride object (may have a new driver assigned)
    """
    from app.services.ride_service import find_nearest_available_driver

    driver = db.query(Driver).filter(Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found",
        )

    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found",
        )

    if ride.driver_id != driver.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this ride",
        )

    if ride.status != RideStatus.REQUESTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject ride with status: {ride.status.value}",
        )

    # Try to find another available driver, excluding the one who rejected
    next_driver = find_nearest_available_driver(
        ride.pickup_lat, ride.pickup_lng, db,
        exclude_driver_ids=[driver.id],
    )

    if next_driver:
        ride.driver_id = next_driver.id
        ride.updated_at = datetime.now(timezone.utc)
    else:
        # No other drivers available - cancel the ride
        ride.status = RideStatus.CANCELLED
        ride.driver_id = None
        ride.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(ride)
    return ride


def start_ride(ride_id: int, user: User, db: Session) -> Ride:
    """
    Driver starts the ride (marks it as ongoing).
    The ride must be in 'accepted' status.
    """
    driver = db.query(Driver).filter(Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found",
        )

    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found",
        )

    if ride.driver_id != driver.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this ride",
        )

    if ride.status != RideStatus.ACCEPTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot start ride with status: {ride.status.value}",
        )

    ride.status = RideStatus.ONGOING
    ride.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ride)
    return ride


def complete_ride(ride_id: int, user: User, db: Session) -> Ride:
    """
    Driver completes the ride.
    The ride must be in 'ongoing' status (cannot skip directly from accepted to completed).

    Args:
        ride_id: ID of the ride to complete
        user: The driver user
        db: Database session

    Returns:
        Updated Ride object

    Raises:
        HTTPException: If ride not found, unauthorized, or invalid status
    """
    driver = db.query(Driver).filter(Driver.user_id == user.id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver profile not found",
        )

    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found",
        )

    if ride.driver_id != driver.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this ride",
        )

    # Must be ongoing to complete (enforces: requested -> accepted -> ongoing -> completed)
    if ride.status != RideStatus.ONGOING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot complete ride with status: {ride.status.value}. Ride must be ongoing.",
        )

    ride.status = RideStatus.COMPLETED
    ride.completed_at = datetime.now(timezone.utc)
    ride.updated_at = datetime.now(timezone.utc)

    # Make driver available again
    driver.is_available = True

    db.commit()
    db.refresh(ride)
    return ride
