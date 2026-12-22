import logging

from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.orm import Session

from ai_evaluator.schemas import PlaceEvaluation

from business_logic.evaluation_service import evaluate_place

from business_logic.place_service import create_place, delete_place, get_all_places, get_all_places_for_admin, get_place_by_id, update_place

from business_logic.saw_service import calculate_saw
from data_access.saw_repository import SQLAlchemySAWRepository

from business_logic.score_service import create_or_update_score, delete_place_score, get_place_scores
from data_access.score_repository import SQLAlchemyScoreRepository

from business_logic.seat_service import get_seats_by_place
from data_access.seat_repository import SQLAlchemySeatRepository

from core.auth import get_current_user

from data_access.database import get_db
from data_access.place_repository import SQLAlchemyPlaceRepository

from models.user import User

from schemas.place_schema import StudyPlaceCreate, StudyPlaceResponse, StudyPlaceUpdate

from schemas.score_schema import PlaceScoreCreate, PlaceScoreResponse

from schemas.seat_schema import SeatResponse


logger = logging.getLogger(__name__)
router = APIRouter()



@router.post("/places", response_model=StudyPlaceResponse, status_code=status.HTTP_201_CREATED)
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

    repository = SQLAlchemyPlaceRepository(db)
    return create_place(
        repository,
        place.model_dump(),
        actor_id=current_user.id,
    )

@router.get("/places", response_model=list[StudyPlaceResponse])
def read_study_places(
    db: Session = Depends(get_db)
):
    repository = SQLAlchemyPlaceRepository(db)
    return get_all_places(repository)

@router.get("/admin/places", response_model=list[StudyPlaceResponse])
def read_all_study_places_for_admin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Hanya admin yang dapat melihat seluruh tempat",
        )
    repository = SQLAlchemyPlaceRepository(db)
    return get_all_places_for_admin(repository)

@router.get("/places/{place_id}", response_model=StudyPlaceResponse)
def read_study_place(
    place_id: int,
    db: Session = Depends(get_db)
):
    repository = SQLAlchemyPlaceRepository(db)
    place = get_place_by_id(repository, place_id)

    if not place:
        raise HTTPException(
            status_code=404,
            detail="Tempat belajar tidak ditemukan"
        )

    return place

@router.put("/places/{place_id}", response_model=StudyPlaceResponse)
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

    repository = SQLAlchemyPlaceRepository(db)
    updated_place = update_place(
        repository,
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

    repository = SQLAlchemyPlaceRepository(db)
    deleted_place = delete_place(repository, place_id, actor_id=current_user.id)

    if not deleted_place:
        raise HTTPException(
            status_code=404,
            detail="Tempat belajar tidak ditemukan"
        )

    return {
        "message": "Tempat belajar berhasil dinonaktifkan",
        "place_id": place_id
    }

@router.get("/recommendations")
def get_recommendations(
    db: Session = Depends(get_db)
):
    try:
        results = calculate_saw(SQLAlchemySAWRepository(db))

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

@router.get("/places/{place_id}/evaluation", response_model=PlaceEvaluation)
def get_place_evaluation(
    place_id: int,
    db: Session = Depends(get_db),
):
    try:
        result = evaluate_place(SQLAlchemySAWRepository(db), place_id)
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

@router.post("/places/scores", response_model=PlaceScoreResponse)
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
            repository=SQLAlchemyScoreRepository(db),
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

@router.get("/places/{place_id}/scores", response_model=list[PlaceScoreResponse])
def read_place_scores(
    place_id: int,
    db: Session = Depends(get_db)
):
    return get_place_scores(SQLAlchemyScoreRepository(db), place_id)

@router.delete("/places/scores/{score_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_place_score(
    score_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat mengelola penilaian")
    if not delete_place_score(SQLAlchemyScoreRepository(db), score_id, actor_id=current_user.id):
        raise HTTPException(status_code=404, detail="Skor tidak ditemukan")

@router.get("/places/{place_id}/seats", response_model=list[SeatResponse])
def read_seats(
    place_id: int,
    db: Session = Depends(get_db)
):
    return get_seats_by_place(SQLAlchemySeatRepository(db), place_id)
