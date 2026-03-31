"""
Payment model (optional) - tracks payment information for rides.
"""

import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Enum, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.database import Base


class PaymentStatus(str, enum.Enum):
    """Enum for payment statuses."""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethod(str, enum.Enum):
    """Enum for payment methods."""
    CASH = "cash"
    CARD = "card"
    WALLET = "wallet"


class Payment(Base):
    """
    Payment table - stores payment details for completed rides.
    One-to-one relationship with Ride.
    """
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    ride_id = Column(Integer, ForeignKey("rides.id"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    payment_method = Column(Enum(PaymentMethod), default=PaymentMethod.CASH, nullable=False)
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    transaction_id = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    ride = relationship("Ride", back_populates="payment")
