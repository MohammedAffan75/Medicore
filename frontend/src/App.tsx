import React, { useEffect, useState } from "react";
import {
  Activity,
  Calendar,
  CreditCard,
  Database,
  LayoutDashboard,
  RefreshCw,
  Stethoscope,
  Users,
} from "lucide-react";
import { api } from "./api/client";
import { BillingPage } from "./pages/BillingPage";
import { ClinicalPage } from "./pages/ClinicalPage";
import { DataOpsPage } from "./pages/DataOpsPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PatientsPage } from "./pages/PatientsPage";
import { SchedulingPage } from "./pages/SchedulingPage";
import type { HealthStatus } from "./types/medicore";

const NAV_ITEMS = [
  { id: "overview", label: "Executive Overview", icon: LayoutDashboard, subtitle: "Clinical volume, cashflow, demographics & risk alerts" },
  { id: "patients", label: "Patients & 360°", icon: Users, subtitle: "Patient registry, clinical profiles & audit history" },
  { id: "scheduling", label: "Scheduling & Capacity", icon: Calendar, subtitle: "Provider utilization, slots & double-booking protection" },
  { id: "clinical", label: "Clinical & Pharmacy", icon: Stethoscope, subtitle: "ICD-10 comorbidities, diagnosis revenue & formulary analytics" },
  { id: "billing", label: "Revenue & Billing", icon: CreditCard, subtitle: "Invoices, payment channels & partial settlement ledger" },
  { id: "dataops", label: "Schema & ETL Ops", icon: Database, subtitle: "3NF table telemetry, audit logs & CSV/JSON validation" },
] as const;

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<string>("overview");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [selectedPatientId, setSelectedPatientId] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, [refreshTick]);

  const openPatientProfile = (patientId: string) => {
    setSelectedPatientId(patientId);
    setActiveTab("patients");
  };

  const currentNav = NAV_ITEMS.find((n) => n.id === activeTab) || NAV_ITEMS[0];

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand-box">
          <div className="brand-logo">
            <Activity size={21} />
          </div>
          <div>
            <div className="brand-title">MediCore</div>
            <div className="brand-subtitle">Healthcare BI Suite</div>
          </div>
        </div>

        <div className="nav-section-label">Workspace</div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              className={`nav-item ${activeTab === item.id ? "active" : ""}`}
              onClick={() => setActiveTab(item.id)}
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </button>
          );
        })}

        <div className="sidebar-footer">
          <div className="db-status-card">
            <div style={{ display: "flex", alignItems: "center", fontWeight: 700, marginBottom: 4 }}>
              <span className="status-dot live" />
              {health ? `${health.dialect.toUpperCase()} Connected` : "Connecting API…"}
            </div>
            <div style={{ color: "var(--text-muted)", lineHeight: 1.4 }}>
              {health?.fallback_active
                ? "Running on local seeded snapshot. Connect PostgreSQL anytime via Docker."
                : "3NF healthcare schema active."}
            </div>
          </div>
        </div>
      </aside>

      {/* Main Workspace */}
      <div className="main-area">
        <header className="topbar">
          <div>
            <h1 className="topbar-title">{currentNav.label}</h1>
            <p className="topbar-subtitle">{currentNav.subtitle}</p>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }} className="mobile-nav">
              {NAV_ITEMS.map((n) => (
                <button
                  key={n.id}
                  className={`btn btn-sm ${activeTab === n.id ? "btn-primary" : "btn-secondary"}`}
                  onClick={() => setActiveTab(n.id)}
                >
                  {n.label.split(" ")[0]}
                </button>
              ))}
            </div>
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => setRefreshTick((t) => t + 1)}
              title="Refresh data"
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </header>

        <main className="page-content" key={`${activeTab}-${refreshTick}`}>
          {activeTab === "overview" && (
            <OverviewPage onSelectPatient={openPatientProfile} onNavigate={setActiveTab} />
          )}
          {activeTab === "patients" && (
            <PatientsPage
              externalSelectedPatientId={selectedPatientId}
              onClearExternalPatient={() => setSelectedPatientId(null)}
            />
          )}
          {activeTab === "scheduling" && (
            <SchedulingPage onSelectPatient={openPatientProfile} />
          )}
          {activeTab === "clinical" && (
            <ClinicalPage onSelectPatient={openPatientProfile} />
          )}
          {activeTab === "billing" && (
            <BillingPage onSelectPatient={openPatientProfile} />
          )}
          {activeTab === "dataops" && <DataOpsPage />}
        </main>
      </div>
    </div>
  );
};
