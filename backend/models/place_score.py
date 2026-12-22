from sqlalchemy import (
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from data_access.database import Base


class PlaceScore(Base):
    __tablename__ = "place_scores"
    __table_args__ = (
        UniqueConstraint(
            "place_id",
            "criteria_id",
            name="uq_place_scores_place_criteria",
        ),
        CheckConstraint("score >= 1 AND score <= 5", name="ck_place_scores_range"),
    )

    id = Column(Integer, primary_key=True, index=True)
    place_id = Column(Integer, ForeignKey("study_places.id"), nullable=False)
    criteria_id = Column(Integer, ForeignKey("criteria.id"), nullable=False)
    score = Column(Float, nullable=False)
