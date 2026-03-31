"""
Driver tests - availability, ride acceptance/rejection, ride completion,
and driver-specific permissions.
"""

import pytest
from tests.conftest import auth_header


class TestDriverAvailability:
    """Tests for driver online/offline toggle."""

    def test_driver_can_go_online(self, client, driver_token):
        """Driver can toggle availability to online."""
        response = client.post(
            "/driver/availability",
            json={
                "is_available": True,
                "current_lat": 12.9716,
                "current_lng": 77.5946,
            },
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        assert response.json()["is_available"] is True

    def test_driver_can_go_offline(self, client, driver_token):
        """Driver can toggle availability to offline."""
        # Go online first
        client.post(
            "/driver/availability",
            json={"is_available": True, "current_lat": 12.9716, "current_lng": 77.5946},
            headers=auth_header(driver_token),
        )
        # Go offline
        response = client.post(
            "/driver/availability",
            json={"is_available": False},
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        assert response.json()["is_available"] is False

    def test_driver_location_updates(self, client, driver_token):
        """Driver location should update when toggling availability."""
        response = client.post(
            "/driver/availability",
            json={
                "is_available": True,
                "current_lat": 28.6139,
                "current_lng": 77.2090,
            },
            headers=auth_header(driver_token),
        )
        data = response.json()
        assert data["current_lat"] == 28.6139
        assert data["current_lng"] == 77.2090

    def test_passenger_cannot_toggle_availability(self, client, passenger_token):
        """Passenger should not be able to access driver availability endpoint."""
        response = client.post(
            "/driver/availability",
            json={"is_available": True},
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 403


class TestDriverRideManagement:
    """Tests for driver ride acceptance, rejection, and completion."""

    def test_driver_accepts_ride(self, client, passenger_token, available_driver, driver_token):
        """Driver can accept a ride assigned to them."""
        # Create a ride
        ride_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = ride_resp.json()["id"]

        # Accept the ride
        response = client.post(
            "/driver/accept-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "accepted"

    def test_driver_rejects_ride(self, client, passenger_token, available_driver, driver_token):
        """Driver can reject a ride, system tries to find another driver."""
        ride_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = ride_resp.json()["id"]

        # Reject the ride (no other drivers available, ride gets cancelled)
        response = client.post(
            "/driver/reject-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        # With only one driver, rejection leads to cancellation
        assert response.json()["status"] == "cancelled"

    def test_driver_rejects_ride_reassigned(
        self, client, passenger_token, available_driver, driver_token,
        second_available_driver, second_driver_token,
    ):
        """When driver rejects, ride is reassigned to another available driver."""
        ride_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = ride_resp.json()["id"]
        original_driver_id = ride_resp.json()["driver_id"]

        # Reject the ride
        response = client.post(
            "/driver/reject-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        # Ride should be reassigned, not cancelled
        assert response.json()["status"] == "requested"
        assert response.json()["driver_id"] != original_driver_id

    def test_driver_completes_ride(self, client, passenger_token, available_driver, driver_token):
        """Driver can complete a ride after accepting and starting it."""
        # Create and accept ride
        ride_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = ride_resp.json()["id"]

        client.post("/driver/accept-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))
        client.post("/driver/start-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))

        # Complete the ride
        response = client.post(
            "/driver/complete-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "completed"
        assert response.json()["completed_at"] is not None

    def test_driver_cannot_accept_others_ride(
        self, client, passenger_token, available_driver, driver_token,
        second_available_driver, second_driver_token,
    ):
        """A driver cannot accept a ride assigned to another driver."""
        ride_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = ride_resp.json()["id"]

        # Try to accept with the wrong driver
        # The ride was assigned to driver 1 (closest), so driver 2 should be rejected
        response = client.post(
            "/driver/accept-ride",
            json={"ride_id": ride_id},
            headers=auth_header(second_driver_token),
        )
        assert response.status_code == 403

    def test_driver_cannot_complete_ride_without_starting(
        self, client, passenger_token, available_driver, driver_token,
    ):
        """Driver cannot complete a ride that is only accepted (not started)."""
        ride_resp = client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )
        ride_id = ride_resp.json()["id"]

        # Accept but don't start
        client.post("/driver/accept-ride", json={"ride_id": ride_id}, headers=auth_header(driver_token))

        # Try to complete without starting
        response = client.post(
            "/driver/complete-ride",
            json={"ride_id": ride_id},
            headers=auth_header(driver_token),
        )
        assert response.status_code == 400
        assert "ongoing" in response.json()["detail"].lower()


class TestDriverRideList:
    """Tests for listing driver's rides."""

    def test_driver_can_view_assigned_rides(self, client, passenger_token, available_driver, driver_token):
        """Driver can see all rides assigned to them."""
        # Create a ride
        client.post(
            "/request-ride",
            json={
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "drop_lat": 12.9352,
                "drop_lng": 77.6245,
            },
            headers=auth_header(passenger_token),
        )

        # List driver's rides
        response = client.get(
            "/driver/rides",
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        rides = response.json()
        assert isinstance(rides, list)
        assert len(rides) >= 1

    def test_new_driver_has_no_rides(self, client, driver_token):
        """A newly registered driver should have no rides."""
        response = client.get(
            "/driver/rides",
            headers=auth_header(driver_token),
        )
        assert response.status_code == 200
        assert response.json() == []

    def test_passenger_cannot_access_driver_rides(self, client, passenger_token):
        """Passenger should not be able to access driver rides endpoint."""
        response = client.get(
            "/driver/rides",
            headers=auth_header(passenger_token),
        )
        assert response.status_code == 403
