"""
Ride service - handles ride requests, fare calculation,
distance computation (Haversine), and driver assignment.
"""

import math
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.ride import Ride, RideStatus
from app.models.driver import Driver
from app.models.user import User
from app.schemas.ride import RideRequest

# Fare configuration
BASE_FARE = 50.0        # Base fare in currency units
PER_KM_RATE = 12.0      # Rate per kilometer
EARTH_RADIUS_KM = 6371  # Earth's radius in kilometers


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth
    using the Haversine formula.

    Args:
        lat1, lng1: Latitude and longitude of point 1 (in degrees)
        lat2, lng2: Latitude and longitude of point 2 (in degrees)

    Returns:
        Distance in kilometers
    """
    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)

    # Haversine formula
    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return EARTH_RADIUS_KM * c


def calculate_fare(distance_km: float) -> float:
    """
    Calculate the fare based on distance.
    Formula: base_fare + (distance * per_km_rate)

    Args:
        distance_km: Distance in kilometers

    Returns:
        Calculated fare rounded to 2 decimal places
    """
    if distance_km <= 0:
        return BASE_FARE  # Minimum fare is the base fare
    return round(BASE_FARE + (distance_km * PER_KM_RATE), 2)


def find_nearest_available_driver(
    pickup_lat: float,
    pickup_lng: float,
    db: Session,
    exclude_driver_ids: list[int] | None = None,
) -> Driver | None:
    """
    Find the nearest available driver to the pickup location.
    Uses Haversine distance to determine proximity.

    Args:
        pickup_lat: Pickup latitude
        pickup_lng: Pickup longitude
        db: Database session
        exclude_driver_ids: List of driver IDs to exclude (e.g., already rejected)

    Returns:
        The nearest available Driver or None if no drivers available
    """
    query = db.query(Driver).filter(
        Driver.is_available == True,
        Driver.current_lat.isnot(None),
        Driver.current_lng.isnot(None),
    )

    if exclude_driver_ids:
        query = query.filter(Driver.id.notin_(exclude_driver_ids))

    available_drivers = query.all()

    if not available_drivers:
        return None

    # Find the driver closest to the pickup location
    nearest_driver = None
    min_distance = float("inf")

    for driver in available_drivers:
        dist = haversine_distance(
            pickup_lat, pickup_lng,
            driver.current_lat, driver.current_lng,
        )
        if dist < min_distance:
            min_distance = dist
            nearest_driver = driver

    return nearest_driver


def create_ride(ride_data: RideRequest, user: User, db: Session) -> Ride:
    """
    Create a new ride request.
    Calculates distance and fare, assigns nearest available driver.

    Args:
        ride_data: Ride request data with pickup and drop locations
        user: The passenger requesting the ride
        db: Database session

    Returns:
        The created Ride object

    Raises:
        HTTPException: If no drivers are available
    """
    # Calculate distance using Haversine formula
    distance = haversine_distance(
        ride_data.pickup_lat, ride_data.pickup_lng,
        ride_data.drop_lat, ride_data.drop_lng,
    )

    # Calculate fare
    fare = calculate_fare(distance)

    # Find nearest available driver
    nearest_driver = find_nearest_available_driver(
        ride_data.pickup_lat, ride_data.pickup_lng, db,
    )

    if nearest_driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No drivers available at this time",
        )

    # Create the ride
    new_ride = Ride(
        user_id=user.id,
        driver_id=nearest_driver.id,
        pickup_lat=ride_data.pickup_lat,
        pickup_lng=ride_data.pickup_lng,
        pickup_address=ride_data.pickup_address,
        drop_lat=ride_data.drop_lat,
        drop_lng=ride_data.drop_lng,
        drop_address=ride_data.drop_address,
        distance=round(distance, 2),
        fare=fare,
        status=RideStatus.REQUESTED,
    )
    db.add(new_ride)
    db.commit()
    db.refresh(new_ride)

    return new_ride


def get_ride_by_id(ride_id: int, db: Session) -> Ride:
    """
    Retrieve a ride by its ID.

    Raises:
        HTTPException: If ride not found
    """
    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found",
        )
    return ride


def cancel_ride(ride_id: int, user: User, db: Session) -> Ride:
    """
    Cancel a ride. Only the passenger or the assigned driver can cancel.
    Can only cancel rides that are in 'requested' or 'accepted' status.

    Raises:
        HTTPException: If ride not found, unauthorized, or invalid status
    """
    ride = get_ride_by_id(ride_id, db)

    # Verify the user is authorized to cancel
    is_passenger = ride.user_id == user.id
    is_driver = (
        user.driver_profile is not None
        and ride.driver_id == user.driver_profile.id
    )

    if not is_passenger and not is_driver:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to cancel this ride",
        )

    # Only allow cancellation of requested or accepted rides
    if ride.status not in (RideStatus.REQUESTED, RideStatus.ACCEPTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel ride with status: {ride.status.value}",
        )

    ride.status = RideStatus.CANCELLED
    ride.updated_at = datetime.now(timezone.utc)

    # Make the driver available again if one was assigned
    if ride.driver_id:
        driver = db.query(Driver).filter(Driver.id == ride.driver_id).first()
        if driver:
            driver.is_available = True

    db.commit()
    db.refresh(ride)
    return ride
