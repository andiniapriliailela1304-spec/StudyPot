from business_logic.score_repository_interface import ScoreRepositoryInterface
from models.place_score import PlaceScore


def create_or_update_score(
    repository: ScoreRepositoryInterface,
    place_id: int,
    criteria_id: int,
    score: float,
    actor_id: int | None = None,
):
    place = repository.get_place(place_id)
    if not place:
        raise ValueError("Tempat belajar tidak ditemukan")

    criterion = repository.get_criteria(criteria_id)
    if not criterion:
        raise ValueError("Kriteria tidak ditemukan")

    existing_score = repository.get_score(place_id, criteria_id)
    try:
        if existing_score:
            existing_score.score = score
            result = existing_score
            activity = "SCORE_UPDATED"
        else:
            result = PlaceScore(
                place_id=place_id,
                criteria_id=criteria_id,
                score=score,
            )
            repository.add(result)
            activity = "SCORE_CREATED"

        repository.add_audit(
            actor_id,
            activity,
            f"Admin menetapkan skor kriteria {criterion.name} untuk tempat {place.name}",
        )
        repository.commit()
        repository.refresh(result)
        return result
    except Exception:
        repository.rollback()
        raise


def get_place_scores(repository: ScoreRepositoryInterface, place_id: int):
    return repository.get_scores_for_place(place_id)


def delete_place_score(
    repository: ScoreRepositoryInterface,
    score_id: int,
    actor_id: int | None = None,
) -> bool:
    score = repository.get_score_by_id(score_id)
    if score is None:
        return False
    try:
        repository.add_audit(
            actor_id, "SCORE_DELETED",
            f"Admin menghapus skor ID {score_id}",
        )
        repository.delete(score)
        repository.commit()
        return True
    except Exception:
        repository.rollback()
        raise
