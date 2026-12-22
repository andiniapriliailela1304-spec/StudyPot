import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from core.exceptions import ConflictError, ResourceNotFoundError

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Kesalahan validasi ditangani FastAPI (422); sisanya dipetakan di sini."""

    def reply(code: int, message: str) -> JSONResponse:
        return JSONResponse(status_code=code, content={"detail": message})

    @app.exception_handler(ResourceNotFoundError)
    async def not_found(request: Request, error: ResourceNotFoundError):
        return reply(404, str(error))

    @app.exception_handler(ConflictError)
    async def conflict(request: Request, error: ConflictError):
        return reply(409, str(error))

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, error: SQLAlchemyError):
        logger.error("Database error", extra={"event": "system_error",
                                              "error": type(error).__name__})
        return reply(500, "Terjadi kesalahan sistem")
