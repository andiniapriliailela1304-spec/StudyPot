from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import models
from business_logic import checkin_service
from business_logic.audit_service import get_request_log_summary
from business_logic.audit_reporting import (
    ActivitySummaryReportGenerator,
    ActivityCountReportGenerator,
    ActivityTimelineReportGenerator,
    AuditReportService,
    IAuditReportGenerator,
)
from business_logic.checkin_service import (
    checkout_checkin,
    create_checkin,
    expire_checkins,
    extend_checkin,
)
from business_logic.evaluation_service import evaluate_place
from business_logic.place_service import get_all_places_for_admin
from business_logic.saw_service import calculate_saw, calculate_saw_details
from business_logic import seat_service
from business_logic.seat_service import create_seat, delete_seat
from business_logic.log_tracker import LogEntry
from data_access.audit_repository import SQLAlchemyAuditRepository
from data_access.checkin_repository import SQLAlchemyCheckinRepository
from data_access.seat_repository import SQLAlchemySeatRepository
from data_access.saw_repository import SQLAlchemySAWRepository
from data_access.place_repository import SQLAlchemyPlaceRepository
from data_access.database import Base
from models.audit_log import AuditLog
from models.checkin_extension import CheckinExtension
from models.criteria import Criteria
from models.place_score import PlaceScore
from models.seat import Seat
from models.study_checkin import StudyCheckin
from models.study_place import StudyPlace
from models.user import User
from retry_fallback.service import execute_with_fallback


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


def add_user_and_place(db: Session) -> tuple[User, StudyPlace]:
    user = User(name="Student", email="student@example.test", password_hash="hash")
    place = StudyPlace(
        name="Study Place",
        address="Makassar",
        category="Library",
        verification_status="verified",
        is_active=True,
    )
    db.add_all([user, place])
    db.flush()
    return user, place


def test_checkin_is_atomic_and_rejects_second_active_session(db: Session):
    user, place = add_user_and_place(db)
    first = Seat(
        place_id=place.id,
        seat_number="A1",
        qr_token="token-1",
        status="available",
    )
    second = Seat(
        place_id=place.id,
        seat_number="A2",
        qr_token="token-2",
        status="available",
    )
    db.add_all([first, second])
    db.commit()

    checkin = create_checkin(SQLAlchemyCheckinRepository(db), user.id, first.qr_token)
    with pytest.raises(ValueError, match="sesi belajar aktif"):
        create_checkin(SQLAlchemyCheckinRepository(db), user.id, second.qr_token)

    assert checkin.status == "active"
    assert db.query(StudyCheckin).count() == 1
    assert db.query(Seat).filter_by(id=first.id).one().status == "occupied"
    assert db.query(Seat).filter_by(id=second.id).one().status == "available"
    assert db.query(AuditLog).filter_by(activity="CHECKIN").count() == 1


def test_expiry_releases_seat_and_audits_in_same_transaction(db: Session):
    user, place = add_user_and_place(db)
    seat = Seat(
        place_id=place.id,
        seat_number="A1",
        qr_token="token-expire",
        status="available",
    )
    db.add(seat)
    db.commit()
    checkin = create_checkin(SQLAlchemyCheckinRepository(db), user.id, seat.qr_token)
    checkin.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()

    assert expire_checkins(SQLAlchemyCheckinRepository(db)) == 1
    assert db.query(StudyCheckin).one().status == "expired"
    assert db.query(Seat).one().status == "available"
    assert db.query(AuditLog).filter_by(activity="EXPIRED").count() == 1


@pytest.mark.parametrize("operation", ["checkin", "checkout", "extend", "expire"])
def test_session_and_audit_changes_rollback_together(
    db: Session,
    monkeypatch,
    operation: str,
):
    user, place = add_user_and_place(db)
    seat = Seat(
        place_id=place.id,
        seat_number="A1",
        qr_token=f"token-{operation}",
        status="available",
    )
    db.add(seat)
    db.commit()
    checkin = None
    if operation != "checkin":
        checkin = create_checkin(SQLAlchemyCheckinRepository(db), user.id, seat.qr_token)
        if operation == "expire":
            checkin.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.commit()

    def fail_audit(*_args, **_kwargs):
        raise RuntimeError("audit store unavailable")

    monkeypatch.setattr(SQLAlchemyCheckinRepository, "add_audit", lambda self, *args, **kwargs: fail_audit())
    with pytest.raises(RuntimeError, match="audit store unavailable"):
        if operation == "checkin":
            create_checkin(SQLAlchemyCheckinRepository(db), user.id, seat.qr_token)
        elif operation == "checkout":
            checkout_checkin(SQLAlchemyCheckinRepository(db), user.id)
        elif operation == "extend":
            extend_checkin(SQLAlchemyCheckinRepository(db), user.id)
        else:
            expire_checkins(SQLAlchemyCheckinRepository(db))

    persisted_seat = db.query(Seat).filter_by(id=seat.id).one()
    if operation == "checkin":
        assert db.query(StudyCheckin).count() == 0
        assert persisted_seat.status == "available"
    else:
        persisted_checkin = db.query(StudyCheckin).filter_by(id=checkin.id).one()
        assert persisted_checkin.status == "active"
        assert persisted_seat.status == "occupied"
        assert db.query(AuditLog).filter_by(activity="CHECKIN").count() == 1
        assert db.query(AuditLog).filter(
            AuditLog.activity.in_(["CHECKOUT", "EXTEND", "EXPIRED"])
        ).count() == 0
        assert db.query(CheckinExtension).count() == 0


