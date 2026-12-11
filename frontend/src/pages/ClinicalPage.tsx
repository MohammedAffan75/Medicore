import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertCircle, Pill, Search, Stethoscope } from "lucide-react";
import { api } from "../api/client";
import { DiagnosisRevenueChart, DonutChart } from "../components/Charts";
import type {
  ComorbidityItem,
  DiagnosisRevenueItem,
  MedicationCategoryStat,
  OperationalAlerts,
  Prescription,
  TopDepartmentMedication,
} from "../types/medicore";
import { formatDate, formatNumber } from "../utils/format";

export const ClinicalPage: React.FC<{ onSelectPatient: (id: string) => void }> = ({
  onSelectPatient,
}) => {
  const [diagRev, setDiagRev] = useState<DiagnosisRevenueItem[]>([]);
  const [comorbidities, setComorbidities] = useState<ComorbidityItem[]>([]);
  const [topMeds, setTopMeds] = useState<TopDepartmentMedication[]>([]);
  const [medCats, setMedCats] = useState<MedicationCategoryStat[]>([]);
  const [alerts, setAlerts] = useState<OperationalAlerts | null>(null);
  const [selectedDept, setSelectedDept] = useState<string>("All");

  const [rxList, setRxList] = useState<Prescription[]>([]);
  const [rxTotal, setRxTotal] = useState(0);
  const [rxPage, setRxPage] = useState(1);
  const [rxPages, setRxPages] = useState(1);
  const [rxSearch, setRxSearch] = useState("");
  const [activeOnly, setActiveOnly] = useState(false);

  useEffect(() => {
    Promise.all([
      api.getDiagnosisRevenue(),
      api.getComorbidities(10),
      api.getTopDeptMeds(5),
      api.getMedCategories(),
      api.getAlerts(),
    ]).then(([dr, cm, tm, mc, al]) => {
      setDiagRev(dr);
      setComorbidities(cm);
      setTopMeds(tm);
      setMedCats(mc);
      setAlerts(al);
    });
  }, []);

  const loadRx = useCallback(async () => {
    const res = await api.listPrescriptions({
      active_only: activeOnly,
      search: rxSearch || undefined,
      page: rxPage,
      page_size: 12,
    });
    setRxList(res.items);
    setRxTotal(res.total);
    setRxPages(res.pages);
  }, [activeOnly, rxSearch, rxPage]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadRx();
    }, 180);
    return () => clearTimeout(timer);
  }, [loadRx]);

  const deptNames = useMemo(() => {
    const set = new Set(topMeds.map((m) => m.department_name));
    return ["All", ...Array.from(set).sort()];
  }, [topMeds]);

  const visibleDeptMeds = useMemo(() => {
    const filtered = selectedDept === "All" ? topMeds : topMeds.filter((m) => m.department_name === selectedDept);
    const grouped: Record<string, TopDepartmentMedication[]> = {};
    for (const item of filtered) {
      grouped[item.department_name] = grouped[item.department_name] || [];
      grouped[item.department_name].push(item);
    }
    return grouped;
  }, [topMeds, selectedDept]);

  const medPalette = ["#0d9488", "#0284c7", "#6366f1", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#64748b"];
  const topCategories = medCats.slice(0, 7);
  const totalRxCats = medCats.reduce((acc, c) => acc + c.prescription_count, 0);

  return (
    <div>
      {/* Row 1: Revenue by Diagnosis + Medication Category Mix */}
      <div className="grid-12-5">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Revenue Generated per Diagnosis Category</h3>
              <p className="card-desc">Primary ICD-10 diagnosis category billed vs collected comparison</p>
            </div>
            <span className="badge badge-sky">ICD-10 Clinical Ledger</span>
          </div>
          <DiagnosisRevenueChart data={diagRev} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Pharmacy Volume by Drug Class</h3>
              <p className="card-desc">Top therapeutic classes across {formatNumber(totalRxCats)} prescriptions</p>
            </div>
            <Pill size={18} color="#0d9488" />
          </div>
          <DonutChart
            centerLabel="Orders"
            centerValue={formatNumber(totalRxCats)}
            slices={topCategories.map((c, i) => ({
              label: c.category,
              value: c.prescription_count,
              color: medPalette[i % medPalette.length],
            }))}
          />
        </div>
      </div>

      {/* Row 2: Top Comorbidities + Multi-Dept & Medication Conflicts */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Top Comorbidity Pairs (Primary → Secondary)</h3>
              <p className="card-desc">Most frequent co-occurring ICD-10 diagnoses within clinical encounters</p>
            </div>
            <Stethoscope size={18} color="#0284c7" />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
            {comorbidities.map((c, idx) => (
              <div
                key={`${c.primary_code}-${c.secondary_code}`}
                style={{
                  background: "var(--bg-hover)",
                  border: "1px solid var(--border-light)",
                  borderRadius: 11,
                  padding: "10px 12px",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 10,
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", fontSize: 12.5 }}>
                    <span className="badge badge-teal">#{idx + 1}</span>
                    <strong>{c.primary_code}</strong>
                    <span style={{ color: "var(--text-secondary)" }}>{c.primary_diagnosis}</span>
                  </div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>
                    Paired with <strong style={{ color: "var(--text-primary)" }}>{c.secondary_code}</strong> — {c.secondary_diagnosis}
                  </div>
                </div>
                <span className="badge badge-indigo tabular">{c.co_occurrence_count} cases</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 7 }}>
                <AlertCircle size={17} color="#e11d48" />
                Medication Overlap & Multi-Dept Care Watch
              </h3>
              <p className="card-desc">Patients prescribed same drug category by different providers or visiting &gt;3 departments</p>
            </div>
          </div>

          {alerts && (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--rose-600)", marginBottom: 8 }}>
                  SAME-CLASS MULTI-PROVIDER PRESCRIPTIONS ({alerts.medication_conflicts.length})
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 7, maxHeight: 220, overflowY: "auto" }}>
                  {alerts.medication_conflicts.slice(0, 8).map((m, i) => (
                    <div
                      key={i}
                      onClick={() => onSelectPatient(m.patient_id)}
                      style={{
                        border: "1px solid var(--rose-100)",
                        background: "var(--rose-50)",
                        borderRadius: 9,
                        padding: "8px 11px",
                        cursor: "pointer",
                        fontSize: 12.5,
                      }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
                        <span>{m.patient_name}</span>
                        <span className="badge badge-rose">{m.category}</span>
                      </div>
                      <div style={{ color: "var(--text-secondary)", fontSize: 12, marginTop: 2 }}>
                        {m.med1} ({m.provider1}) vs {m.med2} ({m.provider2})
                      </div>
                    </div>
                  ))}
                  {alerts.medication_conflicts.length === 0 && (
                    <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>No active medication category conflicts found.</div>
                  )}
                </div>
              </div>

              <div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--sky-600)", marginBottom: 8 }}>
                  HIGH-COMPLEXITY PATIENTS (&gt;3 DEPARTMENTS VISITED)
                </div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                  {alerts.multi_department_patients.slice(0, 12).map((p) => (
                    <button
                      key={p.patient_id}
                      className="btn btn-secondary btn-sm"
                      onClick={() => onSelectPatient(p.patient_id)}
                    >
                      {p.patient_name} <span className="badge badge-sky">{p.departments_visited} depts</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Row 3: Top 5 Medications per Department */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div>
            <h3 className="card-title">Top 5 Prescribed Medications by Department</h3>
            <p className="card-desc">Departmental formulary demand ranked by prescription volume</p>
          </div>
          <select className="select" style={{ width: 200 }} value={selectedDept} onChange={(e) => setSelectedDept(e.target.value)}>
            {deptNames.map((d) => (
              <option key={d} value={d}>{d === "All" ? "All Departments" : d}</option>
            ))}
          </select>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 14 }}>
          {Object.entries(visibleDeptMeds).map(([dept, meds]) => {
            const topCount = Math.max(...meds.map((m) => m.prescription_count), 1);
            return (
              <div key={dept} style={{ border: "1px solid var(--border-light)", borderRadius: 12, padding: 14, background: "var(--bg-hover)" }}>
                <div style={{ fontWeight: 800, fontSize: 14, marginBottom: 10 }}>{dept}</div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {meds.map((m) => (
                    <div key={m.medication_name}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 3 }}>
                        <span>
                          <strong style={{ color: "var(--teal-600)" }}>#{m.rank}</strong> {m.medication_name}
                        </span>
                        <span className="tabular" style={{ fontWeight: 700 }}>{m.prescription_count}</span>
                      </div>
                      <div style={{ height: 6, background: "#e2e8f0", borderRadius: 99 }}>
                        <div style={{ width: `${(m.prescription_count / topCount) * 100}%`, height: "100%", background: "#0d9488", borderRadius: 99 }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Row 4: Prescriptions Explorer */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Prescription History Explorer</h3>
            <p className="card-desc">{formatNumber(rxTotal)} medication orders</p>
          </div>
        </div>
        <div className="toolbar">
          <div style={{ position: "relative", flex: 1, minWidth: 240 }}>
            <Search size={15} style={{ position: "absolute", left: 11, top: 11, color: "var(--text-muted)" }} />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              placeholder="Search patient, medication, or prescriber…"
              value={rxSearch}
              onChange={(e) => {
                setRxSearch(e.target.value);
                setRxPage(1);
              }}
            />
          </div>
          <label style={{ display: "inline-flex", alignItems: "center", gap: 7, fontSize: 13, fontWeight: 600, cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={activeOnly}
              onChange={(e) => {
                setActiveOnly(e.target.checked);
                setRxPage(1);
              }}
            />
            Active prescriptions only
          </label>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Patient</th>
                <th>Medication</th>
                <th>Therapeutic Class</th>
                <th>Dosage & Frequency</th>
                <th>Prescriber</th>
                <th>Period</th>
                <th>Refills</th>
              </tr>
            </thead>
            <tbody>
              {rxList.map((rx) => (
                <tr key={rx.id}>
                  <td>
                    <span style={{ fontWeight: 700, color: "var(--teal-600)", cursor: "pointer" }} onClick={() => onSelectPatient(rx.patient_id)}>
                      {rx.patient_name}
                    </span>
                  </td>
                  <td style={{ fontWeight: 700 }}>{rx.medication_name}</td>
                  <td><span className="badge badge-sky">{rx.medication_category || "General"}</span></td>
                  <td>{rx.dosage} · {rx.frequency}</td>
                  <td>{rx.provider_name}</td>
                  <td className="tabular" style={{ fontSize: 12.5 }}>
                    {formatDate(rx.start_date)} → {rx.end_date ? formatDate(rx.end_date) : "Ongoing"}
                  </td>
                  <td className="tabular">{rx.refills}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="pagination">
          <span>Page <strong>{rxPage}</strong> of <strong>{rxPages}</strong></span>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn btn-secondary btn-sm" disabled={rxPage <= 1} onClick={() => setRxPage((p) => p - 1)}>Previous</button>
            <button className="btn btn-secondary btn-sm" disabled={rxPage >= rxPages} onClick={() => setRxPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      </div>
    </div>
  );
};
