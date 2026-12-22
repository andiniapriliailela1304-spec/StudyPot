from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    DateTime,
    UniqueConstraint,
)
from sqlalchemy.sql import func
from data_access.database import Base


class Seat(Base):
    __tablename__ = "seats"
    __table_args__ = (
        UniqueConstraint("place_id", "seat_number", name="uq_seats_place_number"),
        CheckConstraint(
            "status IN ('available', 'occupied')",
            name="ck_seats_status",
        ),
        Index("ix_seats_place_status", "place_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(Integer, ForeignKey("study_places.id"), nullable=False)
    seat_number = Column(String(20), nullable=False)
    qr_token = Column(String(255), unique=True, nullable=False)
    status = Column(String(20), default="available", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
