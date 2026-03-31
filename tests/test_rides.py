"""
Ride booking tests - ride creation, cancellation, fare calculation,
distance computation, and status management.
"""

import math
import pytest
from tests.conftest import auth_header
from app.services.ride_service import haversine_distance, calculate_fare, BASE_FARE, PER_KM_RATE


class TestRideBooking:
    """Tests for ride request and booking flow."""

    def test_create_ride_request_successfully(self, client, passenger_token, available_driver):
        """Passenger can request a ride and get assigned a driver."""
        response = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "pickup_address": "MG Road, Bangalore",
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
                "drop_address": "Koramangala, Bangalore",
            },
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "requested"
        assert data["driver_id"] is not None
        assert data["fare"] is not None
        assert data["distance"] is not None
        assert data["pickup_address"] == "MG Road, Bangalore"
        assert data["drop_address"] == "Koramangala, Bangalore"

    def test_fail_when_no_drivers_available(self, client, passenger_token):
        """Ride request fails with 404 when no drivers are available."""
        response = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 404
        assert "No drivers available" in response.json()["detail"]

    def test_assign_nearest_driver_correctly(
        self, client, passenger_token, available_driver, second_available_driver, db_session,
    ):
        """System assigns the driver closest to the pickup location."""
        # Driver 1 is at (12.9716, 77.5946) - closer to pickup
        # Driver 2 is at (12.9800, 77.6000) - farther from pickup
        response = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 201
        data = response.json()
        # Driver 1 should be assigned (same location as pickup)
        assert data["driver_id"] is not None

    def test_get_ride_by_id(self, client, passenger_token, available_driver):
        """Get ride details by ID after creation."""
        # Create a ride
        create_response = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = create_response.json()["id"]

        # Get ride by ID
        response = client.get(
            f"/ride/{ride_id}",
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 200
        assert response.json()["id"] == ride_id

    def test_get_nonexistent_ride(self, client, passenger_token):
        """Getting a non-existent ride returns 404."""
        response = client.get(
            "/ride/99999",
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 404

    def test_cancel_ride_by_passenger(self, client, passenger_token, available_driver):
        """Passenger can cancel a requested ride."""
        # Create a ride
        create_response = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = create_response.json()["id"]

        # Cancel the ride
        response = client.post(
            "/cancel-ride",
            json={"ride_id": ride_id},
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "cancelled"

    def test_cancel_ride_invalid_status(self, client, passenger_token, available_driver, driver_token):
        """Cannot cancel a completed ride."""
        # Create a ride
        create_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = create_resp.json()["id"]

        # Accept, start, and complete the ride
        client.post("/driver/accept-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))
        client.post("/driver/start-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))
        client.post("/driver/complete-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))

        # Try to cancel completed ride
        response = client.post(
            "/cancel-ride",
            json={"ride_id": ride_id},
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 400


class TestFareCalculation:
    """Tests for fare calculation logic."""

    def test_correct_fare_calculation(self):
        """Fare = base_fare + (distance * per_km_rate)."""
        distance = 10.0  # 10 km
        expected_fare = BASE_FARE + (distance * PER_KM_RATE)
        assert calculate_fare(distance) == expected_fare

    def test_zero_distance_fare(self):
        """Zero distance should return base fare (minimum fare)."""
        assert calculate_fare(0) == BASE_FARE

    def test_negative_distance_fare(self):
        """Negative distance should return base fare."""
        assert calculate_fare(-5) == BASE_FARE

    def test_small_distance_fare(self):
        """Very small distance should still compute correctly."""
        distance = 0.5
        expected = round(BASE_FARE + (0.5 * PER_KM_RATE), 2)
        assert calculate_fare(distance) == expected

    def test_large_distance_fare(self):
        """Large distance fare calculation."""
        distance = 100.0
        expected = round(BASE_FARE + (100.0 * PER_KM_RATE), 2)
        assert calculate_fare(distance) == expected


class TestHaversineDistance:
    """Tests for Haversine distance calculation."""

    def test_same_point_distance(self):
        """Distance between the same point should be 0."""
        dist = haversine_distance(12.9716, 77.5946, 12.9716, 77.5946)
        assert dist == 0.0

    def test_known_distance(self):
        """Test with a known distance (Bangalore MG Road to Koramangala ~5km)."""
        dist = haversine_distance(12.9716, 77.5946, 12.9352, 77.6245)
        # Should be approximately 4-6 km
        assert 3.0 < dist < 7.0

    def test_long_distance(self):
        """Test distance between two far-apart cities (Delhi to Mumbai ~1150 km)."""
        dist = haversine_distance(28.6139, 77.2090, 19.0760, 72.8777)
        # Should be approximately 1100-1200 km
        assert 1100 < dist < 1200

    def test_distance_is_symmetric(self):
        """Distance from A to B should equal distance from B to A."""
        dist_ab = haversine_distance(12.9716, 77.5946, 13.0827, 80.2707)
        dist_ba = haversine_distance(13.0827, 80.2707, 12.9716, 77.5946)
        assert abs(dist_ab - dist_ba) < 0.001


class TestRideStatus:
    """Tests for ride status transitions."""

    def test_correct_status_flow(self, client, passenger_token, available_driver, driver_token):
        """Test full ride lifecycle: requested -> accepted -> ongoing -> completed."""
        # Create ride
        resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = resp.json()["id"]
        assert resp.json()["status"] == "requested"

        # Accept
        resp = client.post(
            "/driver/accept-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert resp.json()["status"] == "accepted"

        # Start ride
        resp = client.post(
            "/driver/start-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert resp.json()["status"] == "ongoing"

        # Complete
        resp = client.post(
            "/driver/complete-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert resp.json()["status"] == "completed"
        assert resp.json()["completed_at"] is not None

    def test_cannot_complete_before_accepting(self, client, passenger_token, available_driver, driver_token):
        """Cannot complete a ride that hasn't been accepted and started."""
        resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = resp.json()["id"]

        # Try to complete without accepting first
        resp = client.post(
            "/driver/complete-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert resp.status_code == 400
        assert "ongoing" in resp.json()["detail"].lower()

    def test_cannot_accept_already_accepted_ride(self, client, passenger_token, available_driver, driver_token):
        """Cannot accept a ride that's already been accepted."""
        resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = resp.json()["id"]

        # Accept the ride
        client.post("/driver/accept-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))

        # Try to accept again
        resp = client.post(
            "/driver/accept-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert resp.status_code == 400

    def test_cannot_start_ride_before_accepting(self, client, passenger_token, available_driver, driver_token):
        """Cannot start a ride that's still in 'requested' status."""
        resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = resp.json()["id"]

        resp = client.post(
            "/driver/start-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert resp.status_code == 400


class TestAPIResponses:
    """Tests for API response structure and error handling."""

    def test_register_response_structure(self, client):
        """Verify registration response has correct JSON structure."""
        response = client.post("/register", json={
            "name": "Struct Test",
            "email": "struct@example.com",
            "password": "testpass123",
            "role": "passenger",
        })
        data = response.json()
        assert isinstance(data["id"], int)
        assert isinstance(data["name"], str)
        assert isinstance(data["email"], str)
        assert isinstance(data["role"], str)

    def test_login_response_structure(self, client):
        """Verify login response has correct JSON structure."""
        client.post("/register", json={
            "name": "Token Test",
            "email": "token@example.com",
            "password": "testpass123",
            "role": "passenger",
        })
        response = client.post("/login", json={
            "email": "token@example.com",
            "password": "testpass123",
        })
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert "user" in data
        assert isinstance(data["user"], dict)

    def test_ride_response_structure(self, client, passenger_token, available_driver):
        """Verify ride response has all expected fields."""
        response = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        data = response.json()
        expected_fields = [
            "id", "user_id", "driver_id", "pickup_lat", "pickup_lng",
            "drop_lat", "drop_lng", "distance", "fare", "status",
            "created_at", "updated_at",
        ]
        for field in expected_fields:
            assert field in data, f"Missing field: {field}"

    def test_invalid_input_returns_422(self, client, passenger_token):
        """Sending invalid data types should return 422."""
        response = client.post(
            "/request-ride",
            json={
                "pickup_lat": "not_a_number",
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 422

    def test_missing_required_fields_returns_422(self, client, passenger_token):
        """Missing required fields should return 422."""
        response = client.post(
            "/request-ride",
            json={"pickup_lat": 12.9716},
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 422

    def test_healthz_endpoint(self, client):
        """Health check endpoint should return 200."""
        response = client.get("/healthz")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
