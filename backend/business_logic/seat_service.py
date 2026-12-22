import secrets
from pathlib import Path

from sqlalchemy.exc import IntegrityError

from business_logic.qr_service import generate_seat_qr
from business_logic.seat_repository_interface import SeatRepositoryInterface
from core.exceptions import ConflictError, ResourceNotFoundError
from models.seat import Seat


def _qr_image_path(seat_id: int) -> Path:
    return (
        Path(__file__).resolve().parents[1]
        / "static"
        / "qrcodes"
        / f"seat_{seat_id}.png"
    )


def create_seat(
    repository: SeatRepositoryInterface,
    place_id: int,
    seat_number: str,
    actor_id: int | None = None,
):
    place = repository.get_active_place(place_id)
    if not place:
        raise ResourceNotFoundError("Tempat belajar tidak ditemukan atau tidak aktif")

    if repository.get_seat_by_number(place_id, seat_number):
        raise ConflictError("Nomor kursi sudah digunakan")

    new_seat = Seat(
        place_id=place_id,
        seat_number=seat_number,
        qr_token=secrets.token_urlsafe(32),
        status="available",
    )
    qr_path: Path | None = None
    try:
        repository.add(new_seat)
        repository.flush()
        place.total_seats = repository.count_seats(place_id)
        qr_path = _qr_image_path(new_seat.id)
        generate_seat_qr(qr_token=new_seat.qr_token, seat_id=new_seat.id)
        repository.add_audit(
            actor_id,
            "SEAT_CREATED",
            f"Admin menambahkan kursi {new_seat.seat_number} pada tempat {place.name}",
        )
        repository.commit()
        return new_seat
    except IntegrityError as error:
        repository.rollback()
        if qr_path:
            qr_path.unlink(missing_ok=True)
        if repository.get_seat_by_number(place_id, seat_number):
            raise ConflictError("Nomor kursi sudah digunakan") from error
        raise
    except Exception:
        repository.rollback()
        if qr_path:
            qr_path.unlink(missing_ok=True)
        raise


def get_seats_by_place(repository: SeatRepositoryInterface, place_id: int):
    return repository.get_seats_by_place(place_id)


def get_seat_by_id(repository: SeatRepositoryInterface, seat_id: int):
    return repository.get_seat_by_id(seat_id)


def update_seat(
    repository: SeatRepositoryInterface,
    seat_id: int,
    seat_number: str,
    actor_id: int | None = None,
) -> Seat | None:
    seat = repository.get_seat_by_id(seat_id, lock=True)
    if seat is None:
        return None
    if seat.status != "available":
        raise ConflictError("Nomor kursi yang sedang digunakan tidak dapat diubah")
    if repository.get_seat_by_number(seat.place_id, seat_number, exclude_id=seat_id):
        raise ConflictError("Nomor kursi sudah digunakan")

    try:
        seat.seat_number = seat_number
        repository.add_audit(
            actor_id, "SEAT_UPDATED",
            f"Admin mengubah nomor kursi ID {seat_id}",
        )
        repository.commit()
        repository.refresh(seat)
        return seat
    except IntegrityError as error:
        repository.rollback()
        raise ConflictError("Nomor kursi sudah digunakan") from error
    except Exception:
        repository.rollback()
        raise


def delete_seat(
    repository: SeatRepositoryInterface,
    seat_id: int,
    actor_id: int | None = None,
) -> bool:
    seat = repository.get_seat_by_id(seat_id, lock=True)
    if seat is None:
        return False
    if seat.status != "available":
        raise ConflictError("Kursi yang sedang digunakan tidak dapat dihapus")
    if repository.has_checkin_history(seat_id):
        raise ConflictError("Kursi yang memiliki riwayat check-in tidak dapat dihapus")

    qr_path = _qr_image_path(seat_id)
    try:
        repository.add_audit(
            actor_id, "SEAT_DELETED",
            f"Admin menghapus kursi ID {seat_id}",
        )
        repository.delete(seat)
        repository.flush()
        place = repository.get_place(seat.place_id)
        if place is not None:
            place.total_seats = repository.count_seats(place.id)
        repository.commit()
    except IntegrityError as error:
        repository.rollback()
        raise ConflictError("Kursi masih digunakan oleh riwayat sesi") from error
    except Exception:
        repository.rollback()
        raise
    qr_path.unlink(missing_ok=True)
    return True
