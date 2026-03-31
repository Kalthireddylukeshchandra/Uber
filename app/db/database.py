"""
Database configuration and session management.
Uses SQLite for local development and testing, easily switchable to PostgreSQL.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Database URL - defaults to SQLite for local dev; use DATABASE_URL env var for PostgreSQL
# When deployed with persistent volume, use /data/app.db for data persistence
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ride_booking.db")
if os.path.isdir("/data"):
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:////data/app.db")

# For SQLite, we need connect_args to allow multi-threaded access
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=False,
    )
else:
    engine = create_engine(DATABASE_URL, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Dependency injection for database sessions.
    Yields a database session and ensures it is closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all database tables from SQLAlchemy models."""
    Base.metadata.create_all(bind=engine)
