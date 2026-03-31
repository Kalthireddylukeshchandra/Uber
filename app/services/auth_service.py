"""
Authentication service - handles user registration, login, password hashing, and JWT tokens.
"""

import os
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.db.database import get_db
from app.models.user import User, UserRole
from app.models.driver import Driver
from app.schemas.user import UserRegister, UserLogin

# JWT configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "ride-booking-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# HTTP Bearer token scheme for protected endpoints
security = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash a plain text password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain text password against a bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(data: dict) -> str:
    """
    Create a JWT access token with an expiration time.
    The token payload includes user_id, email, and role.
    """
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """
    Decode and validate a JWT access token.
    Raises HTTPException if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency to extract and validate the current user from the JWT token.
    Used as a FastAPI dependency in protected routes.
    """
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


def require_role(required_role: UserRole):
    """
    Dependency factory to restrict access to specific user roles.
    Usage: Depends(require_role(UserRole.DRIVER))
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_role.value}",
            )
        return current_user
    return role_checker


def register_user(user_data: UserRegister, db: Session) -> User:
    """
    Register a new user. Checks for duplicate email and hashes the password.
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create new user with hashed password
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password=hash_password(user_data.password),
        role=user_data.role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def register_driver(
    name: str,
    email: str,
    password: str,
    vehicle_details: str,
    db: Session,
    current_lat: float | None = None,
    current_lng: float | None = None,
) -> tuple[User, Driver]:
    """
    Register a new driver - creates both User and Driver records.
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create user with driver role
    new_user = User(
        name=name,
        email=email,
        password=hash_password(password),
        role=UserRole.DRIVER,
    )
    db.add(new_user)
    db.flush()  # Flush to get the user ID

    # Create driver profile
    new_driver = Driver(
        user_id=new_user.id,
        vehicle_details=vehicle_details,
        is_available=False,
        current_lat=current_lat,
        current_lng=current_lng,
    )
    db.add(new_driver)
    db.commit()
    db.refresh(new_user)
    db.refresh(new_driver)
    return new_user, new_driver


def login_user(login_data: UserLogin, db: Session) -> tuple[str, User]:
    """
    Authenticate a user and return a JWT token.
    Raises HTTPException if credentials are invalid.
    """
    user = db.query(User).filter(User.email == login_data.email).first()
    if not user or not verify_password(login_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Create JWT token with user claims
    token = create_access_token({
        "user_id": user.id,
        "email": user.email,
        "role": user.role.value,
    })
    return token, user
