import logging

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status

from fastapi.responses import FileResponse

from sqlalchemy.exc import SQLAlchemyError

from sqlalchemy.orm import Session

from business_logic.checkin_service import checkout_checkin, create_checkin, extend_checkin, get_active_checkin, get_user_checkin_history
from data_access.checkin_repository import SQLAlchemyCheckinRepository

from business_logic.seat_service import create_seat, delete_seat, get_seat_by_id, update_seat
from data_access.seat_repository import SQLAlchemySeatRepository

from core.auth import get_current_user

from core.exceptions import ConflictError, ResourceNotFoundError

from data_access.database import get_db

from models.user import User

from schemas.checkin_schema import CheckinCheckoutResponse, CheckinCreate, CheckinExtensionResponse, CheckinResponse

from schemas.seat_schema import SeatCreate, SeatResponse, SeatUpdate

from business_logic.qr_service import generate_seat_qr


logger = logging.getLogger(__name__)
router = APIRouter()



@router.post("/seats", response_model=SeatResponse, status_code=status.HTTP_201_CREATED)
def add_seat(
    seat: SeatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat menambahkan kursi"
        )

    try:
        return create_seat(
            repository=SQLAlchemySeatRepository(db),
            place_id=seat.place_id,
            seat_number=seat.seat_number,
            actor_id=current_user.id,
        )

    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except ResourceNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

@router.put("/seats/{seat_id}", response_model=SeatResponse)
def edit_seat(
    seat_id: int,
    seat: SeatUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat mengubah kursi")
    try:
        result = update_seat(
            SQLAlchemySeatRepository(db),
            seat_id,
            seat.seat_number,
            actor_id=current_user.id,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    if result is None:
        raise HTTPException(status_code=404, detail="Kursi tidak ditemukan")
    return result

@router.delete("/seats/{seat_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_seat(
    seat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat menghapus kursi")
    try:
        deleted = delete_seat(SQLAlchemySeatRepository(db), seat_id, actor_id=current_user.id)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    if not deleted:
        raise HTTPException(status_code=404, detail="Kursi tidak ditemukan")

@router.get("/seats/{seat_id}/qr")
def get_seat_qr(
    seat_id: int,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    # Hanya admin yang boleh melihat QR Code
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat mengakses QR Code"
        )

    # Cari data kursi
    seat = get_seat_by_id(SQLAlchemySeatRepository(db), seat_id)

    if not seat:
        raise HTTPException(
            status_code=404,
            detail="Kursi tidak ditemukan"
        )

    # Tentukan lokasi gambar QR Code
    qr_folder = (
        Path(__file__).resolve().parents[1]
        / "static"
        / "qrcodes"
    )

    qr_path = qr_folder / f"seat_{seat.id}.png"

    # Jika gambar belum ada, buat otomatis
    if not qr_path.exists():
        qr_path = Path(
            generate_seat_qr(
                qr_token=seat.qr_token,
                seat_id=seat.id
            )
        )

    # Kirim gambar QR ke pengguna
    return FileResponse(
        path=qr_path,
        media_type="image/png",
        filename=f"seat_{seat.id}.png"
    )

@router.post("/checkin/scan", response_model=CheckinResponse, status_code=201)
def scan_qr_code(
    data: CheckinCreate,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hanya mahasiswa yang dapat melakukan check-in",
        )
    try:
        result = create_checkin(
            repository=SQLAlchemyCheckinRepository(db),
            user_id=current_user.id,
            qr_token=data.qr_token
        )

        return result

    except ConflictError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(error))

    except ResourceNotFoundError as error:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Terjadi kesalahan database"
        )

@router.post("/checkin/checkout", response_model=CheckinCheckoutResponse)
def checkout(
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        result = checkout_checkin(
            repository=SQLAlchemyCheckinRepository(db),
            user_id=current_user.id
        )

        return result

    except ConflictError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(error))

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Terjadi kesalahan database"
        )

@router.post("/checkin/extend", response_model=CheckinExtensionResponse)
def extend_study_session(
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        result = extend_checkin(
            repository=SQLAlchemyCheckinRepository(db),
            user_id=current_user.id
        )

        return result

    except ConflictError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(error))

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Terjadi kesalahan database"
        )

@router.get("/checkin/history")
def read_checkin_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_user_checkin_history(SQLAlchemyCheckinRepository(db), current_user.id)

@router.get("/checkin/active")
def read_active_checkin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    checkin = get_active_checkin(SQLAlchemyCheckinRepository(db), current_user.id)

    if not checkin:
        return {
            "message": "Tidak ada sesi belajar aktif",
            "data": None
        }

    return {
        "message": "Sesi belajar sedang berlangsung",
        "data": {
            "id": checkin.id,
            "seat_id": checkin.seat_id,
            "checkin_time": checkin.checkin_time,
            "expires_at": checkin.expires_at,
            "status": checkin.status
        }
    }
