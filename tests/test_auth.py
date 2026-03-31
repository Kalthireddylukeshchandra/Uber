"""
Authentication tests - registration, login, JWT validation, and edge cases.
"""

import pytest
from tests.conftest import auth_header


class TestUserRegistration:
    """Tests for user registration endpoint."""

    def test_register_passenger_successfully(self, client):
        """Register a new passenger - should return 201 with user data."""
        response = client.post("/register", json={
            "name": "John Doe",
            "email": "john@example.com",
            "password": "securepass123",
            "role": "passenger",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "John Doe"
        assert data["email"] == "john@example.com"
        assert data["role"] == "passenger"
        assert "id" in data
        # Password should NOT be in the response
        assert "password" not in data

    def test_register_driver_successfully(self, client):
        """Register a new driver - creates both user and driver profile."""
        response = client.post("/register/driver", json={
            "name": "Jane Smith",
            "email": "jane@example.com",
            "password": "driverpass123",
            "vehicle_details": "Honda Civic - XYZ5678",
            "current_lat": 12.9716,
            "current_lng": 77.5946,
        })
        assert response.status_code == 201
        data = response.json()
        assert data["vehicle_details"] == "Honda Civic - XYZ5678"
        assert "id" in data
        assert "user_id" in data

    def test_duplicate_email_registration(self, client):
        """Registering with an existing email should fail with 400."""
        # First registration
        client.post("/register", json={
            "name": "John Doe",
            "email": "duplicate@example.com",
            "password": "securepass123",
            "role": "passenger",
        })
        # Duplicate registration
        response = client.post("/register", json={
            "name": "John Doe 2",
            "email": "duplicate@example.com",
            "password": "anotherpass123",
            "role": "passenger",
        })
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    def test_duplicate_driver_registration(self, client):
        """Registering a driver with an existing email should fail."""
        client.post("/register/driver", json={
            "name": "Driver One",
            "email": "driver_dup@example.com",
            "password": "driverpass123",
            "vehicle_details": "Car A",
        })
        response = client.post("/register/driver", json={
            "name": "Driver Two",
            "email": "driver_dup@example.com",
            "password": "driverpass456",
            "vehicle_details": "Car B",
        })
        assert response.status_code == 400

    def test_register_with_invalid_email(self, client):
        """Registration with an invalid email format should fail with 422."""
        response = client.post("/register", json={
            "name": "Invalid Email",
            "email": "not-an-email",
            "password": "securepass123",
            "role": "passenger",
        })
        assert response.status_code == 422

    def test_register_with_short_password(self, client):
        """Registration with a too-short password should fail with 422."""
        response = client.post("/register", json={
            "name": "Short Pass",
            "email": "short@example.com",
            "password": "12345",
            "role": "passenger",
        })
        assert response.status_code == 422

    def test_register_with_empty_name(self, client):
        """Registration with empty name should fail with 422."""
        response = client.post("/register", json={
            "name": "",
            "email": "empty@example.com",
            "password": "securepass123",
            "role": "passenger",
        })
        assert response.status_code == 422


class TestUserLogin:
    """Tests for user login endpoint."""

    def test_login_with_valid_credentials(self, client):
        """Login with correct credentials returns JWT token."""
        # Register first
        client.post("/register", json={
            "name": "Login Test",
            "email": "login@example.com",
            "password": "loginpass123",
            "role": "passenger",
        })
        # Login
        response = client.post("/login", json={
            "email": "login@example.com",
            "password": "loginpass123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "login@example.com"

    def test_login_with_invalid_password(self, client):
        """Login with wrong password returns 401."""
        client.post("/register", json={
            "name": "Wrong Pass",
            "email": "wrongpass@example.com",
            "password": "correctpass123",
            "role": "passenger",
        })
        response = client.post("/login", json={
            "email": "wrongpass@example.com",
            "password": "incorrectpass",
        })
        assert response.status_code == 401
        assert "Invalid email or password" in response.json()["detail"]

    def test_login_with_nonexistent_email(self, client):
        """Login with an unregistered email returns 401."""
        response = client.post("/login", json={
            "email": "nobody@example.com",
            "password": "anypassword",
        })
        assert response.status_code == 401

    def test_login_driver_successfully(self, client):
        """Driver login returns token with driver role."""
        client.post("/register/driver", json={
            "name": "Driver Login",
            "email": "driverlogin@example.com",
            "password": "driverpass123",
            "vehicle_details": "BMW - DEF4567",
        })
        response = client.post("/login", json={
            "email": "driverlogin@example.com",
            "password": "driverpass123",
        })
        assert response.status_code == 200
        assert response.json()["user"]["role"] == "driver"


class TestProtectedRoutes:
    """Tests for JWT-protected endpoints."""

    def test_access_protected_route_without_token(self, client):
        """Accessing a protected route without token returns 401 or 403."""
        response = client.get("/ride/1")
        assert response.status_code in (401, 403)

    def test_access_protected_route_with_invalid_token(self, client):
        """Accessing a protected route with invalid token returns 401."""
        response = client.get(
            "/ride/1",
            headers={"Authorization": "Bearer invalid_token_here"},
        )
        assert response.status_code == 401

    def test_access_driver_route_as_passenger(self, client, passenger_token):
        """Passenger trying to access driver endpoints returns 403."""
        response = client.post(
            "/driver/availability",
            json={"is_available": True},
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 403
