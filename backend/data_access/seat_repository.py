from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from business_logic.seat_repository_interface import SeatRepositoryInterface
from models.audit_log import AuditLog
from models.seat import Seat
from models.study_checkin import StudyCheckin
from models.study_place import StudyPlace


class SQLAlchemySeatRepository(SeatRepositoryInterface):
    """Implementasi repository kursi menggunakan SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def get_active_place(self, place_id: int):
        return self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id,
            StudyPlace.is_active.is_(True),
        ).with_for_update().first()

    def get_place(self, place_id: int):
        return self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id
        ).with_for_update().first()

    def get_seat_by_number(self, place_id: int, seat_number: str, exclude_id: int | None = None):
        query = self.db.query(Seat).filter(
            Seat.place_id == place_id,
            Seat.seat_number == seat_number,
        )
        if exclude_id is not None:
            query = query.filter(Seat.id != exclude_id)
        return query.first()

    def get_seat_by_id(self, seat_id: int, lock: bool = False):
        query = self.db.query(Seat).filter(Seat.id == seat_id)
        if lock:
            query = query.with_for_update()
        return query.first()

    def get_seats_by_place(self, place_id: int):
        return self.db.query(Seat).filter(Seat.place_id == place_id).all()

    def count_seats(self, place_id: int) -> int:
        return self.db.query(Seat).filter(Seat.place_id == place_id).count()

    def has_checkin_history(self, seat_id: int) -> bool:
        return self.db.query(StudyCheckin.id).filter(
            StudyCheckin.seat_id == seat_id
        ).first() is not None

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

    def flush(self) -> None:
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, entity) -> None:
        self.db.refresh(entity)

    def rollback(self) -> None:
        self.db.rollback()