def test_seat_crud_recalculates_registered_seat_count(db: Session, monkeypatch):
    user, place = add_user_and_place(db)
    db.commit()
    monkeypatch.setattr(
        seat_service,
        "generate_seat_qr",
        lambda qr_token, seat_id: f"seat_{seat_id}.png",
    )

    seat = create_seat(SQLAlchemySeatRepository(db), place.id, "B1", actor_id=user.id)
    assert db.query(StudyPlace).filter_by(id=place.id).one().total_seats == 1
    assert delete_seat(SQLAlchemySeatRepository(db), seat.id, actor_id=user.id)
    assert db.query(StudyPlace).filter_by(id=place.id).one().total_seats == 0
    assert db.query(AuditLog).filter(
        AuditLog.activity.in_(["SEAT_CREATED", "SEAT_DELETED"])
    ).count() == 2


def test_saw_normalizes_benefit_and_cost_and_sorts_descending(db: Session):
    places = [
        StudyPlace(
            name="Place A",
            address="A",
            category="Cafe",
            verification_status="verified",
            is_active=True,
        ),
        StudyPlace(
            name="Place B",
            address="B",
            category="Library",
            verification_status="verified",
            is_active=True,
        ),
    ]
    criteria = [
        Criteria(name="Kenyamanan", weight=0.25, type="benefit"),
        Criteria(name="Tingkat Kebisingan", weight=0.20, type="benefit"),
        Criteria(name="Kualitas WiFi", weight=0.20, type="benefit"),
        Criteria(name="Harga", weight=0.20, type="cost"),
        Criteria(name="Fasilitas", weight=0.15, type="benefit"),
    ]
    db.add_all(places + criteria)
    db.flush()
    db.add_all([
        PlaceScore(place_id=places[0].id, criteria_id=criteria[0].id, score=5),
        PlaceScore(place_id=places[0].id, criteria_id=criteria[1].id, score=2),
        PlaceScore(place_id=places[0].id, criteria_id=criteria[2].id, score=4),
        PlaceScore(place_id=places[0].id, criteria_id=criteria[3].id, score=5),
        PlaceScore(place_id=places[0].id, criteria_id=criteria[4].id, score=4),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[0].id, score=3),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[1].id, score=5),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[2].id, score=3),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[3].id, score=1),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[4].id, score=2),
    ])
    db.commit()

    results = calculate_saw(SQLAlchemySAWRepository(db))

    assert [item["name"] for item in results] == ["Place B", "Place A"]
    assert results[0]["score"] == 0.775
    assert results[1]["score"] == 0.72
    evaluation = evaluate_place(SQLAlchemySAWRepository(db), places[1].id)
    assert evaluation is not None
    assert evaluation.evaluator == "mock"
    assert evaluation.preference_score == 0.775


def test_saw_uses_admin_configured_criteria(db: Session):
    places = [
        StudyPlace(
            name="Place A",
            address="A",
            category="Cafe",
            verification_status="verified",
            is_active=True,
        ),
        StudyPlace(
            name="Place B",
            address="B",
            category="Library",
            verification_status="verified",
            is_active=True,
        ),
    ]
    criteria = [
        Criteria(name="Kualitas ruang", weight=0.6, type="benefit"),
        Criteria(name="Biaya", weight=0.4, type="cost"),
    ]
    db.add_all(places + criteria)
    db.flush()
    db.add_all([
        PlaceScore(place_id=places[0].id, criteria_id=criteria[0].id, score=5),
        PlaceScore(place_id=places[0].id, criteria_id=criteria[1].id, score=1),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[0].id, score=2),
        PlaceScore(place_id=places[1].id, criteria_id=criteria[1].id, score=2),
    ])
    db.commit()

    results = calculate_saw_details(SQLAlchemySAWRepository(db))

    assert [item["name"] for item in results] == ["Place A", "Place B"]
    assert results[0]["score"] == 1.0
    assert results[1]["score"] == 0.44
    assert [item["name"] for item in results[0]["criteria"]] == [
        "Kualitas ruang",
        "Biaya",
    ]


