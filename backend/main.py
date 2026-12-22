import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from business_logic.checkin_service import (
    expire_checkins,
)
from core.logging_config import configure_logging
from core.request_audit_middleware import RequestAuditMiddleware
from data_access.database import SessionLocal
from data_access.audit_repository import SQLAlchemyAuditRepository
from business_logic.log_tracker import LogEntry, MemoryLogTracker

from presentation.handlers import register_exception_handlers
from presentation.routes import router

logger = logging.getLogger(__name__)
request_log_tracker = MemoryLogTracker()


def persist_request_log(entry: LogEntry) -> None:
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

def run_expiry_check():
    db = SessionLocal()

    try:
        total = expire_checkins(db)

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


async def expiry_worker():
    while True:
        await asyncio.to_thread(run_expiry_check)

        # Periksa kembali setiap 60 detik
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    task = asyncio.create_task(expiry_worker())

    yield

    task.cancel()

    try:
        await task
    except asyncio.CancelledError:
        pass

app = FastAPI(
    title="StudySpot API",
    description="Sistem Rekomendasi Tempat Belajar Mahasiswa",
    version="1.0.0",
    lifespan=lifespan
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5500",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(
    RequestAuditMiddleware,
    tracker=request_log_tracker,
    persist_entry=persist_request_log,
)

register_exception_handlers(app)
app.include_router(router)
