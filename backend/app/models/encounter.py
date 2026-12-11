"""Encounter, Diagnosis, Medication, and Prescription ORM models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import Base, GUID

if TYPE_CHECKING:
    from .appointment import Appointment
    from .billing import Invoice
    from .patient import Patient
    from .provider import Provider


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    encounter_links: Mapped[List["EncounterDiagnosis"]] = relationship(back_populates="diagnosis")


class Encounter(Base):
    __tablename__ = "encounters"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    appointment_id: Mapped[Optional[str]] = mapped_column(
        GUID(), ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True
    )
    patient_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    provider_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("providers.id", ondelete="CASCADE"), nullable=False
    )
    encounter_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    appointment: Mapped[Optional["Appointment"]] = relationship(back_populates="encounter")
    patient: Mapped["Patient"] = relationship(back_populates="encounters")
    provider: Mapped["Provider"] = relationship(back_populates="encounters")
    diagnoses: Mapped[List["EncounterDiagnosis"]] = relationship(
        back_populates="encounter", cascade="all, delete-orphan"
    )
    prescriptions: Mapped[List["Prescription"]] = relationship(
        back_populates="encounter", cascade="all, delete-orphan"
    )
    invoice: Mapped[Optional["Invoice"]] = relationship(back_populates="encounter", uselist=False)


class EncounterDiagnosis(Base):
    __tablename__ = "encounter_diagnoses"

    encounter_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("encounters.id", ondelete="CASCADE"), primary_key=True
    )
    diagnosis_code: Mapped[str] = mapped_column(
        String(20), ForeignKey("diagnoses.code", ondelete="CASCADE"), primary_key=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    encounter: Mapped["Encounter"] = relationship(back_populates="diagnoses")
    diagnosis: Mapped["Diagnosis"] = relationship(back_populates="encounter_links")


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    brand_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    dosage_form: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    prescriptions: Mapped[List["Prescription"]] = relationship(back_populates="medication")


class Prescription(Base):
    __tablename__ = "prescriptions"
    __table_args__ = (
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="chk_prescriptions_dates"),
        CheckConstraint("refills >= 0", name="chk_prescriptions_refills"),
        {"schema": "healthcare"},
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=lambda: str(uuid.uuid4()))
    encounter_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    provider_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("providers.id", ondelete="CASCADE"), nullable=False
    )
    medication_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("medications.id", ondelete="RESTRICT"), nullable=False
    )
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    refills: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    encounter: Mapped["Encounter"] = relationship(back_populates="prescriptions")
    patient: Mapped["Patient"] = relationship(back_populates="prescriptions")
    provider: Mapped["Provider"] = relationship(back_populates="prescriptions")
    medication: Mapped["Medication"] = relationship(back_populates="prescriptions")
