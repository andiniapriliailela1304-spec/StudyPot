from datetime import datetime, timedelta, timezone

from business_logic.checkin_repository_interface import CheckinRepositoryInterface
from core.exceptions import ConflictError, ResourceNotFoundError
from models.checkin_extension import CheckinExtension
from models.study_checkin import StudyCheckin


def get_seat_by_qr_token(repository: CheckinRepositoryInterface, qr_token: str):
    seat = repository.get_seat_by_qr(qr_token)
    if not seat:
        raise ValueError("QR Code tidak valid")
    return seat


def create_checkin(repository: CheckinRepositoryInterface, user_id: int, qr_token: str):
    now = datetime.now(timezone.utc)
    try:
        user = repository.get_student(user_id)
        if not user or user.role != "student":
            raise ResourceNotFoundError("Mahasiswa tidak ditemukan")

        seat = repository.get_seat_by_qr(qr_token)
        if not seat:
            raise ValueError("QR Code tidak valid")

        place = repository.get_place(seat.place_id)
        if not place or not place.is_active:
            raise ConflictError("Tempat belajar tidak aktif")
        if place.verification_status != "verified":
            raise ConflictError("Tempat belajar belum terverifikasi")
        if seat.status != "available":
            raise ConflictError("Kursi sedang digunakan")
        if repository.get_active_for_user(user_id):
            raise ConflictError("Anda masih memiliki sesi belajar aktif")

        checkin = StudyCheckin(
            user_id=user_id,
            seat_id=seat.id,
            expires_at=now + timedelta(hours=3),
            status="active",
        )
        seat.status = "occupied"
        repository.add(checkin)
        repository.add_audit(
            user_id, "CHECKIN",
            f"Mahasiswa melakukan check-in pada kursi {seat.seat_number}",
        )
        repository.commit()
        repository.refresh(checkin)
        return checkin
    except Exception:
        repository.rollback()
        raise


def checkout_checkin(repository: CheckinRepositoryInterface, user_id: int):
    now = datetime.now(timezone.utc)
    try:
        checkin = repository.get_checkin_for_checkout(user_id)
        if not checkin:
            raise ConflictError("Tidak ada sesi belajar yang aktif")

        checkin.checkout_time = now
        checkin.status = "completed"
        seat = repository.get_seat(checkin.seat_id)
        if seat:
            seat.status = "available"

        repository.add_audit(
            user_id, "CHECKOUT",
            f"Mahasiswa melakukan check-out dari kursi ID {checkin.seat_id}",
        )
        repository.commit()
        repository.refresh(checkin)
        return checkin
    except Exception:
        repository.rollback()
        raise


def extend_checkin(repository: CheckinRepositoryInterface, user_id: int):
    now = datetime.now(timezone.utc)
    try:
        checkin = repository.get_active_for_user(user_id, now)
        if not checkin:
            raise ConflictError("Tidak ada sesi aktif yang dapat diperpanjang")
        if repository.count_extensions(checkin.id) >= 2:
            raise ConflictError("Batas maksimal perpanjangan sesi telah tercapai")

        old_expiry = checkin.expires_at
        new_expiry = old_expiry + timedelta(hours=3)
        repository.add(CheckinExtension(
            checkin_id=checkin.id,
            old_expiry=old_expiry,
            new_expiry=new_expiry,
        ))
        checkin.expires_at = new_expiry
        repository.add_audit(
            user_id, "EXTEND",
            f"Mahasiswa memperpanjang sesi belajar kursi ID {checkin.seat_id} selama 3 jam",
        )
        repository.commit()
        repository.refresh(checkin)
        return checkin
    except Exception:
        repository.rollback()
        raise


def expire_checkins(repository: CheckinRepositoryInterface):
    now = datetime.now(timezone.utc)
    try:
        expired = repository.get_expired(now)
        for checkin in expired:
            checkin.status = "expired"
            seat = repository.get_seat(checkin.seat_id)
            if seat:
                seat.status = "available"
            repository.add_audit(
                checkin.user_id, "EXPIRED",
                f"Sesi belajar pada kursi ID {checkin.seat_id} telah kedaluwarsa",
            )
        repository.commit()
        return len(expired)
    except Exception:
        repository.rollback()
        raise


def get_user_checkin_history(repository: CheckinRepositoryInterface, user_id: int):
    return repository.get_history(user_id)


def get_active_checkin(repository: CheckinRepositoryInterface, user_id: int):
    return repository.get_active_for_user(user_id, datetime.now(timezone.utc))
