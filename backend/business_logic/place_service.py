from sqlalchemy.orm import Session
from models.study_place import StudyPlace
from business_logic.audit_service import create_audit_log


def create_place(db: Session, place_data: dict, actor_id: int | None = None):
    new_place = StudyPlace(**place_data)
    try:
        db.add(new_place)
        db.flush()
        create_audit_log(
            db, actor_id, "PLACE_CREATED",
            f"Admin menambahkan tempat belajar {new_place.name}",
        )
        db.commit()
        db.refresh(new_place)
        return new_place
    except Exception:
        db.rollback()
        raise


def get_all_places(db: Session):
    return db.query(StudyPlace).filter(
        StudyPlace.is_active == True
    ).all()


def get_all_places_for_admin(db: Session):
    return db.query(StudyPlace).order_by(StudyPlace.id).all()


def get_place_by_id(db: Session, place_id: int):
    return db.query(StudyPlace).filter(
        StudyPlace.id == place_id,
        StudyPlace.is_active == True
    ).first()


def update_place(
    db: Session,
    place_id: int,
    place_data: dict,
    actor_id: int | None = None,
):
    place = db.query(StudyPlace).filter(
        StudyPlace.id == place_id
    ).first()

    if not place:
        return None

    for key, value in place_data.items():
        setattr(place, key, value)

    try:
        create_audit_log(
            db, actor_id, "PLACE_UPDATED",
            f"Admin mengubah tempat belajar {place.name}",
        )
        db.commit()
        db.refresh(place)
        return place
    except Exception:
        db.rollback()
        raise


def delete_place(db: Session, place_id: int, actor_id: int | None = None):
    place = db.query(StudyPlace).filter(
        StudyPlace.id == place_id
    ).first()

    if not place:
        return None

    # Soft delete: tempat dinonaktifkan, bukan dihapus permanen
    try:
        place.is_active = False
        create_audit_log(
            db, actor_id, "PLACE_DEACTIVATED",
            f"Admin menonaktifkan tempat belajar {place.name}",
        )
        db.commit()
        return place
    except Exception:
        db.rollback()
        raise
