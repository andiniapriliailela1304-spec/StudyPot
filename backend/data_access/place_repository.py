from sqlalchemy.orm import Session

from business_logic.place_repository_interface import PlaceRepositoryInterface
from models.audit_log import AuditLog
from models.study_place import StudyPlace


class SQLAlchemyPlaceRepository(PlaceRepositoryInterface):
    """Implementasi repository tempat belajar menggunakan SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def _add_audit(self, actor_id: int | None, activity: str, description: str):
        self.db.add(
            AuditLog(
                user_id=actor_id,
                activity=activity,
                description=description,
            )
        )

    def create(self, place_data: dict, actor_id: int | None = None):
        place = StudyPlace(**place_data)
        try:
            self.db.add(place)
            self.db.flush()
            self._add_audit(
                actor_id,
                "PLACE_CREATED",
                f"Admin menambahkan tempat belajar {place.name}",
            )
            self.db.commit()
            self.db.refresh(place)
            return place
        except Exception:
            self.db.rollback()
            raise

    def get_all_active(self):
        return self.db.query(StudyPlace).filter(
            StudyPlace.is_active.is_(True)
        ).all()

    def get_all(self):
        return self.db.query(StudyPlace).order_by(StudyPlace.id).all()

    def get_active_by_id(self, place_id: int):
        return self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id,
            StudyPlace.is_active.is_(True),
        ).first()

    def update(
        self,
        place_id: int,
        place_data: dict,
        actor_id: int | None = None,
    ):
        place = self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id
        ).first()
        if place is None:
            return None

        try:
            for key, value in place_data.items():
                setattr(place, key, value)
            self._add_audit(
                actor_id,
                "PLACE_UPDATED",
                f"Admin mengubah tempat belajar {place.name}",
            )
            self.db.commit()
            self.db.refresh(place)
            return place
        except Exception:
            self.db.rollback()
            raise

    def deactivate(self, place_id: int, actor_id: int | None = None):
        place = self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id
        ).first()
        if place is None:
            return None

        try:
            place.is_active = False
            self._add_audit(
                actor_id,
                "PLACE_DEACTIVATED",
                f"Admin menonaktifkan tempat belajar {place.name}",
            )
            self.db.commit()
            self.db.refresh(place)
            return place
        except Exception:
            self.db.rollback()
            raise
