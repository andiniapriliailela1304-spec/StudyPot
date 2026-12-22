from sqlalchemy.orm import Session

from business_logic.score_repository_interface import ScoreRepositoryInterface
from models.audit_log import AuditLog
from models.criteria import Criteria
from models.place_score import PlaceScore
from models.study_place import StudyPlace


class SQLAlchemyScoreRepository(ScoreRepositoryInterface):
    """Implementasi repository penilaian menggunakan SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def get_place(self, place_id: int):
        return self.db.query(StudyPlace).filter(StudyPlace.id == place_id).first()

    def get_criteria(self, criteria_id: int):
        return self.db.query(Criteria).filter(Criteria.id == criteria_id).first()

    def get_score(self, place_id: int, criteria_id: int):
        return self.db.query(PlaceScore).filter(
            PlaceScore.place_id == place_id,
            PlaceScore.criteria_id == criteria_id,
        ).with_for_update().first()

    def get_score_by_id(self, score_id: int):
        return self.db.query(PlaceScore).filter(
            PlaceScore.id == score_id
        ).with_for_update().first()

    def get_scores_for_place(self, place_id: int):
        return self.db.query(PlaceScore).filter(
            PlaceScore.place_id == place_id
        ).all()

    def add(self, entity) -> None:
        self.db.add(entity)

    def delete(self, entity) -> None:
        self.db.delete(entity)

    def add_audit(self, actor_id: int | None, activity: str, description: str) -> None:
        self.db.add(AuditLog(
            user_id=actor_id,
            activity=activity,
            description=description,
        ))

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, entity) -> None:
        self.db.refresh(entity)

    def rollback(self) -> None:
        self.db.rollback()
