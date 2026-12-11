"""Encounter, Diagnosis, Medication, and Prescription repository."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import (
    Diagnosis,
    Encounter,
    EncounterDiagnosis,
    Medication,
    Patient,
    Prescription,
    Provider,
)
from .base_repo import BaseRepository


class EncounterRepository(BaseRepository[Encounter]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Encounter)

    async def list_diagnoses(self, category: Optional[str] = None) -> List[Diagnosis]:
        stmt = select(Diagnosis).order_by(Diagnosis.code.asc())
        if category:
            stmt = stmt.where(Diagnosis.category == category)
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_medications(self, category: Optional[str] = None) -> List[Medication]:
        stmt = select(Medication).order_by(Medication.name.asc())
        if category:
            stmt = stmt.where(Medication.category == category)
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_encounters(
        self,
        *,
        patient_id: Optional[str] = None,
        provider_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        filters = []
        if patient_id:
            filters.append(Encounter.patient_id == patient_id)
        if provider_id:
            filters.append(Encounter.provider_id == provider_id)

        count_stmt = select(func.count(Encounter.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        offset = (page - 1) * page_size
        stmt = (
            select(Encounter, Patient, Provider)
            .join(Patient, Encounter.patient_id == Patient.id)
            .join(Provider, Encounter.provider_id == Provider.id)
            .where(*filters)
            .order_by(desc(Encounter.encounter_date))
            .limit(page_size)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).all()
        enc_ids = [enc.id for enc, _, _ in rows]

        diag_map: Dict[str, List[Dict[str, Any]]] = {}
        if enc_ids:
            diag_stmt = (
                select(EncounterDiagnosis, Diagnosis)
                .join(Diagnosis, EncounterDiagnosis.diagnosis_code == Diagnosis.code)
                .where(EncounterDiagnosis.encounter_id.in_(enc_ids))
            )
            for ed, diag in (await self.session.execute(diag_stmt)).all():
                diag_map.setdefault(ed.encounter_id, []).append(
                    {
                        "diagnosis_code": diag.code,
                        "description": diag.description,
                        "category": diag.category,
                        "is_primary": ed.is_primary,
                    }
                )

        items = [
            {
                "id": enc.id,
                "appointment_id": enc.appointment_id,
                "patient_id": enc.patient_id,
                "provider_id": enc.provider_id,
                "patient_name": f"{pat.first_name} {pat.last_name}",
                "provider_name": f"{prov.first_name} {prov.last_name}",
                "encounter_date": enc.encounter_date,
                "notes": enc.notes,
                "diagnoses": diag_map.get(enc.id, []),
                "created_at": enc.created_at,
            }
            for enc, pat, prov in rows
        ]
        return items, total

    async def create_encounter(
        self,
        *,
        patient_id: str,
        provider_id: str,
        appointment_id: Optional[str],
        encounter_date: Optional[datetime],
        notes: Optional[str],
        diagnosis_items: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        enc = Encounter(
            patient_id=patient_id,
            provider_id=provider_id,
            appointment_id=appointment_id,
            encounter_date=encounter_date or datetime.now(timezone.utc),
            notes=notes,
        )
        self.session.add(enc)
        await self.session.flush()

        for item in diagnosis_items:
            self.session.add(
                EncounterDiagnosis(
                    encounter_id=enc.id,
                    diagnosis_code=item["diagnosis_code"],
                    is_primary=bool(item.get("is_primary", False)),
                )
            )
        await self.session.flush()
        await self.session.refresh(enc)

        pat = (await self.session.execute(select(Patient).where(Patient.id == patient_id))).scalar_one()
        prov = (await self.session.execute(select(Provider).where(Provider.id == provider_id))).scalar_one()
        return {
            "id": enc.id,
            "appointment_id": enc.appointment_id,
            "patient_id": enc.patient_id,
            "provider_id": enc.provider_id,
            "patient_name": f"{pat.first_name} {pat.last_name}",
            "provider_name": f"{prov.first_name} {prov.last_name}",
            "encounter_date": enc.encounter_date,
            "notes": enc.notes,
            "diagnoses": diagnosis_items,
            "created_at": enc.created_at,
        }

    async def list_prescriptions(
        self,
        *,
        patient_id: Optional[str] = None,
        category: Optional[str] = None,
        active_only: bool = False,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[Dict[str, Any]], int]:
        filters = []
        if patient_id:
            filters.append(Prescription.patient_id == patient_id)
        if category:
            filters.append(Medication.category == category)
        if active_only:
            today = date.today()
            filters.append(or_(Prescription.end_date.is_(None), Prescription.end_date >= today))
        if search:
            term = f"%{search.strip().lower()}%"
            filters.append(
                or_(
                    func.lower(Patient.first_name + " " + Patient.last_name).like(term),
                    func.lower(Medication.name).like(term),
                    func.lower(Provider.first_name + " " + Provider.last_name).like(term),
                )
            )

        count_stmt = (
            select(func.count(Prescription.id))
            .join(Patient, Prescription.patient_id == Patient.id)
            .join(Provider, Prescription.provider_id == Provider.id)
            .join(Medication, Prescription.medication_id == Medication.id)
        )
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        offset = (page - 1) * page_size
        stmt = (
            select(Prescription, Patient, Provider, Medication)
            .join(Patient, Prescription.patient_id == Patient.id)
            .join(Provider, Prescription.provider_id == Provider.id)
            .join(Medication, Prescription.medication_id == Medication.id)
            .where(*filters)
            .order_by(desc(Prescription.start_date))
            .limit(page_size)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).all()
        items = [
            {
                "id": rx.id,
                "encounter_id": rx.encounter_id,
                "patient_id": rx.patient_id,
                "provider_id": rx.provider_id,
                "medication_id": rx.medication_id,
                "patient_name": f"{pat.first_name} {pat.last_name}",
                "provider_name": f"{prov.first_name} {prov.last_name}",
                "medication_name": med.name,
                "medication_category": med.category,
                "dosage": rx.dosage,
                "frequency": rx.frequency,
                "start_date": rx.start_date,
                "end_date": rx.end_date,
                "refills": rx.refills,
                "instructions": rx.instructions,
            }
            for rx, pat, prov, med in rows
        ]
        return items, total
