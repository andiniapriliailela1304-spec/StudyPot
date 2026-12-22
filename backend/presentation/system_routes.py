import logging

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from data_access.database import engine

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/")
def home():
    return {
        "message": "Selamat datang di StudySpot API",
        "status": "success",
    }


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "StudySpot",
    }


@router.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "StudySpot_db",
        }

    except Exception:
        logger.exception(
            "Database health check failed",
            extra={"event": "database_health_error"},
        )
        raise HTTPException(
            status_code=503,
            detail="Database tidak dapat dihubungkan",
        )
