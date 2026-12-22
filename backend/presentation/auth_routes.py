import logging

from fastapi import APIRouter, Depends, HTTPException, status
from core.login_rate_limit import enforce_login_rate_limit

from sqlalchemy.orm import Session

from business_logic.user_service import login_user, register_user

from core.auth import get_current_user

from data_access.database import get_db
from data_access.user_repository import SQLAlchemyUserRepository

from models.user import User

from schemas.user_schema import UserLogin, UserRegister, UserResponse


logger = logging.getLogger(__name__)
router = APIRouter()



@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    user: UserRegister,
    db: Session = Depends(get_db)
):
    try:
        repository = SQLAlchemyUserRepository(db)
        new_user = register_user(
            repository=repository,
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

@router.post("/login", dependencies=[Depends(enforce_login_rate_limit)])
def login(
    user: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        repository = SQLAlchemyUserRepository(db)
        result = login_user(
            repository=repository,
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
