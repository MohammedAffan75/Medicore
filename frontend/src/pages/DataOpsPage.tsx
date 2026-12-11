import React, { useEffect, useState } from "react";
import { Database, FileUp, ShieldCheck } from "lucide-react";
import { api } from "../api/client";
import type { DatabaseOverview } from "../types/medicore";
import { formatDate, formatNumber } from "../utils/format";

export const DataOpsPage: React.FC = () => {
  const [overview, setOverview] = useState<DatabaseOverview | null>(null);
  const [entity, setEntity] = useState("patients");
  const [file, setFile] = useState<File | null>(null);
  const [etlResult, setEtlResult] = useState<{
    entity: string;
    filename: string;
    total_rows: number;
    valid_rows: number;
    rejected_rows: number;
    errors: string[];
    preview: Record<string, unknown>[];
    columns: string[];
  } | null>(null);
  const [etlError, setEtlError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.getDatabaseOverview().then(setOverview);
  }, []);

  const handleValidate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setEtlError(null);
    try {
      const res = await api.validateEtlPreview(entity, file);
      setEtlResult(res);
    } catch (err) {
      setEtlError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const maxRows = overview ? Math.max(...overview.tables.map((t) => t.row_count), 1) : 1;

  return (
    <div>
      {overview && (
        <div className="grid-12-5">
          {/* 12 Normalized Tables Visualizer */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <Database size={18} color="#0d9488" />
                  3NF Schema Row Distribution (12 Tables)
                </h3>
                <p className="card-desc">
                  Active engine: <strong>{overview.dialect.toUpperCase()}</strong>{" "}
                  {overview.fallback_active ? "(Local seeded preview active — switch to PostgreSQL anytime via Docker)" : "(Primary PostgreSQL `healthcare` schema)"}
                </p>
              </div>
              <span className="badge badge-emerald">Healthy</span>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {overview.tables.map((t) => (
                <div key={t.table_name}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 4 }}>
                    <span className="mono" style={{ fontWeight: 600 }}>{t.table_name}</span>
                    <span className="tabular" style={{ fontWeight: 700 }}>{formatNumber(t.row_count)} rows</span>
                  </div>
                  <div style={{ height: 8, background: "var(--bg-subtle)", borderRadius: 99, overflow: "hidden" }}>
                    <div
                      style={{
                        width: `${Math.max(2, (t.row_count / maxRows) * 100)}%`,
                        height: "100%",
                        background: "linear-gradient(90deg, #0d9488, #0ea5e9)",
                        borderRadius: 99,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Audit Logs Feed */}
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <ShieldCheck size={18} color="#4f46e5" />
                  Live Compliance Audit Stream
                </h3>
                <p className="card-desc">Captures UPDATE/DELETE mutations from `audit_logs`</p>
              </div>
            </div>
            {overview.recent_audit_logs.length === 0 ? (
              <div style={{ padding: 24, background: "var(--bg-subtle)", borderRadius: 12, fontSize: 13, color: "var(--text-secondary)" }}>
                No audit entries recorded yet. Edit or delete any patient in the Patients Directory to see live audit capture.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 9, maxHeight: 420, overflowY: "auto" }}>
                {overview.recent_audit_logs.map((log) => (
                  <div key={log.id} style={{ border: "1px solid var(--border-light)", borderRadius: 10, padding: "10px 12px", fontSize: 12.5 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span className="badge badge-indigo">{log.action} · {log.table_name}</span>
                      <span style={{ color: "var(--text-muted)", fontSize: 11.5 }}>{formatDate(log.changed_at)}</span>
                    </div>
                    <div className="mono" style={{ fontSize: 11.5, color: "var(--text-secondary)", marginTop: 5 }}>
                      record={log.record_id.slice(0, 12)}… · by {log.changed_by}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ETL File Validator & Previewer */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title" style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <FileUp size={18} color="#0284c7" />
              ETL Ingestion Validator & Data Preview
            </h3>
            <p className="card-desc">
              Upload CSV or JSON source files (e.g. `data/raw_patients.csv`) to run MediCore&apos;s duplicate, required-column, and date validation engine
            </p>
          </div>
        </div>

        {etlError && <div className="alert-banner error">{etlError}</div>}

        <form onSubmit={handleValidate} className="toolbar">
          <select className="select" style={{ width: 190 }} value={entity} onChange={(e) => setEntity(e.target.value)}>
            <option value="patients">patients</option>
            <option value="providers">providers</option>
            <option value="departments">departments</option>
            <option value="appointments">appointments</option>
            <option value="encounters">encounters</option>
            <option value="diagnoses">diagnoses</option>
            <option value="medications">medications</option>
            <option value="prescriptions">prescriptions</option>
            <option value="invoices">invoices</option>
            <option value="payments">payments</option>
          </select>

          <input
            type="file"
            accept=".csv,.json"
            className="input"
            style={{ maxWidth: 340 }}
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />

          <button type="submit" className="btn btn-primary" disabled={!file || busy}>
            {busy ? "Validating…" : "Validate & Preview"}
          </button>
        </form>

        {etlResult && (
          <div style={{ marginTop: 14 }}>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
              <span className="badge badge-slate">File: {etlResult.filename}</span>
              <span className="badge badge-sky">Total: {etlResult.total_rows}</span>
              <span className="badge badge-emerald">Valid: {etlResult.valid_rows}</span>
              <span className={`badge ${etlResult.rejected_rows > 0 ? "badge-rose" : "badge-emerald"}`}>
                Rejected: {etlResult.rejected_rows}
              </span>
            </div>

            {etlResult.errors.length > 0 && (
              <div style={{ background: "var(--amber-50)", border: "1px solid var(--amber-100)", borderRadius: 10, padding: 12, marginBottom: 14, fontSize: 12.5 }}>
                <strong style={{ color: "var(--amber-600)" }}>Validation Diagnostics:</strong>
                <ul style={{ margin: "6px 0 0 18px", padding: 0 }}>
                  {etlResult.errors.map((err, i) => (
                    <li key={i}>{err}</li>
                  ))}
                </ul>
              </div>
            )}

            {etlResult.preview.length > 0 && (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      {etlResult.columns.map((c) => (
                        <th key={c}>{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {etlResult.preview.map((row, idx) => (
                      <tr key={idx}>
                        {etlResult.columns.map((c) => (
                          <td key={c}>{String(row[c] ?? "")}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
