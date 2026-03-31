# Ride Booking Application - Backend API

A complete backend system for a ride booking application (similar to Uber/Ola Lite) built with **FastAPI** and **SQLite** (easily switchable to PostgreSQL).

## Features

### Authentication
- JWT-based authentication with bcrypt password hashing
- Role-based access control: **Passenger**, **Driver**, **Admin**
- Protected endpoints with dependency injection

### Ride Flow
- Passenger requests a ride with pickup and drop locations
- System calculates distance (Haversine formula) and estimated fare
- System assigns the nearest available driver automatically
- Driver can accept/reject ride requests
- Full ride lifecycle: `requested → accepted → ongoing → completed → cancelled`

### Driver Features
- Toggle availability (online/offline)
- View assigned rides
- Accept/reject ride requests
- Start and complete rides

### Real-Time Updates
- WebSocket endpoint for live ride status updates
- Notifications sent to both passenger and driver on status changes

### Fare Calculation
- Base fare: ₹50
- Per km rate: ₹12/km
- Formula: `fare = base_fare + (distance_km × per_km_rate)`

## Project Structure

```
ride_booking_app/
├── app/
│   ├── api/            # API route handlers
│   │   ├── auth.py     # Registration & login endpoints
│   │   ├── rides.py    # Ride request, status, cancellation
│   │   ├── drivers.py  # Driver availability, ride management
│   │   └── websocket.py # WebSocket for real-time updates
│   ├── models/         # SQLAlchemy ORM models
│   │   ├── user.py     # User model with roles
│   │   ├── driver.py   # Driver profile & location
│   │   ├── ride.py     # Ride with status tracking
│   │   └── payment.py  # Payment model (optional)
│   ├── schemas/        # Pydantic request/response models
│   │   ├── user.py     # Auth schemas
│   │   ├── driver.py   # Driver schemas
│   │   └── ride.py     # Ride schemas
│   ├── services/       # Business logic layer
│   │   ├── auth_service.py    # Auth, JWT, password hashing
│   │   ├── ride_service.py    # Ride creation, Haversine, fare
│   │   ├── driver_service.py  # Driver operations
│   │   └── websocket_service.py # WebSocket connection manager
│   ├── db/
│   │   └── database.py # Database config & session management
│   └── main.py         # FastAPI application entry point
├── tests/
│   ├── conftest.py     # Test fixtures & configuration
│   ├── test_auth.py    # Authentication tests (11 tests)
│   ├── test_rides.py   # Ride booking tests (22 tests)
│   └── test_drivers.py # Driver tests (12 tests)
└── pyproject.toml      # Dependencies
```

## API Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/register` | Register a passenger/admin | No |
| POST | `/register/driver` | Register a driver | No |
| POST | `/login` | Login and get JWT token | No |
| POST | `/request-ride` | Request a new ride | Yes (Passenger) |
| GET | `/ride/{ride_id}` | Get ride details | Yes |
| POST | `/cancel-ride` | Cancel a ride | Yes |
| POST | `/driver/availability` | Toggle online/offline | Yes (Driver) |
| GET | `/driver/rides` | List driver's rides | Yes (Driver) |
| POST | `/driver/accept-ride` | Accept a ride request | Yes (Driver) |
| POST | `/driver/reject-ride` | Reject a ride request | Yes (Driver) |
| POST | `/driver/start-ride` | Start an accepted ride | Yes (Driver) |
| POST | `/driver/complete-ride` | Complete an ongoing ride | Yes (Driver) |
| WS | `/ws?token=<jwt>` | WebSocket for live updates | Yes |
| GET | `/healthz` | Health check | No |

## Running Locally

```bash
# Install dependencies
poetry install

# Start the development server
poetry run fastapi dev app/main.py

# Or with uvicorn
poetry run uvicorn app.main:app --reload --port 8000
```

## Running Tests

```bash
# Run all tests
poetry run pytest tests/ -v

# Run specific test file
poetry run pytest tests/test_auth.py -v
poetry run pytest tests/test_rides.py -v
poetry run pytest tests/test_drivers.py -v
```

## Test Coverage (53 tests)

- **Authentication**: Registration, login, JWT validation, duplicate handling, input validation
- **Ride Booking**: Creation, driver assignment, cancellation, status transitions
- **Driver Operations**: Availability toggle, ride acceptance/rejection/completion, authorization
- **Fare Calculation**: Correct computation, edge cases (zero/negative distance)
- **Haversine Distance**: Same point, known distances, symmetry
- **API Responses**: Response structure validation, error handling, invalid inputs
