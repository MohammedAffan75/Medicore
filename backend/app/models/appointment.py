"""Appointment ORM model."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text, Time, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import Base, GUID

if TYPE_CHECKING:
    from .encounter import Encounter
    from .patient import Patient
    from .provider import Department, Provider


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="chk_appointments_time"),
        CheckConstraint(
            "status IN ('Scheduled', 'Completed', 'Cancelled', 'No-Show')",
            name="chk_appointments_status",
        ),
        {"schema": "healthcare"},
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    provider_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("providers.id", ondelete="CASCADE"), nullable=False
    )
    department_id: Mapped[Optional[str]] = mapped_column(
        GUID(), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    appointment_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="Scheduled", nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    patient: Mapped["Patient"] = relationship(back_populates="appointments")
    provider: Mapped["Provider"] = relationship(back_populates="appointments")
    department: Mapped[Optional["Department"]] = relationship(back_populates="appointments")
    encounter: Mapped[Optional["Encounter"]] = relationship(back_populates="appointment", uselist=False)
