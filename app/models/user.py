"""
User model - represents passengers, drivers, and admins in the system.
"""

import enum
from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship
from app.db.database import Base


class UserRole(str, enum.Enum):
    """Enum for user roles in the system."""
    PASSENGER = "passenger"
    DRIVER = "driver"
    ADMIN = "admin"


class User(Base):
    """
    User table - stores authentication and profile information.
    Linked to Driver profile (one-to-one) and Rides (one-to-many).
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)  # Hashed password
    role = Column(Enum(UserRole), default=UserRole.PASSENGER, nullable=False)

    # Relationships
    driver_profile = relationship("Driver", back_populates="user", uselist=False)
    rides_as_passenger = relationship("Ride", back_populates="passenger", foreign_keys="Ride.user_id")
