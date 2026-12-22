from sqlalchemy.orm import Session

from ai_evaluator.evaluator import IAIEvaluator, LocalFallbackEvaluator, MockAIEvaluator
from ai_evaluator.schemas import PlaceEvaluation
from business_logic.saw_service import calculate_saw_details
from models.study_place import StudyPlace
from retry_fallback.service import execute_with_fallback


def evaluate_place(db: Session, place_id: int,
    evaluator: IAIEvaluator | None = None,
    fallback: IAIEvaluator | None = None,
) -> PlaceEvaluation | None:
    place = db.query(StudyPlace).filter(
        StudyPlace.id == place_id,
        StudyPlace.is_active.is_(True),
        StudyPlace.verification_status == "verified",
    ).first()
    if place is None:
        return None

    details = next(
        (
            item for item in calculate_saw_details(db)
            if item["place_id"] == place_id
        ),
        None,
    )
    if details is None:
        return None

    evaluator = evaluator or MockAIEvaluator()
    fallback = fallback or LocalFallbackEvaluator()
    return execute_with_fallback(
        primary=lambda: PlaceEvaluation.model_validate(
            evaluator.evaluate(place, details["criteria"]).model_dump()
        ),
        fallback=lambda: fallback.evaluate(place, details["criteria"]),
        operation="place_evaluation",
        max_retries=3,
    )
