import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CalendarCheck,
  CreditCard,
  Stethoscope,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import type {
  DashboardKPIs,
  DemographicsBreakdown,
  DepartmentAppointmentStat,
  MonthlyRevenuePoint,
  OperationalAlerts,
} from "../types/medicore";
import { formatCurrency, formatNumber } from "../utils/format";
import {
  AgeDistributionChart,
  DepartmentStackedChart,
  DonutChart,
  RevenueTrendChart,
} from "../components/Charts";

interface Props {
  onSelectPatient: (patientId: string) => void;
  onNavigate: (tab: string) => void;
}

export const OverviewPage: React.FC<Props> = ({ onSelectPatient, onNavigate }) => {
  const [kpis, setKpis] = useState<DashboardKPIs | null>(null);
  const [revenue, setRevenue] = useState<MonthlyRevenuePoint[]>([]);
  const [depts, setDepts] = useState<DepartmentAppointmentStat[]>([]);
  const [demo, setDemo] = useState<DemographicsBreakdown | null>(null);
  const [alerts, setAlerts] = useState<OperationalAlerts | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.getOverviewKPIs(),
      api.getMonthlyRevenue(),
      api.getDepartmentStats(),
      api.getDemographics(),
      api.getAlerts(),
    ])
      .then(([k, r, d, dm, al]) => {
        setKpis(k);
        setRevenue(r);
        setDepts(d);
        setDemo(dm);
        setAlerts(al);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return <div className="alert-banner error">{error}</div>;
  }

  if (!kpis || !demo || !alerts) {
    return (
      <div className="card" style={{ padding: 48, textAlign: "center", color: "var(--text-muted)" }}>
        Loading clinical & financial telemetry…
      </div>
    );
  }

  const bloodPalette = ["#0d9488", "#0284c7", "#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#64748b"];
  const genderPalette: Record<string, string> = {
    Female: "#0ea5e9",
    Male: "#0d9488",
    Other: "#8b5cf6",
    Unspecified: "#94a3b8",
  };

  return (
    <div>
      {/* Hero KPI Ribbon */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Registered Patients</span>
            <div className="kpi-icon" style={{ background: "var(--teal-50)", color: "var(--teal-600)" }}>
              <Users size={18} />
            </div>
          </div>
          <div className="kpi-value tabular">{formatNumber(kpis.total_patients)}</div>
          <div className="kpi-foot">
            <span className="badge badge-teal">{kpis.total_departments} Departments</span>
            <span>{kpis.total_providers} Providers</span>
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Appointments & Visits</span>
            <div className="kpi-icon" style={{ background: "var(--sky-50)", color: "var(--sky-600)" }}>
              <CalendarCheck size={18} />
            </div>
          </div>
          <div className="kpi-value tabular">{formatNumber(kpis.total_appointments)}</div>
          <div className="kpi-foot">
            <span className="badge badge-emerald">{formatNumber(kpis.completed_appointments)} Completed</span>
            <span className="badge badge-amber">{kpis.noshow_rate_pct}% No-Show</span>
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Clinical Activity</span>
            <div className="kpi-icon" style={{ background: "var(--indigo-50)", color: "var(--indigo-600)" }}>
              <Stethoscope size={18} />
            </div>
          </div>
          <div className="kpi-value tabular">{formatNumber(kpis.total_encounters)}</div>
          <div className="kpi-foot">
            <span className="badge badge-indigo">Encounters</span>
            <span>{formatNumber(kpis.total_prescriptions)} Prescriptions</span>
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-label">Revenue Collected</span>
            <div className="kpi-icon" style={{ background: "var(--emerald-50)", color: "var(--emerald-600)" }}>
              <CreditCard size={18} />
            </div>
          </div>
          <div className="kpi-value tabular">{formatCurrency(kpis.total_collected)}</div>
          <div className="kpi-foot">
            <span className="badge badge-emerald">{kpis.collection_rate_pct}% Collected</span>
            <span className="tabular">{formatCurrency(kpis.outstanding_balance)} AR due</span>
          </div>
        </div>
      </div>

      {/* Primary Charts Row */}
      <div className="grid-12-5">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Monthly & Cumulative Revenue</h3>
              <p className="card-desc">Payment collections over time with running cumulative cashflow</p>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate("billing")}>
              Open Ledger
            </button>
          </div>
          <RevenueTrendChart data={revenue} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Appointment Outcome Mix</h3>
              <p className="card-desc">Network-wide visit completion funnel</p>
            </div>
            <span className="badge badge-sky tabular">{formatNumber(kpis.total_appointments)} total</span>
          </div>
          <DonutChart
            centerLabel="Completion"
            centerValue={`${((kpis.completed_appointments / Math.max(kpis.total_appointments, 1)) * 100).toFixed(1)}%`}
            slices={[
              { label: "Completed", value: kpis.completed_appointments, color: "#10b981" },
              { label: "Scheduled", value: kpis.scheduled_appointments, color: "#0ea5e9" },
              { label: "No-Show", value: kpis.noshow_appointments, color: "#f59e0b" },
              { label: "Cancelled", value: kpis.cancelled_appointments, color: "#f43f5e" },
            ]}
          />
          <div style={{ marginTop: 18, paddingTop: 14, borderTop: "1px solid var(--border-light)", display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            <div style={{ background: "var(--bg-subtle)", padding: "10px 12px", borderRadius: 10 }}>
              <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 700 }}>TOTAL BILLED</div>
              <div className="tabular" style={{ fontSize: 16, fontWeight: 800, marginTop: 2 }}>{formatCurrency(kpis.total_billed)}</div>
            </div>
            <div style={{ background: "var(--amber-50)", padding: "10px 12px", borderRadius: 10 }}>
              <div style={{ fontSize: 11, color: "var(--amber-600)", fontWeight: 700 }}>OUTSTANDING AR</div>
              <div className="tabular" style={{ fontSize: 16, fontWeight: 800, color: "var(--amber-600)", marginTop: 2 }}>{formatCurrency(kpis.outstanding_balance)}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Department Performance + Demographics */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Department Volume, No-Show Rate & Wait Time</h3>
              <p className="card-desc">Stacked visit outcomes across all 10 hospital divisions</p>
            </div>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate("scheduling")}>
              Schedules
            </button>
          </div>
          <DepartmentStackedChart data={depts} />
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Patient Age Distribution</h3>
                <p className="card-desc">Active population cohort breakdown</p>
              </div>
              <span className="badge badge-teal">{formatNumber(kpis.total_patients)} patients</span>
            </div>
            <AgeDistributionChart data={demo.age_groups} />
          </div>

          <div className="grid-2" style={{ marginBottom: 0 }}>
            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 12 }}>Gender Split</h3>
              <DonutChart
                centerLabel="Patients"
                centerValue={formatNumber(kpis.total_patients)}
                slices={demo.gender_distribution.map((g) => ({
                  label: g.name,
                  value: g.count,
                  color: genderPalette[g.name] || "#94a3b8",
                }))}
              />
            </div>
            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 12 }}>Blood Type Registry</h3>
              <DonutChart
                centerLabel="Types"
                centerValue={String(demo.blood_type_distribution.length)}
                slices={demo.blood_type_distribution.map((b, i) => ({
                  label: b.blood_type,
                  value: b.count,
                  color: bloodPalette[i % bloodPalette.length],
                }))}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Live Clinical & Operational Risk Watchlist */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <AlertTriangle size={17} color="#d97706" />
              Clinical & Operational Watchlist
            </h3>
            <p className="card-desc">
              Real-time alerts derived from SQL analytics: consecutive no-shows, provider outlier rates, and potential Rx category overlaps
            </p>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={() => onNavigate("clinical")}>
            Explore Clinical Insights
          </button>
        </div>

        <div className="grid-3" style={{ marginBottom: 0 }}>
          {/* Consecutive No-Shows */}
          <div style={{ background: "var(--amber-50)", border: "1px solid var(--amber-100)", borderRadius: 12, padding: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span style={{ fontWeight: 700, fontSize: 13.5, color: "var(--amber-600)" }}>3+ Consecutive No-Shows</span>
              <span className="badge badge-amber">{alerts.consecutive_noshow_patients.length}</span>
            </div>
            {alerts.consecutive_noshow_patients.length === 0 ? (
              <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>No consecutive streaks detected.</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {alerts.consecutive_noshow_patients.slice(0, 5).map((p) => (
                  <div
                    key={p.patient_id}
                    onClick={() => onSelectPatient(p.patient_id)}
                    style={{
                      background: "#ffffff",
                      padding: "8px 10px",
                      borderRadius: 8,
                      cursor: "pointer",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      fontSize: 12.5,
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 700 }}>{p.patient_name}</div>
                      <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Last missed: {p.last_noshow_date}</div>
                    </div>
                    <span className="badge badge-amber">{p.consecutive_noshows}x</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Medication Category Overlaps */}
          <div style={{ background: "var(--rose-50)", border: "1px solid var(--rose-100)", borderRadius: 12, padding: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span style={{ fontWeight: 700, fontSize: 13.5, color: "var(--rose-600)" }}>Same-Class Rx Overlaps</span>
              <span className="badge badge-rose">{alerts.medication_conflicts.length}</span>
            </div>
            {alerts.medication_conflicts.length === 0 ? (
              <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>No active multi-provider category overlaps.</div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {alerts.medication_conflicts.slice(0, 5).map((c, idx) => (
                  <div
                    key={`${c.patient_id}-${idx}`}
                    onClick={() => onSelectPatient(c.patient_id)}
                    style={{
                      background: "#ffffff",
                      padding: "8px 10px",
                      borderRadius: 8,
                      cursor: "pointer",
                      fontSize: 12.5,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
                      <span>{c.patient_name}</span>
                      <span className="badge badge-rose">{c.category}</span>
                    </div>
                    <div style={{ fontSize: 11.5, color: "var(--text-secondary)", marginTop: 3 }}>
                      {c.med1} ({c.provider1}) + {c.med2} ({c.provider2})
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* High No-Show Providers */}
          <div style={{ background: "var(--sky-50)", border: "1px solid var(--sky-100)", borderRadius: 12, padding: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span style={{ fontWeight: 700, fontSize: 13.5, color: "var(--sky-600)" }}>Above-Avg Provider No-Shows</span>
              <span className="badge badge-sky">{alerts.high_noshow_providers.length}</span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {alerts.high_noshow_providers.slice(0, 5).map((pr) => (
                <div
                  key={pr.provider_name}
                  style={{
                    background: "#ffffff",
                    padding: "8px 10px",
                    borderRadius: 8,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    fontSize: 12.5,
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 700 }}>{pr.provider_name}</div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                      {pr.department_name} · {pr.noshow_count}/{pr.total_appointments} visits
                    </div>
                  </div>
                  <span className="badge badge-sky tabular">{pr.noshow_rate_pct}%</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
