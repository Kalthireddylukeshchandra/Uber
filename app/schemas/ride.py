"""
Pydantic schemas for ride-related operations.
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field
from app.models.ride import RideStatus


class RideRequest(BaseModel):
    """Schema for requesting a new ride."""
    pickup_lat: float = Field(..., ge=-90, le=90, examples=[12.9716])
    pickup_lng: float = Field(..., ge=-180, le=180, examples=[77.5946])
    pickup_address: Optional[str] = Field(None, max_length=255, examples=["MG Road, Bangalore"])
    drop_lat: float = Field(..., ge=-90, le=90, examples=[12.9352])
    drop_lng: float = Field(..., ge=-180, le=180, examples=[77.6245])
    drop_address: Optional[str] = Field(None, max_length=255, examples=["Koramangala, Bangalore"])


class RideAccept(BaseModel):
    """Schema for driver accepting a ride."""
    ride_id: int = Field(..., examples=[1])


class RideCancel(BaseModel):
    """Schema for cancelling a ride."""
    ride_id: int = Field(..., examples=[1])


class RideResponse(BaseModel):
    """Schema for ride data in API responses."""
    id: int
    user_id: int
    driver_id: Optional[int]
    pickup_lat: float
    pickup_lng: float
    pickup_address: Optional[str]
    drop_lat: float
    drop_lng: float
    drop_address: Optional[str]
    distance: Optional[float]
    fare: Optional[float]
    status: RideStatus
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}
