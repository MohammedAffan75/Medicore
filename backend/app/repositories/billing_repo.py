"""Billing (Invoices & Payments) repository."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Invoice, Patient, Payment
from .base_repo import BaseRepository


class BillingRepository(BaseRepository[Invoice]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Invoice)

    async def list_invoices(
        self,
        *,
        status: Optional[str] = None,
        patient_id: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[Dict[str, Any]], int]:
        filters = []
        if status:
            filters.append(Invoice.status == status)
        if patient_id:
            filters.append(Invoice.patient_id == patient_id)
        if search:
            term = f"%{search.strip().lower()}%"
            filters.append(
                or_(
                    func.lower(Patient.first_name + " " + Patient.last_name).like(term),
                    func.lower(func.coalesce(Patient.email, "")).like(term),
                )
            )

        count_stmt = (
            select(func.count(Invoice.id))
            .join(Patient, Invoice.patient_id == Patient.id)
        )
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        offset = (page - 1) * page_size
        stmt = (
            select(Invoice, Patient)
            .join(Patient, Invoice.patient_id == Patient.id)
            .where(*filters)
            .order_by(desc(Invoice.issue_date), desc(Invoice.created_at))
            .limit(page_size)
            .offset(offset)
        )
        rows = (await self.session.execute(stmt)).all()
        inv_ids = [inv.id for inv, _ in rows]

        pay_map: Dict[str, List[Payment]] = {}
        if inv_ids:
            pay_stmt = (
                select(Payment)
                .where(Payment.invoice_id.in_(inv_ids))
                .order_by(desc(Payment.payment_date))
            )
            for pay in (await self.session.execute(pay_stmt)).scalars().all():
                pay_map.setdefault(pay.invoice_id, []).append(pay)

        items = []
        for inv, pat in rows:
            payments = pay_map.get(inv.id, [])
            paid_amt = sum((Decimal(str(p.amount)) for p in payments), Decimal("0.00"))
            balance_due = max(Decimal("0.00"), Decimal(str(inv.total_amount)) - paid_amt)
            items.append(
                {
                    "id": inv.id,
                    "patient_id": inv.patient_id,
                    "patient_name": f"{pat.first_name} {pat.last_name}",
                    "encounter_id": inv.encounter_id,
                    "issue_date": inv.issue_date,
                    "due_date": inv.due_date,
                    "total_amount": Decimal(str(inv.total_amount)),
                    "paid_amount": paid_amt,
                    "balance_due": balance_due,
                    "status": inv.status,
                    "created_at": inv.created_at,
                    "payments": payments,
                }
            )
        return items, total

    async def get_invoice_detail(self, invoice_id: str) -> Optional[Dict[str, Any]]:
        stmt = (
            select(Invoice, Patient)
            .join(Patient, Invoice.patient_id == Patient.id)
            .where(Invoice.id == invoice_id)
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if not row:
            return None
        inv, pat = row
        pay_stmt = (
            select(Payment)
            .where(Payment.invoice_id == invoice_id)
            .order_by(desc(Payment.payment_date))
        )
        payments = list((await self.session.execute(pay_stmt)).scalars().all())
        paid_amt = sum((Decimal(str(p.amount)) for p in payments), Decimal("0.00"))
        balance_due = max(Decimal("0.00"), Decimal(str(inv.total_amount)) - paid_amt)
        return {
            "id": inv.id,
            "patient_id": inv.patient_id,
            "patient_name": f"{pat.first_name} {pat.last_name}",
            "encounter_id": inv.encounter_id,
            "issue_date": inv.issue_date,
            "due_date": inv.due_date,
            "total_amount": Decimal(str(inv.total_amount)),
            "paid_amount": paid_amt,
            "balance_due": balance_due,
            "status": inv.status,
            "created_at": inv.created_at,
            "payments": payments,
        }

    async def record_payment(
        self,
        *,
        invoice: Invoice,
        amount: Decimal,
        payment_method: str,
        reference_number: Optional[str],
    ) -> Tuple[Payment, Invoice]:
        payment = Payment(
            invoice_id=invoice.id,
            payment_date=datetime.now(timezone.utc),
            amount=amount,
            payment_method=payment_method,
            reference_number=reference_number,
        )
        self.session.add(payment)
        await self.session.flush()

        total_paid = (
            await self.session.execute(
                select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.invoice_id == invoice.id)
            )
        ).scalar_one()
        paid_decimal = Decimal(str(total_paid))

        if paid_decimal >= Decimal(str(invoice.total_amount)):
            invoice.status = "Paid"
        elif paid_decimal > 0:
            invoice.status = "Partially Paid"

        await self.session.flush()
        await self.session.refresh(payment)
        await self.session.refresh(invoice)
        return payment, invoice

    async def get_summary(self) -> Dict[str, Any]:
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
        total_outstanding = max(0.0, total_billed - total_collected)
        collection_rate = round((total_collected / total_billed * 100.0), 2) if total_billed > 0 else 0.0

        status_rows = (
            await self.session.execute(
                select(Invoice.status, func.count(Invoice.id)).group_by(Invoice.status)
            )
        ).all()
        counts = {s: int(c) for s, c in status_rows}

        today = date.today()
        overdue_count = int(
            (
                await self.session.execute(
                    select(func.count(Invoice.id)).where(
                        Invoice.status.in_(["Unpaid", "Partially Paid"]),
                        Invoice.due_date < today,
                    )
                )
            ).scalar_one()
        )

        method_rows = (
            await self.session.execute(
                select(
                    func.coalesce(Payment.payment_method, "Other"),
                    func.count(Payment.id),
                    func.coalesce(func.sum(Payment.amount), 0),
                )
                .group_by(Payment.payment_method)
                .order_by(desc(func.sum(Payment.amount)))
            )
        ).all()

        return {
            "total_billed": round(total_billed, 2),
            "total_collected": round(total_collected, 2),
            "total_outstanding": round(total_outstanding, 2),
            "collection_rate_pct": collection_rate,
            "paid_count": counts.get("Paid", 0),
            "partially_paid_count": counts.get("Partially Paid", 0),
            "unpaid_count": counts.get("Unpaid", 0),
            "overdue_count": overdue_count,
            "payment_methods": [
                {
                    "method": method,
                    "payment_count": int(cnt),
                    "total_amount": round(float(amt), 2),
                }
                for method, cnt, amt in method_rows
            ],
        }
