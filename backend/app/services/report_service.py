"""Analytics & operational reporting service."""

from __future__ import annotations

from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories import ReportRepository
from ..schemas import (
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


class ReportService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = ReportRepository(session)

    async def get_kpis(self) -> DashboardKPIs:
        return DashboardKPIs(**(await self.repo.get_dashboard_kpis()))

    async def get_monthly_revenue(self) -> List[MonthlyRevenuePoint]:
        return [MonthlyRevenuePoint(**r) for r in await self.repo.get_monthly_revenue()]

    async def get_department_stats(self) -> List[DepartmentAppointmentStat]:
        return [
            DepartmentAppointmentStat(**r)
            for r in await self.repo.get_department_appointment_stats()
        ]

    async def get_demographics(self) -> DemographicsBreakdown:
        return DemographicsBreakdown(**(await self.repo.get_demographics()))

    async def get_provider_utilization(self) -> List[ProviderUtilizationItem]:
        return [
            ProviderUtilizationItem(**r) for r in await self.repo.get_provider_utilization()
        ]

    async def get_diagnosis_revenue(self) -> List[DiagnosisRevenueItem]:
        return [DiagnosisRevenueItem(**r) for r in await self.repo.get_diagnosis_revenue()]

    async def get_comorbidities(self, limit: int = 10) -> List[ComorbidityItem]:
        return [ComorbidityItem(**r) for r in await self.repo.get_comorbidities(limit=limit)]

    async def get_top_department_medications(self, top_n: int = 5) -> List[TopDepartmentMedication]:
        return [
            TopDepartmentMedication(**r)
            for r in await self.repo.get_top_department_medications(top_n=top_n)
        ]

    async def get_medication_categories(self) -> List[MedicationCategoryStat]:
        return [
            MedicationCategoryStat(**r) for r in await self.repo.get_medication_categories()
        ]

    async def get_alerts(self) -> OperationalAlerts:
        return OperationalAlerts(**(await self.repo.get_operational_alerts()))

    async def get_database_overview(self) -> DatabaseOverviewOut:
        return DatabaseOverviewOut(**(await self.repo.get_database_overview()))
