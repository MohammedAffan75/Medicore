"""Pydantic schemas for Encounters, Diagnoses, Medications, and Prescriptions."""

from __future__ import annotations

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class DiagnosisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    description: str
    category: Optional[str] = None


class MedicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    brand_name: Optional[str] = None
    category: Optional[str] = None
    dosage_form: Optional[str] = None


class EncounterDiagnosisItem(BaseModel):
    diagnosis_code: str
    description: Optional[str] = None
    category: Optional[str] = None
    is_primary: bool = False


class EncounterCreate(BaseModel):
    appointment_id: Optional[str] = None
    patient_id: str
    provider_id: str
    encounter_date: Optional[datetime] = None
    notes: Optional[str] = None
    diagnosis_codes: List[EncounterDiagnosisItem] = Field(default_factory=list)


class EncounterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    appointment_id: Optional[str] = None
    patient_id: str
    provider_id: str
    patient_name: Optional[str] = None
    provider_name: Optional[str] = None
    encounter_date: datetime
    notes: Optional[str] = None
    diagnoses: List[EncounterDiagnosisItem] = Field(default_factory=list)
    created_at: datetime


class PrescriptionCreate(BaseModel):
    encounter_id: str
    patient_id: str
    provider_id: str
    medication_id: str
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    start_date: date
    end_date: Optional[date] = None
    refills: int = Field(default=0, ge=0)
    instructions: Optional[str] = None


class PrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    encounter_id: str
    patient_id: str
    provider_id: str
    medication_id: str
    patient_name: Optional[str] = None
    provider_name: Optional[str] = None
    medication_name: Optional[str] = None
    medication_category: Optional[str] = None
    dosage: str
    frequency: str
    start_date: date
    end_date: Optional[date] = None
    refills: int
    instructions: Optional[str] = None
