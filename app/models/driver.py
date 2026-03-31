"""
Driver model - stores driver-specific information like vehicle details,
availability status, and current location.
"""

from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


class Driver(Base):
    """
    Driver table - extends User with driver-specific attributes.
    Each driver has a one-to-one relationship with a User record.
    """
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    vehicle_details = Column(String(255), nullable=False)  # e.g., "Toyota Camry - ABC1234"
    is_available = Column(Boolean, default=False)  # Online/offline toggle
    current_lat = Column(Float, nullable=True)  # Current latitude
    current_lng = Column(Float, nullable=True)  # Current longitude

    # Relationships
    user = relationship("User", back_populates="driver_profile")
    rides = relationship("Ride", back_populates="driver", foreign_keys="Ride.driver_id")
