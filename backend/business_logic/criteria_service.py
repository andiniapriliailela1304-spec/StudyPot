from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.criteria import Criteria
from models.place_score import PlaceScore
from business_logic.audit_service import create_audit_log


def create_criterion(
    db: Session,
    data: dict,
    actor_id: int | None = None,
) -> Criteria:
    criterion = Criteria(**data)
    db.add(criterion)
    try:
        db.flush()
        create_audit_log(
            db, actor_id, "CRITERIA_CREATED",
            f"Admin menambahkan kriteria {criterion.name}",
        )
        db.commit()
        db.refresh(criterion)
        return criterion
    except Exception:
        db.rollback()
        raise


def get_criteria(db: Session) -> list[Criteria]:
    return db.query(Criteria).order_by(Criteria.id).all()


def update_criterion(
    db: Session,
    criterion_id: int,
    data: dict,
    actor_id: int | None = None,
) -> Criteria | None:
    criterion = db.query(Criteria).filter(
        Criteria.id == criterion_id
    ).first()
    if criterion is None:
        return None

    for key, value in data.items():
        setattr(criterion, key, value)
    try:
        create_audit_log(
            db, actor_id, "CRITERIA_UPDATED",
            f"Admin mengubah kriteria {criterion.name}",
        )
        db.commit()
        db.refresh(criterion)
        return criterion
    except Exception:
        db.rollback()
        raise


def delete_criterion(
    db: Session,
    criterion_id: int,
    actor_id: int | None = None,
) -> bool:
    criterion = db.query(Criteria).filter(
        Criteria.id == criterion_id
    ).first()
    if criterion is None:
        return False
    if db.query(PlaceScore).filter(
        PlaceScore.criteria_id == criterion_id
    ).first():
        raise ValueError("Kriteria yang sudah memiliki skor tidak dapat dihapus")

    try:
        create_audit_log(
            db, actor_id, "CRITERIA_DELETED",
            f"Admin menghapus kriteria {criterion.name}",
        )
        db.delete(criterion)
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        raise ValueError("Kriteria masih digunakan oleh data lain")
    except Exception:
        db.rollback()
        raise
