"""Department and Provider ORM models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Date, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import Base, GUID

if TYPE_CHECKING:
    from .appointment import Appointment
    from .encounter import Encounter, Prescription


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    providers: Mapped[List["Provider"]] = relationship(back_populates="department")
    appointments: Mapped[List["Appointment"]] = relationship(back_populates="department")


class Provider(Base):
    __tablename__ = "providers"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    specialty: Mapped[str] = mapped_column(String(100), nullable=False)
    department_id: Mapped[Optional[str]] = mapped_column(
        GUID(), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    hire_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    department: Mapped[Optional["Department"]] = relationship(back_populates="providers")
    appointments: Mapped[List["Appointment"]] = relationship(back_populates="provider")
    encounters: Mapped[List["Encounter"]] = relationship(back_populates="provider")
    prescriptions: Mapped[List["Prescription"]] = relationship(back_populates="provider")
