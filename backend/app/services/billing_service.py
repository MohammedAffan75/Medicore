"""Billing & payment processing service."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.exceptions import ConflictError, NotFoundError, ValidationError
from ..models import Invoice, Patient
from ..repositories import BillingRepository
from ..schemas import (
    BillingSummaryOut,
    InvoiceCreate,
    InvoiceOut,
    PaginatedInvoices,
    PaymentCreate,
    PaymentOut,
)


class BillingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = BillingRepository(session)

    async def list_invoices(
        self,
        *,
        status: Optional[str] = None,
        patient_id: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> PaginatedInvoices:
        rows, total = await self.repo.list_invoices(
            status=status,
            patient_id=patient_id,
            search=search,
            page=page,
            page_size=page_size,
        )
        pages = max(1, math.ceil(total / page_size)) if total else 1
        return PaginatedInvoices(
            items=[InvoiceOut(**row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    async def get_invoice(self, invoice_id: str) -> InvoiceOut:
        detail = await self.repo.get_invoice_detail(invoice_id)
        if not detail:
            raise NotFoundError(f"Invoice '{invoice_id}' not found")
        return InvoiceOut(**detail)

    async def create_invoice(self, payload: InvoiceCreate) -> InvoiceOut:
        if payload.due_date < payload.issue_date:
            raise ValidationError("due_date cannot be earlier than issue_date")

        patient = (
            await self.session.execute(select(Patient).where(Patient.id == payload.patient_id))
        ).scalar_one_or_none()
        if not patient:
            raise NotFoundError(f"Patient '{payload.patient_id}' not found")

        invoice = Invoice(
            patient_id=payload.patient_id,
            encounter_id=payload.encounter_id,
            issue_date=payload.issue_date,
            due_date=payload.due_date,
            total_amount=payload.total_amount,
            status="Unpaid",
        )
        created = await self.repo.add(invoice)
        return await self.get_invoice(created.id)

    async def process_payment(self, payload: PaymentCreate) -> InvoiceOut:
        invoice = await self.repo.get_by_id(payload.invoice_id)
        if not invoice:
            raise NotFoundError(f"Invoice '{payload.invoice_id}' not found")
        if invoice.status == "Cancelled":
            raise ConflictError("Cannot record payment for a cancelled invoice")
        if invoice.status == "Paid":
            raise ConflictError("Invoice is already paid in full")

        detail = await self.repo.get_invoice_detail(invoice.id)
        assert detail is not None
        balance_due = Decimal(str(detail["balance_due"]))
        if payload.amount > balance_due:
            raise ValidationError(
                f"Payment amount ({payload.amount}) exceeds remaining balance ({balance_due})"
            )

        await self.repo.record_payment(
            invoice=invoice,
            amount=payload.amount,
            payment_method=payload.payment_method,
            reference_number=payload.reference_number,
        )
        return await self.get_invoice(invoice.id)

    async def get_summary(self) -> BillingSummaryOut:
        return BillingSummaryOut(**(await self.repo.get_summary()))
