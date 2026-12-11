"""Patient and AuditLog repository."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import String, cast, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import (
    Appointment,
    AuditLog,
    Department,
    Diagnosis,
    Encounter,
    EncounterDiagnosis,
    Invoice,
    Medication,
    Patient,
    Payment,
    Prescription,
    Provider,
)
from .base_repo import BaseRepository


def _serialize_patient(patient: Patient) -> Dict[str, Any]:
    return {
        "id": patient.id,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "dob": patient.dob.isoformat() if patient.dob else None,
        "gender": patient.gender,
        "blood_type": patient.blood_type,
        "phone": patient.phone,
        "email": patient.email,
        "address": patient.address,
    }


def calculate_age(dob: date) -> int:
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class PatientRepository(BaseRepository[Patient]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Patient)

    async def get_by_email(self, email: str) -> Optional[Patient]:
        stmt = select(Patient).where(func.lower(Patient.email) == email.lower())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def search_patients(
        self,
        *,
        search: Optional[str] = None,
        gender: Optional[str] = None,
        blood_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        filters = []
        if search:
            term = f"%{search.strip().lower()}%"
            filters.append(
                or_(
                    func.lower(Patient.first_name).like(term),
                    func.lower(Patient.last_name).like(term),
                    func.lower(Patient.first_name + " " + Patient.last_name).like(term),
                    func.lower(func.coalesce(Patient.email, "")).like(term),
                    func.lower(func.coalesce(Patient.phone, "")).like(term),
                    cast(Patient.id, String).like(term),
                )
            )
        if gender:
            filters.append(Patient.gender == gender)
        if blood_type:
            filters.append(Patient.blood_type == blood_type)

        count_stmt = select(func.count(Patient.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        offset = (page - 1) * page_size
        stmt = (
            select(Patient)
            .where(*filters)
            .order_by(Patient.last_name.asc(), Patient.first_name.asc())
            .limit(page_size)
            .offset(offset)
        )
        patients = list((await self.session.execute(stmt)).scalars().all())
        if not patients:
            return [], total

        patient_ids = [p.id for p in patients]

        # Batch outstanding balances (total billed - total paid)
        billed_stmt = (
            select(Invoice.patient_id, func.coalesce(func.sum(Invoice.total_amount), 0))
            .where(Invoice.patient_id.in_(patient_ids), Invoice.status != "Cancelled")
            .group_by(Invoice.patient_id)
        )
        billed_map = {
            pid: Decimal(str(amt)) for pid, amt in (await self.session.execute(billed_stmt)).all()
        }

        paid_stmt = (
            select(Invoice.patient_id, func.coalesce(func.sum(Payment.amount), 0))
            .join(Payment, Payment.invoice_id == Invoice.id)
            .where(Invoice.patient_id.in_(patient_ids), Invoice.status != "Cancelled")
            .group_by(Invoice.patient_id)
        )
        paid_map = {
            pid: Decimal(str(amt)) for pid, amt in (await self.session.execute(paid_stmt)).all()
        }

        enc_stmt = (
            select(Encounter.patient_id, func.max(Encounter.encounter_date))
            .where(Encounter.patient_id.in_(patient_ids))
            .group_by(Encounter.patient_id)
        )
        last_enc_map = {pid: dt for pid, dt in (await self.session.execute(enc_stmt)).all()}

        results: List[Dict[str, Any]] = []
        for p in patients:
            balance = max(Decimal("0.00"), billed_map.get(p.id, Decimal("0.00")) - paid_map.get(p.id, Decimal("0.00")))
            results.append(
                {
                    "id": p.id,
                    "first_name": p.first_name,
                    "last_name": p.last_name,
                    "dob": p.dob,
                    "age": calculate_age(p.dob),
                    "gender": p.gender,
                    "blood_type": p.blood_type,
                    "phone": p.phone,
                    "email": p.email,
                    "address": p.address,
                    "outstanding_balance": balance,
                    "last_encounter_date": last_enc_map.get(p.id),
                    "created_at": p.created_at,
                    "updated_at": p.updated_at,
                }
            )
        return results, total

    async def get_outstanding_balance(self, patient_id: str) -> Decimal:
        billed = (
            await self.session.execute(
                select(func.coalesce(func.sum(Invoice.total_amount), 0)).where(
                    Invoice.patient_id == patient_id, Invoice.status != "Cancelled"
                )
            )
        ).scalar_one()
        paid = (
            await self.session.execute(
                select(func.coalesce(func.sum(Payment.amount), 0))
                .join(Invoice, Payment.invoice_id == Invoice.id)
                .where(Invoice.patient_id == patient_id, Invoice.status != "Cancelled")
            )
        ).scalar_one()
        return max(Decimal("0.00"), Decimal(str(billed)) - Decimal(str(paid)))

    async def create_with_audit(self, patient: Patient, changed_by: str = "api_user") -> Patient:
        self.session.add(patient)
        await self.session.flush()
        await self.session.refresh(patient)
        return patient

    async def update_with_audit(
        self, patient: Patient, updates: Dict[str, Any], changed_by: str = "api_user"
    ) -> Patient:
        old_data = _serialize_patient(patient)
        for key, value in updates.items():
            setattr(patient, key, value)
        patient.updated_at = datetime.now(timezone.utc)
        await self.session.flush()
        await self.session.refresh(patient)
        new_data = _serialize_patient(patient)

        # In PostgreSQL, trg_audit_patient_updates also inserts on UPDATE; on SQLite we write explicitly.
        if self.session.bind is not None and self.session.bind.dialect.name != "postgresql":
            self.session.add(
                AuditLog(
                    table_name="patients",
                    record_id=patient.id,
                    action="UPDATE",
                    old_data=old_data,
                    new_data=new_data,
                    changed_by=changed_by,
                )
            )
            await self.session.flush()
        return patient

    async def delete_with_audit(self, patient: Patient, changed_by: str = "api_user") -> None:
        old_data = _serialize_patient(patient)
        pid = patient.id
        await self.session.delete(patient)
        self.session.add(
            AuditLog(
                table_name="patients",
                record_id=pid,
                action="DELETE",
                old_data=old_data,
                new_data=None,
                changed_by=changed_by,
            )
        )
        await self.session.flush()

    async def get_profile(self, patient_id: str) -> Optional[Dict[str, Any]]:
        patient = await self.get_by_id(patient_id)
        if not patient:
            return None

        balance = await self.get_outstanding_balance(patient_id)

        appt_stmt = (
            select(Appointment, Provider, Department)
            .join(Provider, Appointment.provider_id == Provider.id)
            .outerjoin(Department, Appointment.department_id == Department.id)
            .where(Appointment.patient_id == patient_id)
            .order_by(desc(Appointment.appointment_date), desc(Appointment.start_time))
        )
        appts = [
            {
                "id": a.id,
                "appointment_date": a.appointment_date.isoformat(),
                "start_time": a.start_time.strftime("%H:%M"),
                "end_time": a.end_time.strftime("%H:%M"),
                "status": a.status,
                "reason": a.reason,
                "provider_name": f"{prov.first_name} {prov.last_name}",
                "department_name": dept.name if dept else "Unassigned",
            }
            for a, prov, dept in (await self.session.execute(appt_stmt)).all()
        ]

        enc_stmt = (
            select(Encounter, Provider)
            .join(Provider, Encounter.provider_id == Provider.id)
            .where(Encounter.patient_id == patient_id)
            .order_by(desc(Encounter.encounter_date))
        )
        enc_rows = (await self.session.execute(enc_stmt)).all()
        enc_ids = [enc.id for enc, _ in enc_rows]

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
                        "code": diag.code,
                        "description": diag.description,
                        "category": diag.category,
                        "is_primary": ed.is_primary,
                    }
                )

        encounters = [
            {
                "id": enc.id,
                "encounter_date": enc.encounter_date.isoformat(),
                "provider_name": f"{prov.first_name} {prov.last_name}",
                "notes": enc.notes,
                "diagnoses": diag_map.get(enc.id, []),
            }
            for enc, prov in enc_rows
        ]

        rx_stmt = (
            select(Prescription, Medication, Provider)
            .join(Medication, Prescription.medication_id == Medication.id)
            .join(Provider, Prescription.provider_id == Provider.id)
            .where(Prescription.patient_id == patient_id)
            .order_by(desc(Prescription.start_date))
        )
        today = date.today()
        prescriptions = []
        active_rx_count = 0
        for rx, med, prov in (await self.session.execute(rx_stmt)).all():
            is_active = rx.end_date is None or rx.end_date >= today
            if is_active:
                active_rx_count += 1
            prescriptions.append(
                {
                    "id": rx.id,
                    "medication_name": med.name,
                    "brand_name": med.brand_name,
                    "category": med.category,
                    "dosage_form": med.dosage_form,
                    "dosage": rx.dosage,
                    "frequency": rx.frequency,
                    "start_date": rx.start_date.isoformat(),
                    "end_date": rx.end_date.isoformat() if rx.end_date else None,
                    "refills": rx.refills,
                    "instructions": rx.instructions,
                    "prescribed_by": f"{prov.first_name} {prov.last_name}",
                    "is_active": is_active,
                }
            )

        inv_stmt = (
            select(Invoice)
            .where(Invoice.patient_id == patient_id)
            .order_by(desc(Invoice.issue_date))
        )
        invoices_rows = list((await self.session.execute(inv_stmt)).scalars().all())
        inv_ids = [inv.id for inv in invoices_rows]
        pay_map: Dict[str, Decimal] = {}
        if inv_ids:
            pay_stmt = (
                select(Payment.invoice_id, func.coalesce(func.sum(Payment.amount), 0))
                .where(Payment.invoice_id.in_(inv_ids))
                .group_by(Payment.invoice_id)
            )
            pay_map = {iid: Decimal(str(amt)) for iid, amt in (await self.session.execute(pay_stmt)).all()}

        invoices = [
            {
                "id": inv.id,
                "issue_date": inv.issue_date.isoformat(),
                "due_date": inv.due_date.isoformat(),
                "total_amount": float(inv.total_amount),
                "paid_amount": float(pay_map.get(inv.id, Decimal("0.00"))),
                "status": inv.status,
            }
            for inv in invoices_rows
        ]

        audit_stmt = (
            select(AuditLog)
            .where(AuditLog.table_name == "patients", AuditLog.record_id == patient_id)
            .order_by(desc(AuditLog.changed_at))
            .limit(25)
        )
        audit_logs = list((await self.session.execute(audit_stmt)).scalars().all())

        last_enc_dt = enc_rows[0][0].encounter_date if enc_rows else None
        patient_out = {
            "id": patient.id,
            "first_name": patient.first_name,
            "last_name": patient.last_name,
            "dob": patient.dob,
            "age": calculate_age(patient.dob),
            "gender": patient.gender,
            "blood_type": patient.blood_type,
            "phone": patient.phone,
            "email": patient.email,
            "address": patient.address,
            "outstanding_balance": balance,
            "last_encounter_date": last_enc_dt,
            "created_at": patient.created_at,
            "updated_at": patient.updated_at,
        }

        return {
            "patient": patient_out,
            "appointment_count": len(appts),
            "encounter_count": len(encounters),
            "active_prescription_count": active_rx_count,
            "appointments": appts,
            "encounters": encounters,
            "prescriptions": prescriptions,
            "invoices": invoices,
            "audit_logs": audit_logs,
        }
