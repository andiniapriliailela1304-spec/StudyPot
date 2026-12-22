from sqlalchemy.orm import Session
from models.study_place import StudyPlace
from models.criteria import Criteria
from models.place_score import PlaceScore
from business_logic.audit_service import create_audit_log


def create_or_update_score(
    db: Session,
    place_id: int,
    criteria_id: int,
    score: float,
    actor_id: int | None = None,
):
    # Pastikan tempat belajar tersedia
    place = db.query(StudyPlace).filter(
        StudyPlace.id == place_id
    ).first()

    if not place:
        raise ValueError("Tempat belajar tidak ditemukan")

    # Pastikan kriteria tersedia
    criterion = db.query(Criteria).filter(
        Criteria.id == criteria_id
    ).first()

    if not criterion:
        raise ValueError("Kriteria tidak ditemukan")

    # Cari nilai sebelumnya
    existing_score = db.query(PlaceScore).filter(
        PlaceScore.place_id == place_id,
        PlaceScore.criteria_id == criteria_id
    ).first()

    try:
        if existing_score:
            existing_score.score = score
            result = existing_score
            activity = "SCORE_UPDATED"
        else:
            result = PlaceScore(
                place_id=place_id,
                criteria_id=criteria_id,
                score=score
            )
            db.add(result)
            activity = "SCORE_CREATED"

        create_audit_log(
            db, actor_id, activity,
            f"Admin menetapkan skor kriteria {criterion.name} "
            f"untuk tempat {place.name}",
        )
        db.commit()
        db.refresh(result)
        return result
    except Exception:
        db.rollback()
        raise


def get_place_scores(db: Session, place_id: int):
    return db.query(PlaceScore).filter(
        PlaceScore.place_id == place_id
    ).all()


def delete_place_score(
    db: Session,
    score_id: int,
    actor_id: int | None = None,
) -> bool:
    score = db.query(PlaceScore).filter(
        PlaceScore.id == score_id
    ).first()
    if score is None:
        return False
    try:
        create_audit_log(
            db, actor_id, "SCORE_DELETED",
            f"Admin menghapus skor ID {score_id}",
        )
        db.delete(score)
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
