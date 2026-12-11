"""Top-level FastAPI router registration."""

from __future__ import annotations

from fastapi import APIRouter

from ..core.config import settings
from ..core.database import db_manager
from .routes import appointments, billing, clinical, patients, reports

api_router = APIRouter()


@api_router.get("/health", tags=["Health"])
async def health_check() -> dict:
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "dialect": db_manager.dialect,
        "fallback_active": db_manager.fallback_active,
    }


api_router.include_router(patients.router)
api_router.include_router(appointments.router)
api_router.include_router(billing.router)
api_router.include_router(clinical.router)
api_router.include_router(reports.router)
