import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from business_logic.audit_service import (
    get_activity_by_user,
    get_activity_summary,
    get_all_audit_logs,
    get_audit_statistics,
    get_request_log_summary,
    get_unique_activities,
    get_user_audit_logs,
)
from business_logic.audit_reporting import (
    ActivitySummaryReportGenerator,
    ActivityTimelineReportGenerator,
    AuditReportService,
)
from core.auth import get_current_user
from data_access.audit_repository import SQLAlchemyAuditRepository
from data_access.database import get_db
from models.user import User
from schemas.audit_schema import AuditLogResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def read_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repository = SQLAlchemyAuditRepository(db)
    if current_user.role == "admin":
        return get_all_audit_logs(repository)
    return get_user_audit_logs(repository, current_user.id)


@router.get("/audit-logs/summary")
def read_audit_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat melihat ringkasan aktivitas")
    return get_activity_summary(SQLAlchemyAuditRepository(db))


@router.get("/audit-logs/by-user")
def read_audit_by_user(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat melihat aktivitas semua pengguna")
    return get_activity_by_user(SQLAlchemyAuditRepository(db))


@router.get("/audit-logs/statistics")
def read_audit_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat melihat statistik Audit Log")
    return get_audit_statistics(SQLAlchemyAuditRepository(db))


@router.get("/audit-logs/activities")
def read_unique_activities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat melihat jenis aktivitas")
    return get_unique_activities(SQLAlchemyAuditRepository(db))


@router.get("/audit-logs/report")
def read_audit_report(
    view: Literal["summary", "timeline"] = "summary",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat membuat laporan aktivitas")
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
        raise HTTPException(status_code=403, detail="Hanya admin yang dapat melihat ringkasan request")
    return get_request_log_summary(SQLAlchemyAuditRepository(db))


@router.get("/audit-logs/repository")
def read_audit_repository(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repository = SQLAlchemyAuditRepository(db)
    if current_user.role == "admin":
        return repository.get_all()
    return repository.get_by_user(current_user.id)