def test_admin_place_listing_includes_inactive_places(db: Session):
    active = StudyPlace(
        name="Active Place",
        address="A",
        category="Library",
        is_active=True,
    )
    inactive = StudyPlace(
        name="Inactive Place",
        address="B",
        category="Cafe",
        is_active=False,
    )
    db.add_all([active, inactive])
    db.commit()

    assert [place.name for place in get_all_places_for_admin(SQLAlchemyPlaceRepository(db))] == [
        "Active Place",
        "Inactive Place",
    ]


def test_retry_uses_three_retries_then_fallback():
    calls = 0
    delays = []

    def failing_primary():
        nonlocal calls
        calls += 1
        raise ConnectionError("temporary failure")

    result = execute_with_fallback(
        primary=failing_primary,
        fallback=lambda: "fallback",
        operation="test",
        sleep=delays.append,
    )

    assert result == "fallback"
    assert calls == 4
    assert delays == [0.25, 0.5, 1.0]
    with pytest.raises(ValueError, match="0 dan 3"):
        execute_with_fallback(
            primary=lambda: "unused",
            fallback=lambda: "unused",
            operation="test",
            max_retries=4,
        )


def test_request_logs_persist_in_audit_table_and_build_summary(db: Session):
    entries = [
        LogEntry("192.0.2.1", "/health", 200),
        LogEntry("192.0.2.1", "/missing", 404),
        LogEntry("192.0.2.2", "/failure", 500),
    ]
    repository = SQLAlchemyAuditRepository(db)

    for entry in entries:
        repository.record_request_log(
            ip_address=entry.ip_address,
            endpoint=entry.endpoint,
            status_code=entry.status_code,
        )
    db.commit()

    summary = get_request_log_summary(repository)

    assert summary["total_requests"] == 3
    assert summary["frequency_by_status"] == {
        "200": 1,
        "404": 1,
        "500": 1,
    }
    assert summary["endpoints_by_status"] == {
        "200": ["/health"],
        "404": ["/missing"],
        "500": ["/failure"],
    }
    assert summary["unique_ips"] == ["192.0.2.1", "192.0.2.2"]
    assert summary["unique_ip_count"] == 2
    assert len(summary["activity_history"]) == 3
    assert db.query(AuditLog).filter_by(activity="HTTP_REQUEST").count() == 3


@pytest.mark.parametrize(
    ("generator", "expected_keys"),
    [
        (ActivitySummaryReportGenerator(), {"activity_counts", "activities_by_user"}),
        (ActivityTimelineReportGenerator(), {"activities"}),
    ],
)
def test_audit_report_generators_share_service_contract(
    db: Session,
    generator: IAuditReportGenerator,
    expected_keys: set[str],
):
    user, _ = add_user_and_place(db)
    db.add_all([
        AuditLog(
            user_id=user.id,
            activity="CHECKIN",
            description="Student checked in",
        ),
        AuditLog(
            user_id=user.id,
            activity="CHECKOUT",
            description="Student checked out",
        ),
    ])
    db.commit()

    service = AuditReportService(
        repository=SQLAlchemyAuditRepository(db),
        generator=generator,
    )
    report = service.generate_report()

    assert report["total_activities"] == 2
    assert expected_keys.issubset(report)


def test_audit_report_generator_interface_is_abstract():
    with pytest.raises(TypeError):
        IAuditReportGenerator()



def test_audit_report_service_accepts_new_generator_without_modification(db: Session):
    user, _ = add_user_and_place(db)
    db.add_all([
        AuditLog(user_id=user.id, activity="CHECKIN", description="Masuk"),
        AuditLog(user_id=user.id, activity="CHECKIN", description="Masuk lagi"),
        AuditLog(user_id=user.id, activity="CHECKOUT", description="Keluar"),
    ])
    db.commit()

    service = AuditReportService(
        repository=SQLAlchemyAuditRepository(db),
        generator=ActivityCountReportGenerator(),
    )
    report = service.generate_report()

    assert report == {
        "total_activities": 3,
        "activity_counts": {"CHECKIN": 2, "CHECKOUT": 1},
    }
