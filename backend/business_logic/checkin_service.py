from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from models.seat import Seat
from models.study_checkin import StudyCheckin
from models.checkin_extension import CheckinExtension
from business_logic.audit_service import create_audit_log
from models.study_place import StudyPlace
from models.user import User
from core.exceptions import ConflictError, ResourceNotFoundError


def get_seat_by_qr_token(db: Session, qr_token: str):
    seat = db.query(Seat).filter(
        Seat.qr_token == qr_token
    ).first()

    if not seat:
        raise ValueError("QR Code tidak valid")

    return seat


def create_checkin(db: Session, user_id: int, qr_token: str):
    now = datetime.now(timezone.utc)

    try:
        user = db.query(User).filter(
            User.id == user_id
        ).with_for_update().first()

        if not user or user.role != "student":
            raise ResourceNotFoundError("Mahasiswa tidak ditemukan")

        seat = db.query(Seat).filter(
            Seat.qr_token == qr_token
        ).with_for_update().first()

        if not seat:
            raise ValueError("QR Code tidak valid")
        place = db.query(StudyPlace).filter(
            StudyPlace.id == seat.place_id
        ).with_for_update().first()

        if not place or not place.is_active:
            raise ConflictError("Tempat belajar tidak aktif")

        if place.verification_status != "verified":
            raise ConflictError("Tempat belajar belum terverifikasi")

        if seat.status != "available":
            raise ConflictError("Kursi sedang digunakan")

        active_checkin = db.query(StudyCheckin).filter(
            StudyCheckin.user_id == user_id,
            StudyCheckin.status == "active"
        ).first()

        if active_checkin:
            raise ConflictError("Anda masih memiliki sesi belajar aktif")

        new_checkin = StudyCheckin(
            user_id=user_id,
            seat_id=seat.id,
            expires_at=now + timedelta(hours=3),
            status="active"
        )

        seat.status = "occupied"
        db.add(new_checkin)
        db.flush()

        create_audit_log(
            db=db,
            user_id=user_id,
            activity="CHECKIN",
            description=f"Mahasiswa melakukan check-in pada kursi {seat.seat_number}"
        )

        db.commit()
        db.refresh(new_checkin)

        return new_checkin

    except Exception:
        db.rollback()
        raise


def checkout_checkin(db: Session, user_id: int):
    now = datetime.now(timezone.utc)

    try:
        checkin = db.query(StudyCheckin).filter(
            StudyCheckin.user_id == user_id,
            StudyCheckin.status == "active"
        ).with_for_update().first()

        if not checkin:
            raise ConflictError("Tidak ada sesi belajar yang aktif")

        checkin.checkout_time = now
        checkin.status = "completed"

        seat = db.query(Seat).filter(
            Seat.id == checkin.seat_id
        ).with_for_update().first()

        if seat:
            seat.status = "available"

        create_audit_log(
            db=db,
            user_id=user_id,
            activity="CHECKOUT",
            description=f"Mahasiswa melakukan check-out dari kursi ID {checkin.seat_id}"
        )

        db.commit()
        db.refresh(checkin)

        return checkin

    except Exception:
        db.rollback()
        raise


def extend_checkin(db: Session, user_id: int):
    now = datetime.now(timezone.utc)

    try:
        checkin = db.query(StudyCheckin).filter(
            StudyCheckin.user_id == user_id,
            StudyCheckin.status == "active",
            StudyCheckin.expires_at > now
        ).with_for_update().first()

        if not checkin:
            raise ConflictError(
                "Tidak ada sesi aktif yang dapat diperpanjang"
            )
        extension_count = db.query(CheckinExtension).filter(
            CheckinExtension.checkin_id == checkin.id
        ).count()

        if extension_count >= 2:
            raise ConflictError(
                "Batas maksimal perpanjangan sesi telah tercapai"
            )

        old_expiry = checkin.expires_at
        new_expiry = old_expiry + timedelta(hours=3)

        extension = CheckinExtension(
            checkin_id=checkin.id,
            old_expiry=old_expiry,
            new_expiry=new_expiry
        )

        checkin.expires_at = new_expiry
        db.add(extension)

        create_audit_log(
            db=db,
            user_id=user_id,
            activity="EXTEND",
            description=f"Mahasiswa memperpanjang sesi belajar kursi ID {checkin.seat_id} selama 3 jam"
        )

        db.commit()
        db.refresh(checkin)

        return checkin

    except Exception:
        db.rollback()
        raise


def expire_checkins(db: Session):
    now = datetime.now(timezone.utc)

    try:
        expired_checkins = db.query(StudyCheckin).filter(
            StudyCheckin.status == "active",
            StudyCheckin.expires_at <= now
        ).with_for_update().all()

        for checkin in expired_checkins:
            checkin.status = "expired"

            seat = db.query(Seat).filter(
                Seat.id == checkin.seat_id
            ).with_for_update().first()

            if seat:
                seat.status = "available"

            create_audit_log(
                db=db,
                user_id=checkin.user_id,
                activity="EXPIRED",
                description=f"Sesi belajar pada kursi ID {checkin.seat_id} telah kedaluwarsa"
            )

        db.commit()

        return len(expired_checkins)

    except Exception:
        db.rollback()
        raise



def get_user_checkin_history(db: Session, user_id: int):
    history = (
        db.query(
            StudyCheckin.id,
            StudyCheckin.seat_id,
            StudyCheckin.checkin_time,
            StudyCheckin.expires_at,
            StudyCheckin.checkout_time,
            StudyCheckin.status,
            Seat.seat_number,
            StudyPlace.name.label("place_name")
        )
        .join(Seat, StudyCheckin.seat_id == Seat.id)
        .join(StudyPlace, Seat.place_id == StudyPlace.id)
        .filter(StudyCheckin.user_id == user_id)
        .order_by(StudyCheckin.checkin_time.desc())
        .all()
    )

    return [
        {
            "id": item.id,
            "seat_id": item.seat_id,
            "seat_number": item.seat_number,
            "place_name": item.place_name,
            "checkin_time": item.checkin_time,
            "expires_at": item.expires_at,
            "checkout_time": item.checkout_time,
            "status": item.status
        }
        for item in history
    ]



def get_active_checkin(db: Session, user_id: int):
    now = datetime.now(timezone.utc)

    return db.query(StudyCheckin).filter(
        StudyCheckin.user_id == user_id,
        StudyCheckin.status == "active",
        StudyCheckin.expires_at > now
    ).first()
