import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.background_tasks import expiry_worker, persist_request_log
from core.logging_config import configure_logging
from core.request_audit_middleware import RequestAuditMiddleware
from business_logic.log_tracker import MemoryLogTracker
from presentation.handlers import register_exception_handlers
from presentation.routes import router

logger = logging.getLogger(__name__)
request_log_tracker = MemoryLogTracker()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Kelola proses latar belakang selama aplikasi hidup."""
    configure_logging()
    task = asyncio.create_task(expiry_worker())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="StudySpot API",
    description="Sistem Rekomendasi Tempat Belajar Mahasiswa",
    version="1.0.0",
    lifespan=lifespan,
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
