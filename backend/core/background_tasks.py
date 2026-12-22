import asyncio
import logging

from business_logic.checkin_service import expire_checkins
from data_access.audit_repository import SQLAlchemyAuditRepository
from data_access.checkin_repository import SQLAlchemyCheckinRepository
from data_access.database import SessionLocal
from business_logic.log_tracker import LogEntry

logger = logging.getLogger(__name__)


def persist_request_log(entry: LogEntry) -> None:
    """Simpan ringkasan request HTTP ke audit log."""
    db = SessionLocal()
    try:
        SQLAlchemyAuditRepository(db).record_request_log(
            ip_address=entry.ip_address,
            endpoint=entry.endpoint,
            status_code=entry.status_code,
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.exception(
            "Request audit log persistence failed",
            extra={
                "event": "request_audit_persist_failed",
                "operation": "request_audit",
            },
        )
        raise
    finally:
        db.close()


def run_expiry_check() -> None:
    """Tandai sesi belajar kedaluwarsa dan bebaskan kursinya."""
    db = SessionLocal()
    try:
        total = expire_checkins(SQLAlchemyCheckinRepository(db))
        if total > 0:
            logger.info(
                "Expired sessions processed",
                extra={
                    "event": "sessions_expired",
                    "operation": "expiry_worker",
                    "count": total,
                },
            )
    except Exception:
        db.rollback()
        logger.exception(
            "Expiry worker failed",
            extra={"event": "expiry_worker_error"},
        )
    finally:
        db.close()


async def expiry_worker() -> None:
    """Jalankan pemeriksaan sesi secara berkala setiap 60 detik."""
    while True:
        await asyncio.to_thread(run_expiry_check)
        await asyncio.sleep(60)
