"""FastAPI dependency injection providers."""

from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import db_manager
from ..services import (
    AppointmentService,
    BillingService,
    EncounterService,
    PatientService,
    ReportService,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in db_manager.get_session():
        yield session


def get_patient_service(session: AsyncSession = Depends(get_db)) -> PatientService:
    return PatientService(session)


def get_appointment_service(session: AsyncSession = Depends(get_db)) -> AppointmentService:
    return AppointmentService(session)


def get_billing_service(session: AsyncSession = Depends(get_db)) -> BillingService:
    return BillingService(session)


def get_encounter_service(session: AsyncSession = Depends(get_db)) -> EncounterService:
    return EncounterService(session)


def get_report_service(session: AsyncSession = Depends(get_db)) -> ReportService:
    return ReportService(session)
