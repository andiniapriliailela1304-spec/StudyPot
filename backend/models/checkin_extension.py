from sqlalchemy import CheckConstraint, Column, Integer, ForeignKey, DateTime
from sqlalchemy.sql import func
from data_access.database import Base


class CheckinExtension(Base):
    __tablename__ = "checkin_extensions"
    __table_args__ = (
        CheckConstraint("new_expiry > old_expiry", name="ck_extension_expiry_order"),
    )

    id = Column(Integer, primary_key=True, index=True)
    checkin_id = Column(Integer, ForeignKey("study_checkins.id"), nullable=False)
    old_expiry = Column(DateTime(timezone=True), nullable=False)
    new_expiry = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
