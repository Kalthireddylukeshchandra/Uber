"""
Ride model - represents a ride booking with status tracking,
location details, fare calculation, and timestamps.
"""

import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Enum, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.database import Base


class RideStatus(str, enum.Enum):
    """Enum for ride lifecycle statuses."""
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    ONGOING = "ongoing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Ride(Base):
    """
    Ride table - stores all ride-related information including
    pickup/drop locations, fare, status, and timestamps.
    """
    __tablename__ = "rides"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)  # Null until assigned

    # Location details
    pickup_lat = Column(Float, nullable=False)
    pickup_lng = Column(Float, nullable=False)
    pickup_address = Column(String(255), nullable=True)
    drop_lat = Column(Float, nullable=False)
    drop_lng = Column(Float, nullable=False)
    drop_address = Column(String(255), nullable=True)

    # Fare and distance
    distance = Column(Float, nullable=True)  # Distance in km
    fare = Column(Float, nullable=True)  # Calculated fare

    # Status tracking
    status = Column(Enum(RideStatus), default=RideStatus.REQUESTED, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    passenger = relationship("User", back_populates="rides_as_passenger", foreign_keys=[user_id])
    driver = relationship("Driver", back_populates="rides", foreign_keys=[driver_id])
    payment = relationship("Payment", back_populates="ride", uselist=False)
