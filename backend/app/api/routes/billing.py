"""Billing, Invoices, and Payments API endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from ..dependencies import get_billing_service
from ...schemas import (
    BillingSummaryOut,
    InvoiceCreate,
    InvoiceOut,
    PaginatedInvoices,
    PaymentCreate,
)
from ...services import BillingService

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/summary", response_model=BillingSummaryOut)
async def get_billing_summary(
    service: BillingService = Depends(get_billing_service),
) -> BillingSummaryOut:
    return await service.get_summary()


@router.get("/invoices", response_model=PaginatedInvoices)
async def list_invoices(
    status_filter: Optional[str] = Query(None, alias="status"),
    patient_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    service: BillingService = Depends(get_billing_service),
) -> PaginatedInvoices:
    return await service.list_invoices(
        status=status_filter,
        patient_id=patient_id,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/invoices/{invoice_id}", response_model=InvoiceOut)
async def get_invoice(
    invoice_id: str,
    service: BillingService = Depends(get_billing_service),
) -> InvoiceOut:
    return await service.get_invoice(invoice_id)


@router.post("/invoices", response_model=InvoiceOut, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    payload: InvoiceCreate,
    service: BillingService = Depends(get_billing_service),
) -> InvoiceOut:
    return await service.create_invoice(payload)


@router.post("/payments", response_model=InvoiceOut, status_code=status.HTTP_201_CREATED)
async def record_payment(
    payload: PaymentCreate,
    service: BillingService = Depends(get_billing_service),
) -> InvoiceOut:
    return await service.process_payment(payload)
