from sqlalchemy import CheckConstraint, Column, Float, Integer, String
from data_access.database import Base


class Criteria(Base):
    __tablename__ = "criteria"
    __table_args__ = (
        CheckConstraint("weight > 0 AND weight <= 1", name="ck_criteria_weight"),
        CheckConstraint("type IN ('benefit', 'cost')", name="ck_criteria_type"),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    weight = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)
