"""Appointment scheduling & provider availability service."""

from __future__ import annotations

import math
from datetime import date, time
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.exceptions import ConflictError, NotFoundError, ValidationError
from ..models import Appointment, Department, Patient, Provider
from ..repositories import AppointmentRepository
from ..schemas import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentStatusUpdate,
    AvailabilityResponse,
    DepartmentOut,
    PaginatedAppointments,
    ProviderCreate,
    ProviderOut,
)


class AppointmentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = AppointmentRepository(session)

    async def list_departments(self) -> List[DepartmentOut]:
        return [DepartmentOut(**row) for row in await self.repo.list_departments()]

    async def list_providers(self, department_id: Optional[str] = None) -> List[ProviderOut]:
        return [ProviderOut(**row) for row in await self.repo.list_providers(department_id)]

    async def create_provider(self, payload: ProviderCreate) -> ProviderOut:
        existing = await self.session.execute(
            select(Provider.id).where(func.lower(Provider.email) == payload.email.lower())
        )
        if existing.scalar_one_or_none():
            raise ConflictError("A provider with this email already exists.")

        if payload.department_id:
            department = await self.session.get(Department, payload.department_id)
            if not department:
                raise NotFoundError(f"Department '{payload.department_id}' not found")
            department_name = department.name
        else:
            department_name = None

        provider = await self.repo.add(Provider(**payload.model_dump()))
        return ProviderOut(
            id=provider.id,
            first_name=provider.first_name,
            last_name=provider.last_name,
            specialty=provider.specialty,
            department_id=provider.department_id,
            department_name=department_name,
            email=provider.email,
            phone=provider.phone,
            hire_date=provider.hire_date,
        )

    async def check_availability(
        self, provider_id: str, appointment_date: date, start_time: time, end_time: time
    ) -> AvailabilityResponse:
        if end_time <= start_time:
            raise ValidationError("end_time must be after start_time")
        available = await self.repo.is_provider_available(
            provider_id, appointment_date, start_time, end_time
        )
        return AvailabilityResponse(
            provider_id=provider_id,
            appointment_date=appointment_date,
            start_time=start_time,
            end_time=end_time,
            available=available,
        )

    async def list_appointments(
        self,
        *,
        status: Optional[str] = None,
        department_id: Optional[str] = None,
        provider_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> PaginatedAppointments:
        rows, total = await self.repo.list_appointments(
            status=status,
            department_id=department_id,
            provider_id=provider_id,
            patient_id=patient_id,
            date_from=date_from,
            date_to=date_to,
            search=search,
            page=page,
            page_size=page_size,
        )
        pages = max(1, math.ceil(total / page_size)) if total else 1
        return PaginatedAppointments(
            items=[AppointmentOut(**row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    async def schedule_appointment(self, payload: AppointmentCreate) -> AppointmentOut:
        patient = (
            await self.session.execute(select(Patient).where(Patient.id == payload.patient_id))
        ).scalar_one_or_none()
        if not patient:
            raise NotFoundError(f"Patient '{payload.patient_id}' not found")

        provider = (
            await self.session.execute(select(Provider).where(Provider.id == payload.provider_id))
        ).scalar_one_or_none()
        if not provider:
            raise NotFoundError(f"Provider '{payload.provider_id}' not found")

        available = await self.repo.is_provider_available(
            payload.provider_id,
            payload.appointment_date,
            payload.start_time,
            payload.end_time,
        )
        if not available:
            raise ConflictError(
                "Double booking error: Provider is already booked for this time slot."
            )

        dept_id = payload.department_id or provider.department_id
        appt = Appointment(
            patient_id=payload.patient_id,
            provider_id=payload.provider_id,
            department_id=dept_id,
            appointment_date=payload.appointment_date,
            start_time=payload.start_time,
            end_time=payload.end_time,
            status="Scheduled",
            reason=payload.reason,
        )
        created = await self.repo.add(appt)
        items, _ = await self.repo.list_appointments(patient_id=payload.patient_id, page=1, page_size=50)
        for item in items:
            if item["id"] == created.id:
                return AppointmentOut(**item)
        return AppointmentOut.model_validate(created)

    async def update_status(
        self, appointment_id: str, payload: AppointmentStatusUpdate
    ) -> AppointmentOut:
        appt = await self.repo.get_by_id(appointment_id)
        if not appt:
            raise NotFoundError(f"Appointment '{appointment_id}' not found")
        appt.status = payload.status
        await self.session.flush()
        items, _ = await self.repo.list_appointments(patient_id=appt.patient_id, page=1, page_size=50)
        for item in items:
            if item["id"] == appt.id:
                return AppointmentOut(**item)
        return AppointmentOut.model_validate(appt)
