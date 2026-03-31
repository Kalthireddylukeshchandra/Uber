"""
Ride Booking Application - Main entry point.
FastAPI application with JWT auth, ride booking, driver management, and WebSocket support.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import create_tables
from app.api import auth, rides, drivers, websocket

app = FastAPI(
    title="Ride Booking API",
    description="Backend API for a ride booking application (Uber/Ola Lite)",
    version="1.0.0",
)

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Include API routers
app.include_router(auth.router)
app.include_router(rides.router)
app.include_router(drivers.router)
app.include_router(websocket.router)

# Create database tables on startup
create_tables()


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
