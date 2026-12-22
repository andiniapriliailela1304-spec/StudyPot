from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.sql import func
from data_access.database import Base


class StudyCheckin(Base):
    __tablename__ = "study_checkins"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'completed', 'expired')",
            name="ck_study_checkins_status",
        ),
        Index(
            "uq_study_checkins_active_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
            sqlite_where=text("status = 'active'"),
        ),
        Index(
            "uq_study_checkins_active_seat",
            "seat_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
            sqlite_where=text("status = 'active'"),
        ),
        Index("ix_study_checkins_status_expiry", "status", "expires_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    seat_id = Column(Integer, ForeignKey("seats.id"), nullable=False)
    checkin_time = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    checkout_time = Column(DateTime(timezone=True))
    status = Column(String(20), default="active", nullable=False)
