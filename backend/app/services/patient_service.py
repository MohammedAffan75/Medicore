"""Patient business logic service."""

from __future__ import annotations

import math
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from ..core.exceptions import ConflictError, NotFoundError
from ..models import Patient
from ..repositories import PatientRepository
from ..schemas import PaginatedPatients, PatientCreate, PatientOut, PatientProfileOut, PatientUpdate


class PatientService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = PatientRepository(session)

    async def list_patients(
        self,
        *,
        search: Optional[str] = None,
        gender: Optional[str] = None,
        blood_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedPatients:
        rows, total = await self.repo.search_patients(
            search=search,
            gender=gender,
            blood_type=blood_type,
            page=page,
            page_size=page_size,
        )
        pages = max(1, math.ceil(total / page_size)) if total else 1
        return PaginatedPatients(
            items=[PatientOut(**r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    async def get_patient(self, patient_id: str) -> PatientOut:
        profile = await self.repo.get_profile(patient_id)
        if not profile:
            raise NotFoundError(f"Patient '{patient_id}' not found")
        return PatientOut(**profile["patient"])

    async def get_patient_profile(self, patient_id: str) -> PatientProfileOut:
        profile = await self.repo.get_profile(patient_id)
        if not profile:
            raise NotFoundError(f"Patient '{patient_id}' not found")
        return PatientProfileOut(**profile)

    async def create_patient(self, payload: PatientCreate) -> PatientOut:
        if payload.email:
            existing = await self.repo.get_by_email(str(payload.email))
            if existing:
                raise ConflictError(f"Patient with email '{payload.email}' already exists")

        patient = Patient(
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            dob=payload.dob,
            gender=payload.gender,
            blood_type=payload.blood_type,
            phone=payload.phone,
            email=str(payload.email) if payload.email else None,
            address=payload.address,
        )
        created = await self.repo.create_with_audit(patient)
        return await self.get_patient(created.id)

    async def update_patient(self, patient_id: str, payload: PatientUpdate) -> PatientOut:
        patient = await self.repo.get_by_id(patient_id)
        if not patient:
            raise NotFoundError(f"Patient '{patient_id}' not found")

        updates: Dict[str, Any] = payload.model_dump(exclude_unset=True)
        if "email" in updates and updates["email"]:
            existing = await self.repo.get_by_email(str(updates["email"]))
            if existing and existing.id != patient_id:
                raise ConflictError(f"Email '{updates['email']}' is already assigned to another patient")
            updates["email"] = str(updates["email"])

        await self.repo.update_with_audit(patient, updates)
        return await self.get_patient(patient_id)

    async def delete_patient(self, patient_id: str) -> None:
        patient = await self.repo.get_by_id(patient_id)
        if not patient:
            raise NotFoundError(f"Patient '{patient_id}' not found")
        await self.repo.delete_with_audit(patient)
