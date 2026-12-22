import logging
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_evaluator.schemas import PlaceEvaluation
from business_logic.audit_service import (
    get_activity_by_user,
    get_activity_summary,
    get_all_audit_logs,
    get_audit_logs_using_repository,
    get_audit_statistics,
    get_request_log_summary,
    get_unique_activities,
    get_user_audit_logs,
    get_user_logs_using_repository,
)
from business_logic.audit_reporting import (
    ActivitySummaryReportGenerator,
    ActivityTimelineReportGenerator,
    AuditReportService,
)
from business_logic.checkin_service import (
    checkout_checkin,
    create_checkin,
    extend_checkin,
    get_active_checkin,
    get_user_checkin_history,
)
from business_logic.criteria_service import (
    create_criterion,
    delete_criterion,
    get_criteria,
    update_criterion,
)
from business_logic.evaluation_service import evaluate_place
from business_logic.place_service import (
    create_place,
    delete_place,
    get_all_places,
    get_all_places_for_admin,
    get_place_by_id,
    update_place,
)
from business_logic.saw_service import calculate_saw
from business_logic.score_service import (
    create_or_update_score,
    delete_place_score,
    get_place_scores,
)
from business_logic.seat_service import (
    create_seat,
    delete_seat,
    get_seat_by_id,
    get_seats_by_place,
    update_seat,
)
from business_logic.user_service import login_user, register_user
from core.auth import get_current_user
from core.exceptions import ConflictError, ResourceNotFoundError
from data_access.database import engine, get_db
from data_access.audit_repository import SQLAlchemyAuditRepository
from models.user import User
from schemas.audit_schema import AuditLogResponse
from schemas.checkin_schema import (
    CheckinCheckoutResponse,
    CheckinCreate,
    CheckinExtensionResponse,
    CheckinResponse,
)
from schemas.criteria_schema import (
    CriteriaCreate,
    CriteriaResponse,
    CriteriaUpdate,
)
from schemas.place_schema import (
    StudyPlaceCreate,
    StudyPlaceResponse,
    StudyPlaceUpdate,
)
from schemas.score_schema import PlaceScoreCreate, PlaceScoreResponse
from schemas.seat_schema import SeatCreate, SeatResponse, SeatUpdate
from schemas.user_schema import UserLogin, UserRegister, UserResponse
from business_logic.qr_service import generate_seat_qr

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/")
def home():
    return {
        "message": "Selamat datang di StudySpot API",
        "status": "success"
    }


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "StudySpot"
    }


@router.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "StudySpot_db"
        }

    except Exception:
        logger.exception(
            "Database health check failed",
            extra={"event": "database_health_error"},
        )
        raise HTTPException(
            status_code=503,
            detail="Database tidak dapat dihubungkan"
        )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user: UserRegister,
    db: Session = Depends(get_db)
):
    try:
        new_user = register_user(
            db=db,
            name=user.name,
            email=user.email,
            password=user.password
        )

        return new_user

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

@router.post("/login")
def login(
    user: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        result = login_user(
            db=db,
            email=user.email,
            password=user.password
        )

        return {
            "access_token": result["access_token"],
            "token_type": result["token_type"],
            "user": {
                "id": result["user"].id,
                "name": result["user"].name,
                "email": result["user"].email,
                "role": result["user"].role
            }
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error)
        )

@router.get("/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role
    }


# ==========================================
# STUDY PLACE API
# ==========================================

# CREATE - Tambah tempat belajar
@router.post(
    "/places",
    response_model=StudyPlaceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_study_place(
    place: StudyPlaceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat menambahkan tempat"
        )

    return create_place(
        db,
        place.model_dump(),
        actor_id=current_user.id,
    )


# READ - Tampilkan semua tempat belajar
@router.get(
    "/places",
    response_model=list[StudyPlaceResponse]
)
def read_study_places(
    db: Session = Depends(get_db)
):
    return get_all_places(db)


@router.get(
    "/admin/places",
    response_model=list[StudyPlaceResponse],
)
def read_all_study_places_for_admin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat seluruh tempat",
        )
    return get_all_places_for_admin(db)


# READ - Detail tempat belajar
@router.get(
    "/places/{place_id}",
    response_model=StudyPlaceResponse
)
def read_study_place(
    place_id: int,
    db: Session = Depends(get_db)
):
    place = get_place_by_id(db, place_id)

    if not place:
        raise HTTPException(
            status_code=404,
            detail="Tempat belajar tidak ditemukan"
        )

    return place


# UPDATE - Ubah tempat belajar
@router.put(
    "/places/{place_id}",
    response_model=StudyPlaceResponse
)
def edit_study_place(
    place_id: int,
    place: StudyPlaceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat mengubah tempat"
        )

    updated_place = update_place(
        db,
        place_id,
        place.model_dump(exclude_unset=True),
        actor_id=current_user.id,
    )

    if not updated_place:
        raise HTTPException(
            status_code=404,
            detail="Tempat belajar tidak ditemukan"
        )

    return updated_place


# DELETE - Nonaktifkan tempat belajar
@router.delete("/places/{place_id}")
def remove_study_place(
    place_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat menghapus tempat"
        )

    deleted_place = delete_place(db, place_id, actor_id=current_user.id)

    if not deleted_place:
        raise HTTPException(
            status_code=404,
            detail="Tempat belajar tidak ditemukan"
        )

    return {
        "message": "Tempat belajar berhasil dinonaktifkan",
        "place_id": place_id
    }


# ==========================================
# STUDY PLACE RECOMMENDATION - SAW
# ==========================================

