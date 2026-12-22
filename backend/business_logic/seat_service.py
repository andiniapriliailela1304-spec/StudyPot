import secrets
from pathlib import Path

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from models.study_checkin import StudyCheckin
from models.study_place import StudyPlace
from models.seat import Seat
from business_logic.qr_service import generate_seat_qr
from business_logic.audit_service import create_audit_log
from core.exceptions import ConflictError, ResourceNotFoundError

def create_seat(
    db: Session,
    place_id: int,
    seat_number: str,
    actor_id: int | None = None,
):
    # Pastikan tempat belajar tersedia
    place = db.query(StudyPlace).filter(
        StudyPlace.id == place_id,
        StudyPlace.is_active == True
    ).with_for_update().first()

    if not place:
        raise ResourceNotFoundError("Tempat belajar tidak ditemukan atau tidak aktif")

    # Periksa nomor kursi agar tidak duplikat pada tempat yang sama
    existing_seat = db.query(Seat).filter(
        Seat.place_id == place_id,
        Seat.seat_number == seat_number
    ).first()

    if existing_seat:
        raise ConflictError("Nomor kursi sudah digunakan")

    # Buat token QR unik
    qr_token = secrets.token_urlsafe(32)

    new_seat = Seat(
        place_id=place_id,
        seat_number=seat_number,
        qr_token=qr_token,
        status="available"
    )

    qr_path: Path | None = None
    try:
        db.add(new_seat)
        db.flush()
        place.total_seats = db.query(Seat).filter(
            Seat.place_id == place_id
        ).count()
        qr_path = (
            Path(__file__).resolve().parents[1]
            / "static"
            / "qrcodes"
            / f"seat_{new_seat.id}.png"
        )
        generate_seat_qr(
            qr_token=new_seat.qr_token,
            seat_id=new_seat.id,
        )
        create_audit_log(
            db, actor_id, "SEAT_CREATED",
            f"Admin menambahkan kursi {new_seat.seat_number} "
            f"pada tempat {place.name}",
        )
        db.commit()
        return new_seat
    except IntegrityError as error:
        db.rollback()
        if qr_path:
            qr_path.unlink(missing_ok=True)
        duplicate = db.query(Seat).filter(
            Seat.place_id == place_id,
            Seat.seat_number == seat_number,
        ).first()
        if duplicate:
            raise ConflictError("Nomor kursi sudah digunakan") from error
        raise
    except Exception:
        db.rollback()
        if qr_path:
            qr_path.unlink(missing_ok=True)
        raise


def get_seats_by_place(db: Session, place_id: int):
    return db.query(Seat).filter(
        Seat.place_id == place_id
    ).all()


def get_seat_by_id(db: Session, seat_id: int):
    return db.query(Seat).filter(
        Seat.id == seat_id
    ).first()


def update_seat(
    db: Session,
    seat_id: int,
    seat_number: str,
    actor_id: int | None = None,
) -> Seat | None:
    seat = db.query(Seat).filter(
        Seat.id == seat_id
    ).with_for_update().first()
    if seat is None:
        return None
    if seat.status != "available":
        raise ConflictError("Nomor kursi yang sedang digunakan tidak dapat diubah")

    duplicate = db.query(Seat).filter(
        Seat.place_id == seat.place_id,
        Seat.seat_number == seat_number,
        Seat.id != seat_id,
    ).first()
    if duplicate:
        raise ConflictError("Nomor kursi sudah digunakan")

    try:
        seat.seat_number = seat_number
        create_audit_log(
            db, actor_id, "SEAT_UPDATED",
            f"Admin mengubah nomor kursi ID {seat_id}",
        )
        db.commit()
        db.refresh(seat)
        return seat
    except IntegrityError as error:
        db.rollback()
        raise ConflictError("Nomor kursi sudah digunakan") from error
    except Exception:
        db.rollback()
        raise


def delete_seat(
    db: Session,
    seat_id: int,
    actor_id: int | None = None,
) -> bool:
    seat = db.query(Seat).filter(
        Seat.id == seat_id
    ).with_for_update().first()
    if seat is None:
        return False
    if seat.status != "available":
        raise ConflictError("Kursi yang sedang digunakan tidak dapat dihapus")
    if db.query(StudyCheckin).filter(
        StudyCheckin.seat_id == seat_id
    ).first():
        raise ConflictError("Kursi yang memiliki riwayat check-in tidak dapat dihapus")

    qr_path = Path(__file__).resolve().parents[1] / "static" / "qrcodes" / f"seat_{seat_id}.png"
    try:
        place = db.query(StudyPlace).filter(
            StudyPlace.id == seat.place_id
        ).with_for_update().first()
        create_audit_log(
            db, actor_id, "SEAT_DELETED",
            f"Admin menghapus kursi ID {seat_id}",
        )
        db.delete(seat)
        db.flush()
        if place is not None:
            place.total_seats = db.query(Seat).filter(
                Seat.place_id == place.id
            ).count()
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError("Kursi masih digunakan oleh riwayat sesi") from error
    except Exception:
        db.rollback()
        raise
    qr_path.unlink(missing_ok=True)
    return True
