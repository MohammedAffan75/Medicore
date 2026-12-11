"""Pydantic schemas for Departments, Providers, and Appointments."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    location: Optional[str] = None
    contact_phone: Optional[str] = None
    provider_count: int = 0


class ProviderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    first_name: str
    last_name: str
    specialty: str
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    email: EmailStr
    phone: Optional[str] = None
    hire_date: Optional[date] = None


class ProviderCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    specialty: str = Field(..., min_length=1, max_length=100)
    department_id: Optional[str] = None
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    hire_date: Optional[date] = None


class AppointmentBase(BaseModel):
    patient_id: str
    provider_id: str
    department_id: Optional[str] = None
    appointment_date: date
    start_time: time
    end_time: time
    reason: Optional[str] = None

    @model_validator(mode="after")
    def validate_times(self) -> "AppointmentBase":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AppointmentCreate(AppointmentBase):
    status: str = Field(default="Scheduled")


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Scheduled|Completed|Cancelled|No-Show)$")


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    provider_id: str
    department_id: Optional[str] = None
    patient_name: Optional[str] = None
    provider_name: Optional[str] = None
    department_name: Optional[str] = None
    appointment_date: date
    start_time: time
    end_time: time
    status: str
    reason: Optional[str] = None
    created_at: datetime


class PaginatedAppointments(BaseModel):
    items: List[AppointmentOut]
    total: int
    page: int
    page_size: int
    pages: int


class AvailabilityResponse(BaseModel):
    provider_id: str
    appointment_date: date
    start_time: time
    end_time: time
    available: bool
