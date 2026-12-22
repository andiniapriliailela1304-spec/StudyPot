from datetime import datetime

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CriterionEvaluation(BaseModel):
    name: str
    type: str
    weight: float = Field(ge=0, le=1)
    score: float = Field(gt=0)
    normalized_score: float = Field(ge=0, le=1)
    contribution: float = Field(ge=0, le=1)


class GradingSummary(BaseModel):
    grade: Literal["A", "B", "C", "D"]
    similarity_score: float = Field(ge=0.0, le=1.0)
    notes: str


class PlaceEvaluation(BaseModel):
    place_id: int
    place_name: str
    preference_score: float = Field(ge=0, le=1)
    summary: str
    criteria: list[CriterionEvaluation]
    evaluator: str
    evaluated_at: datetime
    grading: GradingSummary
    is_fallback: bool = False

    model_config = ConfigDict(from_attributes=True)
