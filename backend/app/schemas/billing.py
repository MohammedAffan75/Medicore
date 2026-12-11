"""Pydantic schemas for Invoices, Payments, and Billing summaries."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    invoice_id: str
    amount: Decimal = Field(..., gt=0)
    payment_method: str = Field(..., pattern="^(Credit Card|Cash|Insurance|Bank Transfer)$")
    reference_number: Optional[str] = Field(None, max_length=100)


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    invoice_id: str
    payment_date: datetime
    amount: Decimal
    payment_method: Optional[str] = None
    reference_number: Optional[str] = None


class InvoiceCreate(BaseModel):
    patient_id: str
    encounter_id: Optional[str] = None
    issue_date: date
    due_date: date
    total_amount: Decimal = Field(..., ge=0)


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    patient_name: Optional[str] = None
    encounter_id: Optional[str] = None
    issue_date: date
    due_date: date
    total_amount: Decimal
    paid_amount: Decimal = Decimal("0.00")
    balance_due: Decimal = Decimal("0.00")
    status: str
    created_at: datetime
    payments: List[PaymentOut] = Field(default_factory=list)


class PaginatedInvoices(BaseModel):
    items: List[InvoiceOut]
    total: int
    page: int
    page_size: int
    pages: int


class PaymentMethodBreakdown(BaseModel):
    method: str
    payment_count: int
    total_amount: float


class BillingSummaryOut(BaseModel):
    total_billed: float
    total_collected: float
    total_outstanding: float
    collection_rate_pct: float
    paid_count: int
    partially_paid_count: int
    unpaid_count: int
    overdue_count: int
    payment_methods: List[PaymentMethodBreakdown]
