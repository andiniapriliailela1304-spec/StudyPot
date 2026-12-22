import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import models
from ai_evaluator.evaluator import IAIEvaluator, MockAIEvaluator
from ai_evaluator.schemas import GradingSummary, PlaceEvaluation
from business_logic.evaluation_service import evaluate_place
from data_access.database import Base
from data_access.saw_repository import SQLAlchemySAWRepository
from models.criteria import Criteria
from models.place_score import PlaceScore
from models.study_place import StudyPlace


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def add_evaluable_place(db: Session) -> StudyPlace:
    place = StudyPlace(
        name="Perpustakaan Uji",
        address="Samata, Gowa",
        category="Library",
        verification_status="verified",
        is_active=True,
    )
    criteria = Criteria(name="Kenyamanan", weight=1.0, type="benefit")
    db.add_all([place, criteria])
    db.flush()
    db.add(PlaceScore(place_id=place.id, criteria_id=criteria.id, score=5))
    db.commit()
    db.refresh(place)
    return place


def test_grading_summary_accepts_valid_structured_output():
    result = GradingSummary(
        grade="A",
        similarity_score=0.95,
        notes="Tempat sesuai dengan kriteria.",
    )

    assert result.grade == "A"
    assert result.similarity_score == 0.95


@pytest.mark.parametrize(
    "payload",
    [
        {"grade": "E", "similarity_score": 0.8, "notes": "Invalid grade"},
        {"grade": "A", "similarity_score": 1.2, "notes": "Score too high"},
        {"grade": "B", "similarity_score": -0.1, "notes": "Score too low"},
    ],
)
def test_grading_summary_rejects_invalid_output(payload):
    with pytest.raises(ValidationError):
        GradingSummary.model_validate(payload)


def test_mock_ai_evaluator_returns_validated_place_evaluation(db: Session):
    place = add_evaluable_place(db)
    criteria = [{
        "name": "Kenyamanan",
        "type": "benefit",
        "weight": 1.0,
        "score": 5.0,
        "normalized_score": 1.0,
        "contribution": 1.0,
    }]

    result = MockAIEvaluator().evaluate(place, criteria)

    assert isinstance(result, PlaceEvaluation)
    assert result.evaluator == "mock"
    assert result.grading.grade == "A"
    assert 0.0 <= result.grading.similarity_score <= 1.0


def test_ai_evaluator_interface_is_abstract():
    with pytest.raises(TypeError):
        IAIEvaluator()


def test_evaluation_service_accepts_replacement_evaluator(db: Session):
    place = add_evaluable_place(db)

    class CustomEvaluator(IAIEvaluator):
        def evaluate(self, place, criteria):
            return PlaceEvaluation(
                place_id=place.id,
                place_name=place.name,
                preference_score=0.75,
                summary="Hasil evaluator pengganti.",
                criteria=criteria,
                evaluator="custom-test",
                evaluated_at="2026-01-01T00:00:00Z",
                grading=GradingSummary(
                    grade="B",
                    similarity_score=0.75,
                    notes="Hasil simulasi evaluator pengganti.",
                ),
            )

    result = evaluate_place(
        SQLAlchemySAWRepository(db),
        place.id,
        evaluator=CustomEvaluator(),
    )

    assert result is not None
    assert result.evaluator == "custom-test"
    assert result.preference_score == 0.75
    assert result.grading.grade == "B"
