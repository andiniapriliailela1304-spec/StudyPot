from sqlalchemy.orm import Session

from business_logic.saw_repository_interface import SAWRepositoryInterface
from models.criteria import Criteria
from models.place_score import PlaceScore
from models.study_place import StudyPlace


class SQLAlchemySAWRepository(SAWRepositoryInterface):
    """Pengambilan data SAW melalui SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def get_verified_place(self, place_id: int):
        return self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id,
            StudyPlace.is_active.is_(True),
            StudyPlace.verification_status == "verified",
        ).first()

    def get_active_verified_places(self):
        return self.db.query(StudyPlace).filter(
            StudyPlace.is_active.is_(True),
            StudyPlace.verification_status == "verified",
        ).order_by(StudyPlace.id).all()

    def get_criteria(self):
        return self.db.query(Criteria).order_by(Criteria.id).all()

    def get_scores(self, place_ids: list[int], criteria_ids: list[int]):
        if not place_ids or not criteria_ids:
            return []
        return self.db.query(PlaceScore).filter(
            PlaceScore.place_id.in_(place_ids),
            PlaceScore.criteria_id.in_(criteria_ids),
        ).all()
