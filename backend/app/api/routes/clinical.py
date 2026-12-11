"""Clinical encounters, diagnoses, medications, and prescriptions API endpoints."""

from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query, status

from ..dependencies import get_encounter_service
from ...schemas import (
    DiagnosisOut,
    EncounterCreate,
    EncounterOut,
    MedicationOut,
    PrescriptionCreate,
    PrescriptionOut,
)
from ...services import EncounterService

router = APIRouter(prefix="/clinical", tags=["Clinical"])


@router.get("/diagnoses", response_model=List[DiagnosisOut])
async def list_diagnoses(
    category: Optional[str] = Query(None),
    service: EncounterService = Depends(get_encounter_service),
) -> List[DiagnosisOut]:
    return await service.list_diagnoses(category=category)


@router.get("/medications", response_model=List[MedicationOut])
async def list_medications(
    category: Optional[str] = Query(None),
    service: EncounterService = Depends(get_encounter_service),
) -> List[MedicationOut]:
    return await service.list_medications(category=category)


@router.get("/encounters")
async def list_encounters(
    patient_id: Optional[str] = Query(None),
    provider_id: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: EncounterService = Depends(get_encounter_service),
) -> Dict[str, object]:
    return await service.list_encounters(
        patient_id=patient_id, provider_id=provider_id, page=page, page_size=page_size
    )


@router.post("/encounters", response_model=EncounterOut, status_code=status.HTTP_201_CREATED)
async def create_encounter(
    payload: EncounterCreate,
    service: EncounterService = Depends(get_encounter_service),
) -> EncounterOut:
    return await service.create_encounter(payload)


@router.get("/prescriptions")
async def list_prescriptions(
    patient_id: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    active_only: bool = Query(False),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    service: EncounterService = Depends(get_encounter_service),
) -> Dict[str, object]:
    return await service.list_prescriptions(
        patient_id=patient_id,
        category=category,
        active_only=active_only,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("/prescriptions", response_model=PrescriptionOut, status_code=status.HTTP_201_CREATED)
async def create_prescription(
    payload: PrescriptionCreate,
    service: EncounterService = Depends(get_encounter_service),
) -> PrescriptionOut:
    return await service.create_prescription(payload)
