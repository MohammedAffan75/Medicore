"""Appointment, Provider, and Department repository."""

from __future__ import annotations

from datetime import date, time
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Appointment, Department, Patient, Provider
from .base_repo import BaseRepository


class AppointmentRepository(BaseRepository[Appointment]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Appointment)

    async def list_departments(self) -> List[Dict[str, Any]]:
        stmt = (
            select(Department, func.count(Provider.id))
            .outerjoin(Provider, Provider.department_id == Department.id)
            .group_by(Department.id)
            .order_by(Department.name.asc())
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            {
                "id": dept.id,
                "name": dept.name,
                "location": dept.location,
                "contact_phone": dept.contact_phone,
                "provider_count": int(prov_count),
            }
            for dept, prov_count in rows
        ]

    async def list_providers(self, department_id: Optional[str] = None) -> List[Dict[str, Any]]:
        stmt = (
            select(Provider, Department.name)
            .outerjoin(Department, Provider.department_id == Department.id)
            .order_by(Provider.last_name.asc(), Provider.first_name.asc())
        )
        if department_id:
            stmt = stmt.where(Provider.department_id == department_id)
        rows = (await self.session.execute(stmt)).all()
        return [
            {
                "id": prov.id,
                "first_name": prov.first_name,
                "last_name": prov.last_name,
                "specialty": prov.specialty,
                "department_id": prov.department_id,
                "department_name": dept_name,
                "email": prov.email,
                "phone": prov.phone,
                "hire_date": prov.hire_date,
            }
            for prov, dept_name in rows
        ]

    async def is_provider_available(
        self,
        provider_id: str,
        appointment_date: date,
        start_time: time,
        end_time: time,
        exclude_appointment_id: Optional[str] = None,
    ) -> bool:
        conditions = [
            Appointment.provider_id == provider_id,
            Appointment.appointment_date == appointment_date,
            Appointment.status.notin_(["Cancelled", "No-Show"]),
            or_(
                and_(Appointment.start_time <= start_time, Appointment.end_time > start_time),
                and_(Appointment.start_time < end_time, Appointment.end_time >= end_time),
                and_(Appointment.start_time >= start_time, Appointment.end_time <= end_time),
            ),
        ]
        if exclude_appointment_id:
            conditions.append(Appointment.id != exclude_appointment_id)

        stmt = select(func.count(Appointment.id)).where(*conditions)
        conflict_count = int((await self.session.execute(stmt)).scalar_one())
        return conflict_count == 0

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
    ) -> Tuple[List[Dict[str, Any]], int]:
        filters = []
        if status:
            filters.append(Appointment.status == status)
        if department_id:
            filters.append(Appointment.department_id == department_id)
        if provider_id:
            filters.append(Appointment.provider_id == provider_id)
        if patient_id:
            filters.append(Appointment.patient_id == patient_id)
        if date_from:
            filters.append(Appointment.appointment_date >= date_from)
        if date_to:
            filters.append(Appointment.appointment_date <= date_to)
        if search:
            term = f"%{search.strip().lower()}%"
            filters.append(
                or_(
                    func.lower(Patient.first_name + " " + Patient.last_name).like(term),
                    func.lower(Provider.first_name + " " + Provider.last_name).like(term),
                    func.lower(func.coalesce(Appointment.reason, "")).like(term),
                )
            )

        count_stmt = (
            select(func.count(Appointment.id))
            .join(Patient, Appointment.patient_id == Patient.id)
            .join(Provider, Appointment.provider_id == Provider.id)
        )
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        offset = (page - 1) * page_size
        stmt = (
            select(Appointment, Patient, Provider, Department)
            .join(Patient, Appointment.patient_id == Patient.id)
            .join(Provider, Appointment.provider_id == Provider.id)
            .outerjoin(Department, Appointment.department_id == Department.id)
            .where(*filters)
            .order_by(desc(Appointment.appointment_date), Appointment.start_time.asc())
            .limit(page_size)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).all()
        items = [
            {
                "id": appt.id,
                "patient_id": appt.patient_id,
                "provider_id": appt.provider_id,
                "department_id": appt.department_id,
                "patient_name": f"{pat.first_name} {pat.last_name}",
                "provider_name": f"{prov.first_name} {prov.last_name}",
                "department_name": dept.name if dept else "Unassigned",
                "appointment_date": appt.appointment_date,
                "start_time": appt.start_time,
                "end_time": appt.end_time,
                "status": appt.status,
                "reason": appt.reason,
                "created_at": appt.created_at,
            }
            for appt, pat, prov, dept in rows
        ]
        return items, total
