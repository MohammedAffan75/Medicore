"""Pydantic schemas for Patients and Audit Logs."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class PatientBase(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    dob: date
    gender: Optional[str] = Field(None, max_length=20)
    blood_type: Optional[str] = Field(None, max_length=5)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = None


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    dob: Optional[date] = None
    gender: Optional[str] = Field(None, max_length=20)
    blood_type: Optional[str] = Field(None, max_length=5)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = None


class PatientOut(PatientBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    age: int = 0
    outstanding_balance: Decimal = Decimal("0.00")
    last_encounter_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class PaginatedPatients(BaseModel):
    items: List[PatientOut]
    total: int
    page: int
    page_size: int
    pages: int


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    table_name: str
    record_id: str
    action: str
    old_data: Optional[Dict[str, Any]] = None
    new_data: Optional[Dict[str, Any]] = None
    changed_at: datetime
    changed_by: str


class PatientProfileOut(BaseModel):
    patient: PatientOut
    appointment_count: int
    encounter_count: int
    active_prescription_count: int
    appointments: List[Dict[str, Any]]
    encounters: List[Dict[str, Any]]
    prescriptions: List[Dict[str, Any]]
    invoices: List[Dict[str, Any]]
    audit_logs: List[AuditLogOut]
