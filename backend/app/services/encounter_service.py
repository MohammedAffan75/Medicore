"""Clinical encounters, diagnoses, and prescriptions service."""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.exceptions import NotFoundError, ValidationError
from ..models import Diagnosis, Encounter, Medication, Patient, Prescription, Provider
from ..repositories import EncounterRepository
from ..schemas import (
    DiagnosisOut,
    EncounterCreate,
    EncounterOut,
    MedicationOut,
    PrescriptionCreate,
    PrescriptionOut,
)


class EncounterService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = EncounterRepository(session)

    async def list_diagnoses(self, category: Optional[str] = None) -> List[DiagnosisOut]:
        return [DiagnosisOut.model_validate(d) for d in await self.repo.list_diagnoses(category)]

    async def list_medications(self, category: Optional[str] = None) -> List[MedicationOut]:
        return [MedicationOut.model_validate(m) for m in await self.repo.list_medications(category)]

    async def list_encounters(
        self,
        *,
        patient_id: Optional[str] = None,
        provider_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, object]:
        rows, total = await self.repo.list_encounters(
            patient_id=patient_id, provider_id=provider_id, page=page, page_size=page_size
        )
        return {
            "items": [EncounterOut(**r) for r in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, math.ceil(total / page_size)) if total else 1,
        }

    async def create_encounter(self, payload: EncounterCreate) -> EncounterOut:
        pat = (
            await self.session.execute(select(Patient).where(Patient.id == payload.patient_id))
        ).scalar_one_or_none()
        if not pat:
            raise NotFoundError(f"Patient '{payload.patient_id}' not found")

        prov = (
            await self.session.execute(select(Provider).where(Provider.id == payload.provider_id))
        ).scalar_one_or_none()
        if not prov:
            raise NotFoundError(f"Provider '{payload.provider_id}' not found")

        diag_items = []
        for item in payload.diagnosis_codes:
            diag = (
                await self.session.execute(
                    select(Diagnosis).where(Diagnosis.code == item.diagnosis_code)
                )
            ).scalar_one_or_none()
            if not diag:
                raise NotFoundError(f"Diagnosis code '{item.diagnosis_code}' not found")
            diag_items.append(
                {
                    "diagnosis_code": diag.code,
                    "description": diag.description,
                    "category": diag.category,
                    "is_primary": item.is_primary,
                }
            )

        data = await self.repo.create_encounter(
            patient_id=payload.patient_id,
            provider_id=payload.provider_id,
            appointment_id=payload.appointment_id,
            encounter_date=payload.encounter_date,
            notes=payload.notes,
            diagnosis_items=diag_items,
        )
        return EncounterOut(**data)

    async def list_prescriptions(
        self,
        *,
        patient_id: Optional[str] = None,
        category: Optional[str] = None,
        active_only: bool = False,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Dict[str, object]:
        rows, total = await self.repo.list_prescriptions(
            patient_id=patient_id,
            category=category,
            active_only=active_only,
            search=search,
            page=page,
            page_size=page_size,
        )
        return {
            "items": [PrescriptionOut(**r) for r in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": max(1, math.ceil(total / page_size)) if total else 1,
        }

    async def create_prescription(self, payload: PrescriptionCreate) -> PrescriptionOut:
        if payload.end_date and payload.end_date < payload.start_date:
            raise ValidationError("end_date cannot be earlier than start_date")

        enc = (
            await self.session.execute(select(Encounter).where(Encounter.id == payload.encounter_id))
        ).scalar_one_or_none()
        if not enc:
            raise NotFoundError(f"Encounter '{payload.encounter_id}' not found")

        med = (
            await self.session.execute(select(Medication).where(Medication.id == payload.medication_id))
        ).scalar_one_or_none()
        if not med:
            raise NotFoundError(f"Medication '{payload.medication_id}' not found")

        rx = Prescription(
            encounter_id=payload.encounter_id,
            patient_id=payload.patient_id,
            provider_id=payload.provider_id,
            medication_id=payload.medication_id,
            dosage=payload.dosage,
            frequency=payload.frequency,
            start_date=payload.start_date,
            end_date=payload.end_date,
            refills=payload.refills,
            instructions=payload.instructions,
        )
        self.session.add(rx)
        await self.session.flush()
        await self.session.refresh(rx)

        pat = (
            await self.session.execute(select(Patient).where(Patient.id == payload.patient_id))
        ).scalar_one()
        prov = (
            await self.session.execute(select(Provider).where(Provider.id == payload.provider_id))
        ).scalar_one()

        return PrescriptionOut(
            id=rx.id,
            encounter_id=rx.encounter_id,
            patient_id=rx.patient_id,
            provider_id=rx.provider_id,
            medication_id=rx.medication_id,
            patient_name=f"{pat.first_name} {pat.last_name}",
            provider_name=f"{prov.first_name} {prov.last_name}",
            medication_name=med.name,
            medication_category=med.category,
            dosage=rx.dosage,
            frequency=rx.frequency,
            start_date=rx.start_date,
            end_date=rx.end_date,
            refills=rx.refills,
            instructions=rx.instructions,
        )
