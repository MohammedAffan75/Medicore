"""Analytical reports, dashboards, and database telemetry endpoints."""

from __future__ import annotations

import io
from typing import Any, Dict, List

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, UploadFile

from etl.validate import detect_duplicates, validate_entity

from ..dependencies import get_report_service
from ...schemas import (
    ComorbidityItem,
    DashboardKPIs,
    DatabaseOverviewOut,
    DemographicsBreakdown,
    DepartmentAppointmentStat,
    DiagnosisRevenueItem,
    MedicationCategoryStat,
    MonthlyRevenuePoint,
    OperationalAlerts,
    ProviderUtilizationItem,
    TopDepartmentMedication,
)
from ...services import ReportService

router = APIRouter(prefix="/reports", tags=["Reports & Analytics"])


@router.get("/overview", response_model=DashboardKPIs)
async def get_overview_kpis(
    service: ReportService = Depends(get_report_service),
) -> DashboardKPIs:
    return await service.get_kpis()


@router.get("/revenue", response_model=List[MonthlyRevenuePoint])
async def get_monthly_revenue(
    service: ReportService = Depends(get_report_service),
) -> List[MonthlyRevenuePoint]:
    return await service.get_monthly_revenue()


@router.get("/departments", response_model=List[DepartmentAppointmentStat])
async def get_department_stats(
    service: ReportService = Depends(get_report_service),
) -> List[DepartmentAppointmentStat]:
    return await service.get_department_stats()


@router.get("/demographics", response_model=DemographicsBreakdown)
async def get_demographics(
    service: ReportService = Depends(get_report_service),
) -> DemographicsBreakdown:
    return await service.get_demographics()


@router.get("/providers/utilization", response_model=List[ProviderUtilizationItem])
async def get_provider_utilization(
    service: ReportService = Depends(get_report_service),
) -> List[ProviderUtilizationItem]:
    return await service.get_provider_utilization()


@router.get("/diagnoses/revenue", response_model=List[DiagnosisRevenueItem])
async def get_diagnosis_revenue(
    service: ReportService = Depends(get_report_service),
) -> List[DiagnosisRevenueItem]:
    return await service.get_diagnosis_revenue()


@router.get("/diagnoses/comorbidities", response_model=List[ComorbidityItem])
async def get_comorbidities(
    limit: int = 10,
    service: ReportService = Depends(get_report_service),
) -> List[ComorbidityItem]:
    return await service.get_comorbidities(limit=limit)


@router.get("/medications/top-by-department", response_model=List[TopDepartmentMedication])
async def get_top_department_medications(
    top_n: int = 5,
    service: ReportService = Depends(get_report_service),
) -> List[TopDepartmentMedication]:
    return await service.get_top_department_medications(top_n=top_n)


@router.get("/medications/categories", response_model=List[MedicationCategoryStat])
async def get_medication_categories(
    service: ReportService = Depends(get_report_service),
) -> List[MedicationCategoryStat]:
    return await service.get_medication_categories()


@router.get("/alerts", response_model=OperationalAlerts)
async def get_operational_alerts(
    service: ReportService = Depends(get_report_service),
) -> OperationalAlerts:
    return await service.get_alerts()


@router.get("/database-overview", response_model=DatabaseOverviewOut)
async def get_database_overview(
    service: ReportService = Depends(get_report_service),
) -> DatabaseOverviewOut:
    return await service.get_database_overview()


@router.post("/etl/validate-preview")
async def validate_etl_preview(
    entity: str = Form("patients"),
    file: UploadFile = File(...),
) -> Dict[str, Any]:
    """Validate an uploaded CSV/JSON dataset using the MediCore ETL validator."""
    raw_bytes = await file.read()
    filename = (file.filename or "").lower()
    if filename.endswith(".json"):
        df = pd.read_json(io.BytesIO(raw_bytes), orient="records")
    else:
        df = pd.read_csv(io.BytesIO(raw_bytes))

    natural_keys = {
        "patients": ["email"],
        "providers": ["email"],
        "departments": ["name"],
        "diagnoses": ["diagnosis_code"],
        "medications": ["medication_name"],
    }
    key_cols = natural_keys.get(entity, [])
    dup_errors = (
        detect_duplicates(df, key_cols)
        if key_cols and all(col in df.columns for col in key_cols)
        else []
    )
    cleaned_df, val_errors = validate_entity(df, entity)
    return {
        "entity": entity,
        "filename": file.filename,
        "total_rows": int(len(df)),
        "valid_rows": int(len(cleaned_df)),
        "rejected_rows": int(len(df) - len(cleaned_df)),
        "errors": (dup_errors + val_errors)[:25],
        "preview": cleaned_df.head(10).fillna("").to_dict(orient="records"),
        "columns": list(df.columns),
    }
