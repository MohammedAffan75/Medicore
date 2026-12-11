"""Patient management API endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from ..dependencies import get_patient_service
from ...schemas import (
    PaginatedPatients,
    PatientCreate,
    PatientOut,
    PatientProfileOut,
    PatientUpdate,
)
from ...services import PatientService

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("", response_model=PaginatedPatients)
async def list_patients(
    search: Optional[str] = Query(None, description="Search by name, email, phone, or ID"),
    gender: Optional[str] = Query(None),
    blood_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: PatientService = Depends(get_patient_service),
) -> PaginatedPatients:
    return await service.list_patients(
        search=search,
        gender=gender,
        blood_type=blood_type,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
async def create_patient(
    payload: PatientCreate,
    service: PatientService = Depends(get_patient_service),
) -> PatientOut:
    return await service.create_patient(payload)


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(
    patient_id: str,
    service: PatientService = Depends(get_patient_service),
) -> PatientOut:
    return await service.get_patient(patient_id)


@router.get("/{patient_id}/profile", response_model=PatientProfileOut)
async def get_patient_profile(
    patient_id: str,
    service: PatientService = Depends(get_patient_service),
) -> PatientProfileOut:
    return await service.get_patient_profile(patient_id)


@router.patch("/{patient_id}", response_model=PatientOut)
async def update_patient(
    patient_id: str,
    payload: PatientUpdate,
    service: PatientService = Depends(get_patient_service),
) -> PatientOut:
    return await service.update_patient(patient_id, payload)


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(
    patient_id: str,
    service: PatientService = Depends(get_patient_service),
) -> Response:
    await service.delete_patient(patient_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
