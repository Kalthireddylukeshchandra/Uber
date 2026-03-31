"""
Pydantic schemas for driver-related operations.
"""

from typing import Optional
from pydantic import BaseModel, Field


class DriverCreate(BaseModel):
    """Schema for creating a driver profile (used during registration)."""
    vehicle_details: str = Field(..., min_length=1, max_length=255, examples=["Toyota Camry - ABC1234"])
    current_lat: Optional[float] = Field(None, ge=-90, le=90, examples=[12.9716])
    current_lng: Optional[float] = Field(None, ge=-180, le=180, examples=[77.5946])


class DriverAvailability(BaseModel):
    """Schema for toggling driver availability."""
    is_available: bool = Field(..., examples=[True])
    current_lat: Optional[float] = Field(None, ge=-90, le=90, examples=[12.9716])
    current_lng: Optional[float] = Field(None, ge=-180, le=180, examples=[77.5946])


class DriverResponse(BaseModel):
    """Schema for driver data in API responses."""
    id: int
    user_id: int
    vehicle_details: str
    is_available: bool
    current_lat: Optional[float]
    current_lng: Optional[float]

    model_config = {"from_attributes": True}


class DriverRegister(BaseModel):
    """Schema for registering a new driver (user + driver profile)."""
    name: str = Field(..., min_length=1, max_length=100, examples=["Jane Smith"])
    email: str = Field(..., examples=["jane@example.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["driverpass123"])
    vehicle_details: str = Field(..., min_length=1, max_length=255, examples=["Honda Civic - XYZ5678"])
    current_lat: Optional[float] = Field(None, ge=-90, le=90)
    current_lng: Optional[float] = Field(None, ge=-180, le=180)
