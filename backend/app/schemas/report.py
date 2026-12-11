"""Pydantic schemas for Analytics, Reports, and Visualizations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class DashboardKPIs(BaseModel):
    total_patients: int
    total_providers: int
    total_departments: int
    total_appointments: int
    completed_appointments: int
    scheduled_appointments: int
    noshow_appointments: int
    cancelled_appointments: int
    noshow_rate_pct: float
    total_encounters: int
    total_prescriptions: int
    total_billed: float
    total_collected: float
    outstanding_balance: float
    collection_rate_pct: float


class MonthlyRevenuePoint(BaseModel):
    month: str
    revenue: float
    cumulative_revenue: float
    payment_count: int


class DepartmentAppointmentStat(BaseModel):
    department_name: str
    total_appointments: int
    completed_count: int
    scheduled_count: int
    noshow_count: int
    cancelled_count: int
    noshow_rate_pct: float
    avg_wait_days: float


class DemographicsBreakdown(BaseModel):
    gender_distribution: List[Dict[str, Any]]
    blood_type_distribution: List[Dict[str, Any]]
    age_groups: List[Dict[str, Any]]


class ProviderUtilizationItem(BaseModel):
    provider_id: str
    provider_name: str
    department_name: str
    specialty: str
    total_appointments: int
    completed_count: int
    noshow_count: int
    noshow_rate_pct: float
    hours_booked: float
    utilization_pct: float


class DiagnosisRevenueItem(BaseModel):
    category: str
    encounter_count: int
    total_billed: float
    total_paid: float


class ComorbidityItem(BaseModel):
    primary_code: str
    primary_diagnosis: str
    secondary_code: str
    secondary_diagnosis: str
    co_occurrence_count: int


class TopDepartmentMedication(BaseModel):
    department_name: str
    medication_name: str
    category: Optional[str] = None
    prescription_count: int
    rank: int


class MedicationCategoryStat(BaseModel):
    category: str
    prescription_count: int


class OperationalAlerts(BaseModel):
    high_noshow_providers: List[Dict[str, Any]]
    consecutive_noshow_patients: List[Dict[str, Any]]
    medication_conflicts: List[Dict[str, Any]]
    multi_department_patients: List[Dict[str, Any]]
    overdue_invoices: List[Dict[str, Any]]


class TableStatsItem(BaseModel):
    table_name: str
    row_count: int


class DatabaseOverviewOut(BaseModel):
    dialect: str
    fallback_active: bool
    tables: List[TableStatsItem]
    recent_audit_logs: List[Dict[str, Any]]