@router.get("/recommendations")
def get_recommendations(
    db: Session = Depends(get_db)
):
    try:
        results = calculate_saw(db)

        return {
            "message": "Rekomendasi tempat belajar berhasil dihitung",
            "method": "Simple Additive Weighting (SAW)",
            "total_recommendations": len(results),
            "data": results
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get(
    "/places/{place_id}/evaluation",
    response_model=PlaceEvaluation,
)
def get_place_evaluation(
    place_id: int,
    db: Session = Depends(get_db),
):
    try:
        result = evaluate_place(db, place_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tempat terverifikasi tidak ditemukan",
        )
    return result


# ==========================================
# PLACE SCORE API - SAW
# ==========================================

@router.get("/criteria", response_model=list[CriteriaResponse])
def read_criteria(db: Session = Depends(get_db)):
    return get_criteria(db)


@router.post(
    "/criteria",
    response_model=CriteriaResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_criterion(
    data: CriteriaCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat mengelola kriteria")
    return create_criterion(
        db,
        data.model_dump(),
        actor_id=current_user.id,
    )


@router.put("/criteria/{criteria_id}", response_model=CriteriaResponse)
def edit_criterion(
    criteria_id: int,
    data: CriteriaUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat mengelola kriteria")
    result = update_criterion(
        db,
        criteria_id,
        data.model_dump(exclude_unset=True),
        actor_id=current_user.id,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Kriteria tidak ditemukan")
    return result


@router.delete("/criteria/{criteria_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_criterion(
    criteria_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat mengelola kriteria")
    try:
        deleted = delete_criterion(
            db,
            criteria_id,
            actor_id=current_user.id,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    if not deleted:
        raise HTTPException(status_code=404, detail="Kriteria tidak ditemukan")


# CREATE / UPDATE - Memberikan nilai SAW
@router.post(
    "/places/scores",
    response_model=PlaceScoreResponse
)
def save_place_score(
    score_data: PlaceScoreCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat memberikan penilaian"
        )

    try:
        return create_or_update_score(
            db=db,
            place_id=score_data.place_id,
            criteria_id=score_data.criteria_id,
            score=score_data.score,
            actor_id=current_user.id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# READ - Melihat nilai SAW suatu tempat
@router.get(
    "/places/{place_id}/scores",
    response_model=list[PlaceScoreResponse]
)
def read_place_scores(
    place_id: int,
    db: Session = Depends(get_db)
):
    return get_place_scores(db, place_id)


@router.delete("/places/scores/{score_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_place_score(
    score_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat mengelola penilaian")
    if not delete_place_score(db, score_id, actor_id=current_user.id):
        raise HTTPException(status_code=404, detail="Skor tidak ditemukan")


# ==========================================
# SEAT MANAGEMENT API
# ==========================================

# CREATE - Admin menambahkan kursi
@router.post(
    "/seats",
    response_model=SeatResponse,
    status_code=status.HTTP_201_CREATED
)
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
            db=db,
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


# READ - Melihat kursi berdasarkan tempat
@router.get(
    "/places/{place_id}/seats",
    response_model=list[SeatResponse]
)
def read_seats(
    place_id: int,
    db: Session = Depends(get_db)
):
    return get_seats_by_place(db, place_id)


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
            db,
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
        deleted = delete_seat(db, seat_id, actor_id=current_user.id)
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
    seat = get_seat_by_id(db, seat_id)

    if not seat:
        raise HTTPException(
            status_code=404,
            detail="Kursi tidak ditemukan"
        )

    # Tentukan lokasi gambar QR Code
    qr_folder = (
        Path(__file__).resolve().parent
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


@router.post(
    "/checkin/scan",
    response_model=CheckinResponse,
    status_code=201
)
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
            db=db,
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
@router.post(
    "/checkin/checkout",
    response_model=CheckinCheckoutResponse
)
def checkout(
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        result = checkout_checkin(
            db=db,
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
@router.post(
    "/checkin/extend",
    response_model=CheckinExtensionResponse
)
def extend_study_session(
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        result = extend_checkin(
            db=db,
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
@router.get("/audit-logs", response_model=list[AuditLogResponse])
def read_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == "admin":
        return get_all_audit_logs(db)

    return get_user_audit_logs(db, current_user.id)

@router.get("/audit-logs/summary")
def read_audit_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat ringkasan aktivitas"
        )

    return get_activity_summary(db)
@router.get("/audit-logs/by-user")
def read_audit_by_user(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat aktivitas semua pengguna"
        )

    return get_activity_by_user(db)
@router.get("/audit-logs/statistics")
def read_audit_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat statistik Audit Log"
        )

    return get_audit_statistics(db)
@router.get("/audit-logs/activities")
def read_unique_activities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat jenis aktivitas"
        )

    return get_unique_activities(db)


@router.get("/audit-logs/report")
def read_audit_report(
    view: Literal["summary", "timeline"] = "summary",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat membuat laporan aktivitas",
        )

    generators = {
        "summary": ActivitySummaryReportGenerator,
        "timeline": ActivityTimelineReportGenerator,
    }
    service = AuditReportService(
        repository=SQLAlchemyAuditRepository(db),
        generator=generators[view](),
    )
    return service.generate_report()


@router.get("/audit-logs/request-summary")
def read_request_log_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat ringkasan request",
        )
    return get_request_log_summary(db)


@router.get("/audit-logs/repository")
def read_audit_repository(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role == "admin":
        return get_audit_logs_using_repository(db)

    return get_user_logs_using_repository(db, current_user.id)

@router.get("/checkin/history")
def read_checkin_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_user_checkin_history(db, current_user.id)
@router.get("/checkin/active")
def read_active_checkin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    checkin = get_active_checkin(db, current_user.id)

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