from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import models
from data_access.database import Base
from data_access.user_repository import SQLAlchemyUserRepository
from data_access.checkin_repository import SQLAlchemyCheckinRepository
from models.audit_log import AuditLog
from models.checkin_extension import CheckinExtension
from models.seat import Seat
from models.study_checkin import StudyCheckin
from models.study_place import StudyPlace
from models.user import User
from business_logic.user_service import register_user, login_user
from business_logic.checkin_service import create_checkin, extend_checkin
from core.security import decode_access_token
from core.exceptions import ConflictError


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_register_login_and_jwt_flow(db):
    user = register_user(
        SQLAlchemyUserRepository(db),
        name="Test Student",
        email="  STUDENT@example.test ",
        password="StrongPass123",
    )
    assert user.email == "student@example.test"
    assert user.role == "student"
    assert user.password_hash != "StrongPass123"
    assert db.query(AuditLog).filter_by(activity="REGISTER").count() == 1

    result = login_user(SQLAlchemyUserRepository(db), "STUDENT@example.test", "StrongPass123")
    assert result["token_type"] == "bearer"
    assert result["user"].id == user.id
    assert db.query(AuditLog).filter_by(activity="LOGIN").count() == 1

    payload = decode_access_token(result["access_token"])
    assert payload["sub"] == str(user.id)
    assert payload["role"] == "student"
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_register_rejects_duplicate_email(db):
    register_user(SQLAlchemyUserRepository(db), "Test Student", "student@example.test", "StrongPass123")
    with pytest.raises(ValueError, match="Email sudah terdaftar"):
        register_user(SQLAlchemyUserRepository(db), "Another Student", "STUDENT@example.test", "OtherPass123")
    assert db.query(User).count() == 1


def test_login_rejects_wrong_password_and_unknown_email(db):
    register_user(SQLAlchemyUserRepository(db), "Test Student", "student@example.test", "StrongPass123")
    with pytest.raises(ValueError, match="Email atau password salah"):
        login_user(SQLAlchemyUserRepository(db), "student@example.test", "WrongPass123")
    with pytest.raises(ValueError, match="Email atau password salah"):
        login_user(SQLAlchemyUserRepository(db), "unknown@example.test", "StrongPass123")


def test_checkin_starts_with_three_hours_and_extension_adds_three_hours(db):
    user = User(
        name="Student",
        email="student@example.test",
        password_hash="test-hash",
        role="student",
    )
    place = StudyPlace(
        name="Test Library",
        address="Makassar",
        category="Library",
        verification_status="verified",
        is_active=True,
    )
    db.add_all([user, place])
    db.flush()
    seat = Seat(
        place_id=place.id,
        seat_number="A1",
        qr_token="test-qr-token",
        status="available",
    )
    db.add(seat)
    db.commit()

    checkin = create_checkin(SQLAlchemyCheckinRepository(db), user.id, seat.qr_token)
    started_at = checkin.checkin_time
    initial_expiry = checkin.expires_at
    assert abs((initial_expiry - started_at).total_seconds() - 10800) < 5

    first_extension = extend_checkin(SQLAlchemyCheckinRepository(db), user.id)
    first_expiry = first_extension.expires_at
    assert (first_expiry - initial_expiry).total_seconds() == 10800

    second_extension = extend_checkin(SQLAlchemyCheckinRepository(db), user.id)
    second_expiry = second_extension.expires_at
    assert (second_expiry - first_expiry).total_seconds() == 10800
    assert db.query(CheckinExtension).filter_by(checkin_id=checkin.id).count() == 2

    with pytest.raises(ConflictError, match="Batas maksimal"):
        extend_checkin(SQLAlchemyCheckinRepository(db), user.id)
    assert db.query(CheckinExtension).filter_by(checkin_id=checkin.id).count() == 2
