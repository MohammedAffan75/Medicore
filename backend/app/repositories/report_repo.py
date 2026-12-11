"""Analytical reporting repository powering dashboards and clinical insights."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import Any, Dict, List

from sqlalchemy import case, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import db_manager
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
from .patient_repo import calculate_age


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _is_sqlite(self) -> bool:
        return self.session.bind is not None and self.session.bind.dialect.name == "sqlite"

    def _month_expr(self, col: Any) -> Any:
        if self._is_sqlite():
            return func.strftime("%Y-%m", col)
        return func.to_char(col, "YYYY-MM")

    async def get_dashboard_kpis(self) -> Dict[str, Any]:
        total_patients = int((await self.session.execute(select(func.count(Patient.id)))).scalar_one())
        total_providers = int((await self.session.execute(select(func.count(Provider.id)))).scalar_one())
        total_departments = int((await self.session.execute(select(func.count(Department.id)))).scalar_one())
        total_encounters = int((await self.session.execute(select(func.count(Encounter.id)))).scalar_one())
        total_prescriptions = int((await self.session.execute(select(func.count(Prescription.id)))).scalar_one())

        appt_rows = (
            await self.session.execute(
                select(Appointment.status, func.count(Appointment.id)).group_by(Appointment.status)
            )
        ).all()
        appt_counts = {status: int(cnt) for status, cnt in appt_rows}
        total_appts = sum(appt_counts.values())
        completed_appts = appt_counts.get("Completed", 0)
        scheduled_appts = appt_counts.get("Scheduled", 0)
        noshow_appts = appt_counts.get("No-Show", 0)
        cancelled_appts = appt_counts.get("Cancelled", 0)
        noshow_rate = round((noshow_appts / total_appts * 100.0), 2) if total_appts > 0 else 0.0

        total_billed = float(
            (
                await self.session.execute(
                    select(func.coalesce(func.sum(Invoice.total_amount), 0)).where(
                        Invoice.status != "Cancelled"
                    )
                )
            ).scalar_one()
        )
        total_collected = float(
            (
                await self.session.execute(
                    select(func.coalesce(func.sum(Payment.amount), 0))
                    .join(Invoice, Payment.invoice_id == Invoice.id)
                    .where(Invoice.status != "Cancelled")
                )
            ).scalar_one()
        )
        outstanding = max(0.0, total_billed - total_collected)
        collection_rate = round((total_collected / total_billed * 100.0), 2) if total_billed > 0 else 0.0

        return {
            "total_patients": total_patients,
            "total_providers": total_providers,
            "total_departments": total_departments,
            "total_appointments": total_appts,
            "completed_appointments": completed_appts,
            "scheduled_appointments": scheduled_appts,
            "noshow_appointments": noshow_appts,
            "cancelled_appointments": cancelled_appts,
            "noshow_rate_pct": noshow_rate,
            "total_encounters": total_encounters,
            "total_prescriptions": total_prescriptions,
            "total_billed": round(total_billed, 2),
            "total_collected": round(total_collected, 2),
            "outstanding_balance": round(outstanding, 2),
            "collection_rate_pct": collection_rate,
        }

    async def get_monthly_revenue(self) -> List[Dict[str, Any]]:
        m_expr = self._month_expr(Payment.payment_date)
        stmt = (
            select(
                m_expr.label("month"),
                func.coalesce(func.sum(Payment.amount), 0).label("revenue"),
                func.count(Payment.id).label("payment_count"),
            )
            .group_by(m_expr)
            .order_by(m_expr.asc())
        )
        rows = (await self.session.execute(stmt)).all()
        cumulative = 0.0
        result: List[Dict[str, Any]] = []
        for month, revenue, count in rows:
            if not month:
                continue
            rev_val = round(float(revenue), 2)
            cumulative = round(cumulative + rev_val, 2)
            result.append(
                {
                    "month": str(month),
                    "revenue": rev_val,
                    "cumulative_revenue": cumulative,
                    "payment_count": int(count),
                }
            )
        return result

    async def get_department_appointment_stats(self) -> List[Dict[str, Any]]:
        if self._is_sqlite():
            wait_expr = func.avg(
                func.julianday(Appointment.appointment_date)
                - func.julianday(func.date(Appointment.created_at))
            )
        else:
            wait_expr = func.avg(Appointment.appointment_date - func.date(Appointment.created_at))

        stmt = (
            select(
                Department.name,
                func.count(Appointment.id).label("total"),
                func.sum(case((Appointment.status == "Completed", 1), else_=0)).label("completed"),
                func.sum(case((Appointment.status == "Scheduled", 1), else_=0)).label("scheduled"),
                func.sum(case((Appointment.status == "No-Show", 1), else_=0)).label("noshow"),
                func.sum(case((Appointment.status == "Cancelled", 1), else_=0)).label("cancelled"),
                wait_expr.label("avg_wait"),
            )
            .join(Department, Appointment.department_id == Department.id)
            .group_by(Department.name)
            .order_by(desc(func.count(Appointment.id)))
        )
        rows = (await self.session.execute(stmt)).all()
        items: List[Dict[str, Any]] = []
        for dept_name, total, completed, scheduled, noshow, cancelled, avg_wait in rows:
            total_i = int(total or 0)
            noshow_i = int(noshow or 0)
            items.append(
                {
                    "department_name": dept_name,
                    "total_appointments": total_i,
                    "completed_count": int(completed or 0),
                    "scheduled_count": int(scheduled or 0),
                    "noshow_count": noshow_i,
                    "cancelled_count": int(cancelled or 0),
                    "noshow_rate_pct": round((noshow_i / total_i * 100.0), 2) if total_i else 0.0,
                    "avg_wait_days": round(float(avg_wait or 0.0), 1),
                }
            )
        return items

    async def get_demographics(self) -> Dict[str, Any]:
        gender_rows = (
            await self.session.execute(
                select(func.coalesce(Patient.gender, "Unspecified"), func.count(Patient.id))
                .group_by(Patient.gender)
                .order_by(desc(func.count(Patient.id)))
            )
        ).all()

        blood_rows = (
            await self.session.execute(
                select(func.coalesce(Patient.blood_type, "Unknown"), func.count(Patient.id))
                .group_by(Patient.blood_type)
                .order_by(desc(func.count(Patient.id)))
            )
        ).all()

        dobs = (await self.session.execute(select(Patient.dob))).scalars().all()
        buckets = Counter({"0-17": 0, "18-34": 0, "35-54": 0, "55-74": 0, "75+": 0})
        for dob in dobs:
            age = calculate_age(dob)
            if age < 18:
                buckets["0-17"] += 1
            elif age < 35:
                buckets["18-34"] += 1
            elif age < 55:
                buckets["35-54"] += 1
            elif age < 75:
                buckets["55-74"] += 1
            else:
                buckets["75+"] += 1

        return {
            "gender_distribution": [{"name": g, "count": int(c)} for g, c in gender_rows],
            "blood_type_distribution": [{"blood_type": b, "count": int(c)} for b, c in blood_rows],
            "age_groups": [{"group": k, "count": buckets[k]} for k in ["0-17", "18-34", "35-54", "55-74", "75+"]],
        }

    async def get_provider_utilization(self) -> List[Dict[str, Any]]:
        if self._is_sqlite():
            hours_expr = func.sum(
                (
                    func.strftime("%s", Appointment.end_time)
                    - func.strftime("%s", Appointment.start_time)
                )
                / 3600.0
            )
        else:
            hours_expr = func.sum(
                func.extract("epoch", Appointment.end_time - Appointment.start_time) / 3600.0
            )

        stmt = (
            select(
                Provider.id,
                Provider.first_name,
                Provider.last_name,
                Provider.specialty,
                func.coalesce(Department.name, "Unassigned").label("department_name"),
                func.count(Appointment.id).label("total_appts"),
                func.sum(case((Appointment.status == "Completed", 1), else_=0)).label("completed"),
                func.sum(case((Appointment.status == "No-Show", 1), else_=0)).label("noshow"),
                func.coalesce(
                    hours_expr.filter(Appointment.status != "Cancelled")
                    if not self._is_sqlite()
                    else func.sum(
                        case(
                            (
                                Appointment.status != "Cancelled",
                                (
                                    func.strftime("%s", Appointment.end_time)
                                    - func.strftime("%s", Appointment.start_time)
                                )
                                / 3600.0,
                            ),
                            else_=0.0,
                        )
                    ),
                    0.0,
                ).label("hours_booked"),
            )
            .outerjoin(Department, Provider.department_id == Department.id)
            .outerjoin(Appointment, Appointment.provider_id == Provider.id)
            .group_by(
                Provider.id,
                Provider.first_name,
                Provider.last_name,
                Provider.specialty,
                Department.name,
            )
        )
        rows = (await self.session.execute(stmt)).all()
        items: List[Dict[str, Any]] = []
        for pid, fn, ln, spec, dept_name, total, completed, noshow, hrs in rows:
            total_i = int(total or 0)
            noshow_i = int(noshow or 0)
            hrs_f = round(float(hrs or 0.0), 1)
            # Annual/multi-month utilization normalized against 160h/month * active months (~24) or raw capacity
            # Match query 10 metric normalized per active span (capped smoothly for visual clarity)
            util_pct = round((hrs_f / 160.0) * 100.0, 1)
            items.append(
                {
                    "provider_id": pid,
                    "provider_name": f"{fn} {ln}",
                    "department_name": dept_name,
                    "specialty": spec,
                    "total_appointments": total_i,
                    "completed_count": int(completed or 0),
                    "noshow_count": noshow_i,
                    "noshow_rate_pct": round((noshow_i / total_i * 100.0), 2) if total_i else 0.0,
                    "hours_booked": hrs_f,
                    "utilization_pct": util_pct,
                }
            )
        items.sort(key=lambda x: x["hours_booked"], reverse=True)
        return items

    async def get_diagnosis_revenue(self) -> List[Dict[str, Any]]:
        stmt = (
            select(
                func.coalesce(Diagnosis.category, "General").label("category"),
                func.count(func.distinct(Encounter.id)).label("encounter_count"),
                func.coalesce(func.sum(Invoice.total_amount), 0).label("total_billed"),
                func.coalesce(func.sum(Payment.amount), 0).label("total_paid"),
            )
            .join(EncounterDiagnosis, Diagnosis.code == EncounterDiagnosis.diagnosis_code)
            .join(Encounter, EncounterDiagnosis.encounter_id == Encounter.id)
            .join(Invoice, Invoice.encounter_id == Encounter.id)
            .outerjoin(Payment, Payment.invoice_id == Invoice.id)
            .where(EncounterDiagnosis.is_primary.is_(True))
            .group_by(Diagnosis.category)
            .order_by(desc(func.sum(Invoice.total_amount)))
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            {
                "category": cat,
                "encounter_count": int(cnt),
                "total_billed": round(float(billed), 2),
                "total_paid": round(float(paid), 2),
            }
            for cat, cnt, billed, paid in rows
        ]

    async def get_comorbidities(self, limit: int = 10) -> List[Dict[str, Any]]:
        ed1 = EncounterDiagnosis.__table__.alias("ed1")
        ed2 = EncounterDiagnosis.__table__.alias("ed2")
        d1 = Diagnosis.__table__.alias("d1")
        d2 = Diagnosis.__table__.alias("d2")

        stmt = (
            select(
                d1.c.code,
                d1.c.description,
                d2.c.code,
                d2.c.description,
                func.count().label("cnt"),
            )
            .select_from(
                ed1.join(
                    ed2,
                    (ed1.c.encounter_id == ed2.c.encounter_id)
                    & (ed1.c.is_primary.is_(True))
                    & (ed2.c.is_primary.is_(False)),
                )
                .join(d1, ed1.c.diagnosis_code == d1.c.code)
                .join(d2, ed2.c.diagnosis_code == d2.c.code)
            )
            .group_by(d1.c.code, d1.c.description, d2.c.code, d2.c.description)
            .order_by(desc(func.count()))
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            {
                "primary_code": c1,
                "primary_diagnosis": desc1,
                "secondary_code": c2,
                "secondary_diagnosis": desc2,
                "co_occurrence_count": int(cnt),
            }
            for c1, desc1, c2, desc2, cnt in rows
        ]

    async def get_top_department_medications(self, top_n: int = 5) -> List[Dict[str, Any]]:
        stmt = (
            select(
                Department.name,
                Medication.name,
                Medication.category,
                func.count(Prescription.id).label("rx_count"),
            )
            .join(Encounter, Prescription.encounter_id == Encounter.id)
            .join(Appointment, Encounter.appointment_id == Appointment.id)
            .join(Department, Appointment.department_id == Department.id)
            .join(Medication, Prescription.medication_id == Medication.id)
            .group_by(Department.name, Medication.name, Medication.category)
            .order_by(Department.name.asc(), desc(func.count(Prescription.id)))
        )
        rows = (await self.session.execute(stmt)).all()
        dept_buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for dept_name, med_name, med_cat, cnt in rows:
            if len(dept_buckets[dept_name]) < top_n:
                dept_buckets[dept_name].append(
                    {
                        "department_name": dept_name,
                        "medication_name": med_name,
                        "category": med_cat,
                        "prescription_count": int(cnt),
                        "rank": len(dept_buckets[dept_name]) + 1,
                    }
                )
        results: List[Dict[str, Any]] = []
        for dept_name in sorted(dept_buckets.keys()):
            results.extend(dept_buckets[dept_name])
        return results

    async def get_medication_categories(self) -> List[Dict[str, Any]]:
        stmt = (
            select(
                func.coalesce(Medication.category, "Other"),
                func.count(Prescription.id),
            )
            .join(Prescription, Prescription.medication_id == Medication.id)
            .group_by(Medication.category)
            .order_by(desc(func.count(Prescription.id)))
        )
        rows = (await self.session.execute(stmt)).all()
        return [{"category": cat, "prescription_count": int(cnt)} for cat, cnt in rows]

    async def get_operational_alerts(self) -> Dict[str, Any]:
        # 1. Providers with higher than average No-Show rates (Query 2)
        util = await self.get_provider_utilization()
        avg_noshow = (
            sum(p["noshow_rate_pct"] for p in util) / len(util) if util else 0.0
        )
        high_noshow_providers = [
            {
                "provider_name": p["provider_name"],
                "department_name": p["department_name"],
                "total_appointments": p["total_appointments"],
                "noshow_count": p["noshow_count"],
                "noshow_rate_pct": p["noshow_rate_pct"],
                "network_avg_pct": round(avg_noshow, 2),
            }
            for p in util
            if p["noshow_rate_pct"] > avg_noshow
        ]
        high_noshow_providers.sort(key=lambda x: x["noshow_rate_pct"], reverse=True)

        # 2. Patients with 3+ consecutive No-Show appointments (Query 4)
        appt_stmt = (
            select(
                Appointment.patient_id,
                Patient.first_name,
                Patient.last_name,
                Patient.phone,
                Appointment.appointment_date,
                Appointment.status,
            )
            .join(Patient, Appointment.patient_id == Patient.id)
            .order_by(Appointment.patient_id, Appointment.appointment_date.asc())
        )
        streak_patients: Dict[str, Dict[str, Any]] = {}
        current_pid = None
        streak = 0
        for pid, fn, ln, phone, adate, status in (await self.session.execute(appt_stmt)).all():
            if pid != current_pid:
                current_pid = pid
                streak = 0
            if status == "No-Show":
                streak += 1
                if streak >= 3 and pid not in streak_patients:
                    streak_patients[pid] = {
                        "patient_id": pid,
                        "patient_name": f"{fn} {ln}",
                        "phone": phone,
                        "consecutive_noshows": streak,
                        "last_noshow_date": adate.isoformat(),
                    }
                elif pid in streak_patients and streak > streak_patients[pid]["consecutive_noshows"]:
                    streak_patients[pid]["consecutive_noshows"] = streak
            else:
                streak = 0
        consecutive_noshow_patients = list(streak_patients.values())[:25]

        # 3. Potential medication category conflicts from different providers (Query 9)
        today = date.today()
        active_rx_stmt = (
            select(
                Prescription.patient_id,
                Patient.first_name,
                Patient.last_name,
                Prescription.provider_id,
                Provider.last_name,
                Medication.category,
                Medication.name,
            )
            .join(Patient, Prescription.patient_id == Patient.id)
            .join(Provider, Prescription.provider_id == Provider.id)
            .join(Medication, Prescription.medication_id == Medication.id)
            .where(or_(Prescription.end_date.is_(None), Prescription.end_date >= today))
        )
        pat_cat_map: Dict[tuple, List[tuple]] = defaultdict(list)
        for pid, pfn, pln, provid, prov_ln, cat, med_name in (
            await self.session.execute(active_rx_stmt)
        ).all():
            if cat:
                pat_cat_map[(pid, f"{pfn} {pln}", cat)].append((provid, prov_ln, med_name))

        med_conflicts: List[Dict[str, Any]] = []
        seen_pairs = set()
        for (pid, pname, cat), entries in pat_cat_map.items():
            if len(entries) < 2:
                continue
            for i in range(len(entries)):
                for j in range(i + 1, len(entries)):
                    p1, pln1, m1 = entries[i]
                    p2, pln2, m2 = entries[j]
                    if p1 != p2 and m1 != m2:
                        sig = (pid, cat, tuple(sorted([m1, m2])))
                        if sig not in seen_pairs:
                            seen_pairs.add(sig)
                            med_conflicts.append(
                                {
                                    "patient_id": pid,
                                    "patient_name": pname,
                                    "category": cat,
                                    "med1": m1,
                                    "med2": m2,
                                    "provider1": f"Dr. {pln1}",
                                    "provider2": f"Dr. {pln2}",
                                }
                            )
                        if len(med_conflicts) >= 25:
                            break
                if len(med_conflicts) >= 25:
                    break
            if len(med_conflicts) >= 25:
                break

        # 4. Patients visiting > 3 departments (Query 7)
        multi_dept_stmt = (
            select(
                Patient.id,
                Patient.first_name,
                Patient.last_name,
                func.count(func.distinct(Appointment.department_id)).label("dept_cnt"),
            )
            .join(Appointment, Appointment.patient_id == Patient.id)
            .group_by(Patient.id, Patient.first_name, Patient.last_name)
            .having(func.count(func.distinct(Appointment.department_id)) > 3)
            .order_by(desc(func.count(func.distinct(Appointment.department_id))))
            .limit(25)
        )
        multi_department_patients = [
            {"patient_id": pid, "patient_name": f"{fn} {ln}", "departments_visited": int(cnt)}
            for pid, fn, ln, cnt in (await self.session.execute(multi_dept_stmt)).all()
        ]

        # 5. Top overdue invoices
        overdue_stmt = (
            select(Invoice, Patient)
            .join(Patient, Invoice.patient_id == Patient.id)
            .where(Invoice.status.in_(["Unpaid", "Partially Paid"]), Invoice.due_date < today)
            .order_by(desc(Invoice.total_amount))
            .limit(15)
        )
        overdue_invoices = [
            {
                "invoice_id": inv.id,
                "patient_id": pat.id,
                "patient_name": f"{pat.first_name} {pat.last_name}",
                "due_date": inv.due_date.isoformat(),
                "total_amount": float(inv.total_amount),
                "status": inv.status,
            }
            for inv, pat in (await self.session.execute(overdue_stmt)).all()
        ]

        return {
            "high_noshow_providers": high_noshow_providers[:12],
            "consecutive_noshow_patients": consecutive_noshow_patients,
            "medication_conflicts": med_conflicts,
            "multi_department_patients": multi_department_patients,
            "overdue_invoices": overdue_invoices,
        }

    async def get_database_overview(self) -> Dict[str, Any]:
        models = [
            ("departments", Department),
            ("providers", Provider),
            ("patients", Patient),
            ("appointments", Appointment),
            ("encounters", Encounter),
            ("diagnoses", Diagnosis),
            ("encounter_diagnoses", EncounterDiagnosis),
            ("medications", Medication),
            ("prescriptions", Prescription),
            ("invoices", Invoice),
            ("payments", Payment),
            ("audit_logs", AuditLog),
        ]
        tables: List[Dict[str, Any]] = []
        for table_name, model in models:
            cnt = int((await self.session.execute(select(func.count()).select_from(model))).scalar_one())
            tables.append({"table_name": table_name, "row_count": cnt})

        audit_stmt = select(AuditLog).order_by(desc(AuditLog.changed_at)).limit(20)
        audits = [
            {
                "id": a.id,
                "table_name": a.table_name,
                "record_id": a.record_id,
                "action": a.action,
                "changed_at": a.changed_at.isoformat(),
                "changed_by": a.changed_by,
            }
            for a in (await self.session.execute(audit_stmt)).scalars().all()
        ]

        return {
            "dialect": db_manager.dialect,
            "fallback_active": db_manager.fallback_active,
            "tables": tables,
            "recent_audit_logs": audits,
        }
