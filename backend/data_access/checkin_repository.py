from datetime import datetime

from sqlalchemy.orm import Session

from business_logic.checkin_repository_interface import CheckinRepositoryInterface
from models.audit_log import AuditLog
from models.checkin_extension import CheckinExtension
from models.seat import Seat
from models.study_checkin import StudyCheckin
from models.study_place import StudyPlace
from models.user import User


class SQLAlchemyCheckinRepository(CheckinRepositoryInterface):
    """Implementasi repository sesi belajar menggunakan SQLAlchemy."""

    def __init__(self, db: Session):
        self.db = db

    def get_student(self, user_id: int):
        return self.db.query(User).filter(
            User.id == user_id
        ).with_for_update().first()

    def get_seat_by_qr(self, qr_token: str):
        return self.db.query(Seat).filter(
            Seat.qr_token == qr_token
        ).with_for_update().first()

    def get_place(self, place_id: int):
        return self.db.query(StudyPlace).filter(
            StudyPlace.id == place_id
        ).with_for_update().first()

    def get_active_for_user(self, user_id: int, now: datetime | None = None):
        query = self.db.query(StudyCheckin).filter(
            StudyCheckin.user_id == user_id,
            StudyCheckin.status == "active",
        )
        if now is not None:
            query = query.filter(StudyCheckin.expires_at > now)
        return query.first()

    def count_extensions(self, checkin_id: int) -> int:
        return self.db.query(CheckinExtension).filter(
            CheckinExtension.checkin_id == checkin_id
        ).count()

    def get_checkin_for_checkout(self, user_id: int):
        return self.db.query(StudyCheckin).filter(
            StudyCheckin.user_id == user_id,
            StudyCheckin.status == "active",
        ).with_for_update().first()

    def get_expired(self, now: datetime):
        return self.db.query(StudyCheckin).filter(
            StudyCheckin.status == "active",
            StudyCheckin.expires_at <= now,
        ).with_for_update().all()

    def get_seat(self, seat_id: int):
        return self.db.query(Seat).filter(
            Seat.id == seat_id
        ).with_for_update().first()

    def add(self, entity) -> None:
        self.db.add(entity)

    def add_audit(self, user_id: int, activity: str, description: str) -> None:
        self.db.add(AuditLog(
            user_id=user_id,
            activity=activity,
            description=description,
        ))

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, entity) -> None:
        self.db.refresh(entity)

    def rollback(self) -> None:
        self.db.rollback()

    def get_history(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(
                StudyCheckin.id,
                StudyCheckin.seat_id,
                StudyCheckin.checkin_time,
                StudyCheckin.expires_at,
                StudyCheckin.checkout_time,
                StudyCheckin.status,
                Seat.seat_number,
                StudyPlace.name.label("place_name"),
            )
            .join(Seat, StudyCheckin.seat_id == Seat.id)
            .join(StudyPlace, Seat.place_id == StudyPlace.id)
            .filter(StudyCheckin.user_id == user_id)
            .order_by(StudyCheckin.checkin_time.desc())
            .all()
        )
        return [
            {
                "id": row.id,
                "seat_id": row.seat_id,
                "seat_number": row.seat_number,
                "place_name": row.place_name,
                "checkin_time": row.checkin_time,
                "expires_at": row.expires_at,
                "checkout_time": row.checkout_time,
                "status": row.status,
            }
            for row in rows
        ]
