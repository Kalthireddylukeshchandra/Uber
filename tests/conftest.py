"""
Test configuration and fixtures.
Uses an in-memory SQLite database for test isolation.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import Base, get_db
from app.main import app

# In-memory SQLite for testing - fast and isolated
TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency with test database."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override the DB dependency for all tests
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    """Create tables before each test and drop them after."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def db_session():
    """Direct database session for test setup."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def passenger_token(client):
    """Register and login a passenger, return the auth token."""
    client.post("/register", json={
        "name": "Test Passenger",
        "email": "passenger@test.com",
        "password": "testpass123",
        "role": "passenger",
    })
    response = client.post("/login", json={
        "email": "passenger@test.com",
        "password": "testpass123",
    })
    return response.json()["access_token"]


@pytest.fixture
def driver_token(client):
    """Register a driver and return the auth token."""
    client.post("/register/driver", json={
        "name": "Test Driver",
        "email": "driver@test.com",
        "password": "driverpass123",
        "vehicle_details": "Toyota Camry - ABC1234",
        "current_lat": 12.9716,
        "current_lng": 77.5946,
    })
    response = client.post("/login", json={
        "email": "driver@test.com",
        "password": "driverpass123",
    })
    return response.json()["access_token"]


@pytest.fixture
def available_driver(client, driver_token):
    """Set up an available driver and return the token."""
    client.post(
        "/driver/availability",
        json={"is_available": True, "current_lat": 12.9716, "current_lng": 77.5946},
        headers={"Authorization": f"Bearer {driver_token}"},
    )
    return driver_token


@pytest.fixture
def second_driver_token(client):
    """Register a second driver and return the auth token."""
    client.post("/register/driver", json={
        "name": "Second Driver",
        "email": "driver2@test.com",
        "password": "driverpass123",
        "vehicle_details": "Honda Civic - XYZ5678",
        "current_lat": 12.9800,
        "current_lng": 77.6000,
    })
    response = client.post("/login", json={
        "email": "driver2@test.com",
        "password": "driverpass123",
    })
    return response.json()["access_token"]


@pytest.fixture
def second_available_driver(client, second_driver_token):
    """Set up a second available driver and return the token."""
    client.post(
        "/driver/availability",
        json={"is_available": True, "current_lat": 12.9800, "current_lng": 77.6000},
        headers={"Authorization": f"Bearer {second_driver_token}"},
    )
    return second_driver_token


def auth_header(token: str) -> dict:
    """Helper to create authorization header."""
    return {"Authorization": f"Bearer {token}"}
