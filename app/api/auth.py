"""
Authentication API routes - registration and login endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.user import UserRegister, UserLogin, UserResponse, TokenResponse
from app.schemas.driver import DriverRegister, DriverResponse
from app.services.auth_service import register_user, register_driver, login_user

router = APIRouter(tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """
    Register a new user (passenger or admin).
    For driver registration, use /register/driver instead.
    """
    user = register_user(user_data, db)
    return user


@router.post("/register/driver", response_model=DriverResponse, status_code=201)
def register_driver_endpoint(
    driver_data: DriverRegister,
    db: Session = Depends(get_db),
):
    """
    Register a new driver with user account and driver profile.
    Creates both User (role=driver) and Driver records.
    """
    _, driver = register_driver(
        name=driver_data.name,
        email=driver_data.email,
        password=driver_data.password,
        vehicle_details=driver_data.vehicle_details,
        db=db,
        current_lat=driver_data.current_lat,
        current_lng=driver_data.current_lng,
    )
    return driver


@router.post("/login", response_model=TokenResponse)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate a user and return a JWT access token.
    """
    token, user = login_user(login_data, db)
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
    )
