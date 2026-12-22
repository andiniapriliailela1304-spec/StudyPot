from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from business_logic.criteria_service import (
    create_criterion,
    delete_criterion,
    get_criteria,
    update_criterion,
)
from core.auth import get_current_user
from data_access.criteria_repository import SQLAlchemyCriteriaRepository
from data_access.database import get_db
from models.user import User
from schemas.criteria_schema import (
    CriteriaCreate,
    CriteriaResponse,
    CriteriaUpdate,
)

router = APIRouter()


@router.get("/criteria", response_model=list[CriteriaResponse])
def read_criteria(db: Session = Depends(get_db)):
    return get_criteria(SQLAlchemyCriteriaRepository(db))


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
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hanya admin yang dapat mengelola kriteria",
        )
    return create_criterion(
        SQLAlchemyCriteriaRepository(db),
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
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hanya admin yang dapat mengelola kriteria",
        )
    result = update_criterion(
        SQLAlchemyCriteriaRepository(db),
        criteria_id,
        data.model_dump(exclude_unset=True),
        actor_id=current_user.id,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kriteria tidak ditemukan",
        )
    return result


@router.delete(
    "/criteria/{criteria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_criterion(
    criteria_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hanya admin yang dapat mengelola kriteria",
        )
    try:
        deleted = delete_criterion(
            SQLAlchemyCriteriaRepository(db),
            criteria_id,
            actor_id=current_user.id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kriteria tidak ditemukan",
        )
