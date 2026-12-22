from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from business_logic.criteria_repository_interface import CriteriaRepositoryInterface
from models.audit_log import AuditLog
from models.criteria import Criteria
from models.place_score import PlaceScore


class SQLAlchemyCriteriaRepository(CriteriaRepositoryInterface):
    """Implementasi CRUD kriteria menggunakan SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def _add_audit(self, actor_id: int | None, activity: str, description: str) -> None:
        self.db.add(AuditLog(
            user_id=actor_id,
            activity=activity,
            description=description,
        ))

    def create(self, data: dict, actor_id: int | None = None) -> Criteria:
        criterion = Criteria(**data)
        try:
            self.db.add(criterion)
            self.db.flush()
            self._add_audit(
                actor_id,
                "CRITERIA_CREATED",
                f"Admin menambahkan kriteria {criterion.name}",
            )
            self.db.commit()
            self.db.refresh(criterion)
            return criterion
        except Exception:
            self.db.rollback()
            raise

    def get_all(self) -> list[Criteria]:
        return self.db.query(Criteria).order_by(Criteria.id).all()

    def update(
        self,
        criterion_id: int,
        data: dict,
        actor_id: int | None = None,
    ) -> Criteria | None:
        criterion = self.db.query(Criteria).filter(
            Criteria.id == criterion_id
        ).first()
        if criterion is None:
            return None

        try:
            for key, value in data.items():
                setattr(criterion, key, value)
            self._add_audit(
                actor_id,
                "CRITERIA_UPDATED",
                f"Admin mengubah kriteria {criterion.name}",
            )
            self.db.commit()
            self.db.refresh(criterion)
            return criterion
        except Exception:
            self.db.rollback()
            raise

    def delete(self, criterion_id: int, actor_id: int | None = None) -> bool:
        criterion = self.db.query(Criteria).filter(
            Criteria.id == criterion_id
        ).first()
        if criterion is None:
            return False

        if self.db.query(PlaceScore).filter(
            PlaceScore.criteria_id == criterion_id
        ).first():
            raise ValueError("Kriteria yang sudah memiliki skor tidak dapat dihapus")

        try:
            self._add_audit(
                actor_id,
                "CRITERIA_DELETED",
                f"Admin menghapus kriteria {criterion.name}",
            )
            self.db.delete(criterion)
            self.db.commit()
            return True
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Kriteria masih digunakan oleh data lain")
        except Exception:
            self.db.rollback()
            raise
