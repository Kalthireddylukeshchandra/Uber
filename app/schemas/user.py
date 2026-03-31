"""
Pydantic schemas for user registration, login, and responses.
"""

from pydantic import BaseModel, EmailStr, Field
from app.models.user import UserRole


class UserRegister(BaseModel):
    """Schema for user registration request."""
    name: str = Field(..., min_length=1, max_length=100, examples=["John Doe"])
    email: EmailStr = Field(..., examples=["john@example.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["securepass123"])
    role: UserRole = Field(default=UserRole.PASSENGER, examples=["passenger"])


class UserLogin(BaseModel):
    """Schema for user login request."""
    email: EmailStr = Field(..., examples=["john@example.com"])
    password: str = Field(..., examples=["securepass123"])


class UserResponse(BaseModel):
    """Schema for user data in API responses."""
    id: int
    name: str
    email: str
    role: UserRole

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """Schema for JWT token response after login."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
