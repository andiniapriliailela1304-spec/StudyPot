from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from .schemas import CriterionEvaluation, GradingSummary, PlaceEvaluation


class IAIEvaluator(ABC):
    @abstractmethod
    def evaluate(
        self,
        place: Any,
        criteria: list[dict[str, Any]],
    ) -> PlaceEvaluation:
        raise NotImplementedError


class MockAIEvaluator(IAIEvaluator):
    def evaluate(
        self,
        place: Any,
        criteria: list[dict[str, Any]],
    ) -> PlaceEvaluation:
        preference_score = sum(
            item["normalized_score"] * item["weight"]
            for item in criteria
        )
        rounded_score = round(preference_score, 4)

        return PlaceEvaluation(
            place_id=place.id,
            place_name=place.name,
            preference_score=rounded_score,
            summary=(
                f"Nilai preferensi SAW berdasarkan data kriteria yang tersedia: "
                f"{rounded_score:.4f}."
            ),
            criteria=[
                CriterionEvaluation(**item)
                for item in criteria
            ],
            evaluator="mock",
            grading=GradingSummary(
                grade="A" if rounded_score >= 0.85 else "B" if rounded_score >= 0.7
                else "C" if rounded_score >= 0.55 else "D",
                similarity_score=rounded_score,
                notes="Kemiripan terhadap tempat belajar ideal (skor SAW 1.0).",
            ),
            evaluated_at=datetime.now(timezone.utc),
        )


class LocalFallbackEvaluator(IAIEvaluator):
    """Cadangan lokal; hasilnya selalu diberi penanda fallback."""

    def evaluate(self, place: Any, criteria: list[dict[str, Any]]) -> PlaceEvaluation:
        result = MockAIEvaluator().evaluate(place, criteria)
        return result.model_copy(update={
            "evaluator": "local-fallback",
            "is_fallback": True,
            "summary": "[Layanan cadangan] " + result.summary,
        })
