"""Domain exceptions and FastAPI error handlers."""

from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class MediCoreError(Exception):
    """Base application exception."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    error_code: str = "medicore_error"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundError(MediCoreError):
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "not_found"


class ConflictError(MediCoreError):
    status_code = status.HTTP_409_CONFLICT
    error_code = "conflict"


class ValidationError(MediCoreError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    error_code = "validation_error"


class DatabaseError(MediCoreError):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code = "database_error"


def register_exception_handlers(app: FastAPI) -> None:
    """Attach unified JSON exception handlers to the FastAPI app."""

    @app.exception_handler(MediCoreError)
    async def handle_medicore_error(_request: Request, exc: MediCoreError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )
