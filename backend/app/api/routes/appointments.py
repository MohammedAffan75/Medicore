"""Appointments, Providers, and Departments API endpoints."""

from __future__ import annotations

from datetime import date, time
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from ..dependencies import get_appointment_service
from ...schemas import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentStatusUpdate,
    AvailabilityResponse,
    DepartmentOut,
    PaginatedAppointments,
    ProviderCreate,
    ProviderOut,
)
from ...services import AppointmentService

router = APIRouter(tags=["Scheduling"])


@router.get("/departments", response_model=List[DepartmentOut])
async def list_departments(
    service: AppointmentService = Depends(get_appointment_service),
) -> List[DepartmentOut]:
    return await service.list_departments()


@router.get("/providers", response_model=List[ProviderOut])
async def list_providers(
    department_id: Optional[str] = Query(None),
    service: AppointmentService = Depends(get_appointment_service),
) -> List[ProviderOut]:
    return await service.list_providers(department_id=department_id)


@router.post("/providers", response_model=ProviderOut, status_code=status.HTTP_201_CREATED)
async def create_provider(
    payload: ProviderCreate,
    service: AppointmentService = Depends(get_appointment_service),
) -> ProviderOut:
    return await service.create_provider(payload)


@router.get("/providers/{provider_id}/availability", response_model=AvailabilityResponse)
async def check_provider_availability(
    provider_id: str,
    appointment_date: date = Query(...),
    start_time: time = Query(...),
    end_time: time = Query(...),
    service: AppointmentService = Depends(get_appointment_service),
) -> AvailabilityResponse:
    return await service.check_availability(provider_id, appointment_date, start_time, end_time)


@router.get("/appointments", response_model=PaginatedAppointments)
async def list_appointments(
    status_filter: Optional[str] = Query(None, alias="status"),
    department_id: Optional[str] = Query(None),
    provider_id: Optional[str] = Query(None),
    patient_id: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    service: AppointmentService = Depends(get_appointment_service),
) -> PaginatedAppointments:
    return await service.list_appointments(
        status=status_filter,
        department_id=department_id,
        provider_id=provider_id,
        patient_id=patient_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("/appointments", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
async def create_appointment(
    payload: AppointmentCreate,
    service: AppointmentService = Depends(get_appointment_service),
) -> AppointmentOut:
    return await service.schedule_appointment(payload)


@router.patch("/appointments/{appointment_id}/status", response_model=AppointmentOut)
async def update_appointment_status(
    appointment_id: str,
    payload: AppointmentStatusUpdate,
    service: AppointmentService = Depends(get_appointment_service),
) -> AppointmentOut:
    return await service.update_status(appointment_id, payload)
