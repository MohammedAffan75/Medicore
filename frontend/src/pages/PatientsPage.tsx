import React, { useCallback, useEffect, useState } from "react";
import { Edit3, Eye, Plus, Search, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import type { Patient, PatientProfile } from "../types/medicore";
import { formatCurrency, formatDate, statusBadgeClass } from "../utils/format";

const BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];

interface Props {
  externalSelectedPatientId: string | null;
  onClearExternalPatient: () => void;
}

export const PatientsPage: React.FC<Props> = ({
  externalSelectedPatientId,
  onClearExternalPatient,
}) => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [search, setSearch] = useState("");
  const [gender, setGender] = useState("");
  const [bloodType, setBloodType] = useState("");
  const [loading, setLoading] = useState(false);

  const [profile, setProfile] = useState<PatientProfile | null>(null);
  const [profileTab, setProfileTab] = useState<"clinical" | "appointments" | "billing" | "audit">("clinical");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Patient | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    dob: "1990-01-01",
    gender: "Female",
    blood_type: "O+",
    phone: "",
    email: "",
    address: "",
  });

  const loadPatients = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listPatients({
        search: search || undefined,
        gender: gender || undefined,
        blood_type: bloodType || undefined,
        page,
        page_size: 15,
      });
      setPatients(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } finally {
      setLoading(false);
    }
  }, [search, gender, bloodType, page]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadPatients();
    }, 180);
    return () => clearTimeout(timer);
  }, [loadPatients]);

  const openProfile = async (patientId: string) => {
    const data = await api.getPatientProfile(patientId);
    setProfile(data);
    setProfileTab("clinical");
  };

  useEffect(() => {
    if (externalSelectedPatientId) {
      openProfile(externalSelectedPatientId);
      onClearExternalPatient();
    }
  }, [externalSelectedPatientId, onClearExternalPatient]);

  const openCreateModal = () => {
    setEditing(null);
    setFormError(null);
    setForm({
      first_name: "",
      last_name: "",
      dob: "1990-01-01",
      gender: "Female",
      blood_type: "O+",
      phone: "",
      email: "",
      address: "",
    });
    setModalOpen(true);
  };

  const openEditModal = (pat: Patient) => {
    setEditing(pat);
    setFormError(null);
    setForm({
      first_name: pat.first_name,
      last_name: pat.last_name,
      dob: pat.dob,
      gender: pat.gender || "Female",
      blood_type: pat.blood_type || "O+",
      phone: pat.phone || "",
      email: pat.email || "",
      address: pat.address || "",
    });
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      const payload = {
        ...form,
        email: form.email.trim() || null,
        phone: form.phone.trim() || null,
        address: form.address.trim() || null,
      };
      if (editing) {
        await api.updatePatient(editing.id, payload);
        if (profile?.patient.id === editing.id) {
          await openProfile(editing.id);
        }
      } else {
        await api.createPatient(payload);
      }
      setModalOpen(false);
      loadPatients();
    } catch (err) {
      setFormError((err as Error).message);
    }
  };

  const handleDelete = async (pat: Patient) => {
    if (!window.confirm(`Remove patient ${pat.first_name} ${pat.last_name}?`)) return;
    await api.deletePatient(pat.id);
    if (profile?.patient.id === pat.id) setProfile(null);
    loadPatients();
  };

  return (
    <div>
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Patient Directory & 360° Clinical Records</h3>
            <p className="card-desc">
              {total.toLocaleString()} patients indexed · Click any patient for encounters, diagnoses, Rx, invoices & audit trail
            </p>
          </div>
          <button className="btn btn-primary" onClick={openCreateModal}>
            <Plus size={16} /> Register Patient
          </button>
        </div>

        <div className="toolbar">
          <div style={{ position: "relative", flex: 1, minWidth: 240 }}>
            <Search size={15} style={{ position: "absolute", left: 11, top: 11, color: "var(--text-muted)" }} />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              placeholder="Search patient name, email, phone, or UUID…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <select
            className="select"
            style={{ width: 150 }}
            value={gender}
            onChange={(e) => {
              setGender(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Genders</option>
            <option value="Female">Female</option>
            <option value="Male">Male</option>
            <option value="Other">Other</option>
          </select>
          <select
            className="select"
            style={{ width: 150 }}
            value={bloodType}
            onChange={(e) => {
              setBloodType(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All Blood Types</option>
            {BLOOD_TYPES.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Patient</th>
                <th>Age / DOB</th>
                <th>Gender</th>
                <th>Blood</th>
                <th>Contact</th>
                <th>Last Encounter</th>
                <th>Outstanding</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading && patients.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: "center", padding: 32, color: "var(--text-muted)" }}>
                    Loading patients…
                  </td>
                </tr>
              ) : patients.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: "center", padding: 32, color: "var(--text-muted)" }}>
                    No matching patients found.
                  </td>
                </tr>
              ) : (
                patients.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div style={{ fontWeight: 700, cursor: "pointer" }} onClick={() => openProfile(p.id)}>
                        {p.first_name} {p.last_name}
                      </div>
                      <div className="mono" style={{ fontSize: 11, color: "var(--text-muted)" }}>
                        {p.id.slice(0, 8)}
                      </div>
                    </td>
                    <td className="tabular">
                      <strong>{p.age} yrs</strong>
                      <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{formatDate(p.dob)}</div>
                    </td>
                    <td>{p.gender || "—"}</td>
                    <td>
                      <span className="badge badge-teal">{p.blood_type || "—"}</span>
                    </td>
                    <td>
                      <div>{p.email || "—"}</div>
                      <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{p.phone || "—"}</div>
                    </td>
                    <td>{formatDate(p.last_encounter_date)}</td>
                    <td className="tabular">
                      {Number(p.outstanding_balance) > 0 ? (
                        <span className="badge badge-amber">{formatCurrency(p.outstanding_balance)}</span>
                      ) : (
                        <span className="badge badge-emerald">$0.00</span>
                      )}
                    </td>
                    <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => openProfile(p.id)} style={{ marginRight: 6 }}>
                        <Eye size={13} /> 360°
                      </button>
                      <button className="btn btn-secondary btn-sm" onClick={() => openEditModal(p)} style={{ marginRight: 6 }}>
                        <Edit3 size={13} />
                      </button>
                      <button className="btn btn-danger btn-sm" onClick={() => handleDelete(p)}>
                        <Trash2 size={13} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="pagination">
          <span>
            Showing page <strong>{page}</strong> of <strong>{pages}</strong> ({total.toLocaleString()} records)
          </span>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              Previous
            </button>
            <button className="btn btn-secondary btn-sm" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
              Next
            </button>
          </div>
        </div>
      </div>

      {/* Add / Edit Patient Modal */}
      {modalOpen && (
        <div className="modal-backdrop" onClick={() => setModalOpen(false)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div>
                <h3 className="card-title">{editing ? "Edit Patient Record" : "Register New Patient"}</h3>
                <p className="card-desc">Updates automatically record an entry in `audit_logs`</p>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setModalOpen(false)}>
                <X size={15} />
              </button>
            </div>
            {formError && <div className="alert-banner error">{formError}</div>}
            <form onSubmit={handleSave}>
              <div className="form-grid">
                <div className="form-field">
                  <label>First Name *</label>
                  <input className="input" required value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
                </div>
                <div className="form-field">
                  <label>Last Name *</label>
                  <input className="input" required value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
                </div>
                <div className="form-field">
                  <label>Date of Birth *</label>
                  <input className="input" type="date" required value={form.dob} onChange={(e) => setForm({ ...form, dob: e.target.value })} />
                </div>
                <div className="form-field">
                  <label>Gender</label>
                  <select className="select" value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
                    <option value="Female">Female</option>
                    <option value="Male">Male</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div className="form-field">
                  <label>Blood Type</label>
                  <select className="select" value={form.blood_type} onChange={(e) => setForm({ ...form, blood_type: e.target.value })}>
                    {BLOOD_TYPES.map((b) => (
                      <option key={b} value={b}>{b}</option>
                    ))}
                  </select>
                </div>
                <div className="form-field">
                  <label>Phone</label>
                  <input className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </div>
                <div className="form-field" style={{ gridColumn: "1 / -1" }}>
                  <label>Email</label>
                  <input className="input" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                </div>
                <div className="form-field" style={{ gridColumn: "1 / -1" }}>
                  <label>Address</label>
                  <input className="input" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
                </div>
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 20 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary">{editing ? "Save Changes" : "Register Patient"}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Patient 360° Slide-over Drawer */}
      {profile && (
        <div className="drawer-backdrop" onClick={() => setProfile(null)}>
          <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 16 }}>
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <h2 style={{ margin: 0, fontSize: 22, fontWeight: 800 }}>
                    {profile.patient.first_name} {profile.patient.last_name}
                  </h2>
                  <span className="badge badge-teal">{profile.patient.blood_type || "—"}</span>
                </div>
                <div style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 4 }}>
                  {profile.patient.age} yrs · {profile.patient.gender} · {profile.patient.email || "No email"} · {profile.patient.phone || "No phone"}
                </div>
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 2 }}>{profile.patient.address}</div>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setProfile(null)}>
                <X size={16} />
              </button>
            </div>

            <div className="kpi-grid" style={{ gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 18 }}>
              <div className="kpi-card" style={{ padding: 12 }}>
                <div className="kpi-label">Visits</div>
                <div className="kpi-value" style={{ fontSize: 20 }}>{profile.appointment_count}</div>
              </div>
              <div className="kpi-card" style={{ padding: 12 }}>
                <div className="kpi-label">Encounters</div>
                <div className="kpi-value" style={{ fontSize: 20 }}>{profile.encounter_count}</div>
              </div>
              <div className="kpi-card" style={{ padding: 12 }}>
                <div className="kpi-label">Active Rx</div>
                <div className="kpi-value" style={{ fontSize: 20 }}>{profile.active_prescription_count}</div>
              </div>
              <div className="kpi-card" style={{ padding: 12 }}>
                <div className="kpi-label">Balance</div>
                <div className="kpi-value" style={{ fontSize: 18, color: Number(profile.patient.outstanding_balance) > 0 ? "var(--amber-600)" : "var(--emerald-600)" }}>
                  {formatCurrency(profile.patient.outstanding_balance)}
                </div>
              </div>
            </div>

            <div className="tabs">
              <button className={`tab-btn ${profileTab === "clinical" ? "active" : ""}`} onClick={() => setProfileTab("clinical")}>
                Encounters & Rx
              </button>
              <button className={`tab-btn ${profileTab === "appointments" ? "active" : ""}`} onClick={() => setProfileTab("appointments")}>
                Appointments ({profile.appointments.length})
              </button>
              <button className={`tab-btn ${profileTab === "billing" ? "active" : ""}`} onClick={() => setProfileTab("billing")}>
                Invoices ({profile.invoices.length})
              </button>
              <button className={`tab-btn ${profileTab === "audit" ? "active" : ""}`} onClick={() => setProfileTab("audit")}>
                Audit Logs ({profile.audit_logs.length})
              </button>
            </div>

            {profileTab === "clinical" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                <h4 style={{ margin: "4px 0 0", fontSize: 13.5, color: "var(--text-secondary)" }}>Prescriptions</h4>
                {profile.prescriptions.length === 0 ? (
                  <div style={{ color: "var(--text-muted)", fontSize: 13 }}>No prescriptions on record.</div>
                ) : (
                  profile.prescriptions.map((rx) => (
                    <div key={rx.id} style={{ border: "1px solid var(--border-light)", borderRadius: 12, padding: 12, background: "var(--bg-hover)" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <strong>{rx.medication_name} <span style={{ fontWeight: 500, color: "var(--text-muted)" }}>({rx.dosage})</span></strong>
                        <span className={`badge ${rx.is_active ? "badge-emerald" : "badge-slate"}`}>{rx.is_active ? "Active" : "Ended"}</span>
                      </div>
                      <div style={{ fontSize: 12.5, color: "var(--text-secondary)", marginTop: 4 }}>
                        {rx.frequency} · Refills: {rx.refills} · Prescribed by {rx.prescribed_by}
                      </div>
                    </div>
                  ))
                )}

                <h4 style={{ margin: "8px 0 0", fontSize: 13.5, color: "var(--text-secondary)" }}>Clinical Encounters</h4>
                {profile.encounters.length === 0 ? (
                  <div style={{ color: "var(--text-muted)", fontSize: 13 }}>No clinical encounters recorded.</div>
                ) : (
                  profile.encounters.map((enc) => (
                    <div key={enc.id} style={{ border: "1px solid var(--border-light)", borderRadius: 12, padding: 12 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 6 }}>
                        <strong>{formatDate(enc.encounter_date)}</strong>
                        <span style={{ color: "var(--text-muted)" }}>Provider: {enc.provider_name}</span>
                      </div>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 6 }}>
                        {enc.diagnoses.map((d) => (
                          <span key={d.code} className={`badge ${d.is_primary ? "badge-teal" : "badge-slate"}`}>
                            {d.code}: {d.description}
                          </span>
                        ))}
                      </div>
                      <div style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>{enc.notes || "No clinical notes."}</div>
                    </div>
                  ))
                )}
              </div>
            )}

            {profileTab === "appointments" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {profile.appointments.map((a) => (
                  <div key={a.id} style={{ border: "1px solid var(--border-light)", borderRadius: 12, padding: 12, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <div>
                      <div style={{ fontWeight: 700, fontSize: 13.5 }}>{a.department_name} · {a.provider_name}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        {formatDate(a.appointment_date)} ({a.start_time} – {a.end_time})
                      </div>
                      {a.reason && <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 2 }}>{a.reason}</div>}
                    </div>
                    <span className={statusBadgeClass(a.status)}>{a.status}</span>
                  </div>
                ))}
              </div>
            )}

            {profileTab === "billing" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {profile.invoices.map((inv) => (
                  <div key={inv.id} style={{ border: "1px solid var(--border-light)", borderRadius: 12, padding: 12, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <div>
                      <div style={{ fontWeight: 700 }} className="tabular">{formatCurrency(inv.total_amount)}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        Issued {formatDate(inv.issue_date)} · Paid {formatCurrency(inv.paid_amount)}
                      </div>
                    </div>
                    <span className={statusBadgeClass(inv.status)}>{inv.status}</span>
                  </div>
                ))}
              </div>
            )}

            {profileTab === "audit" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {profile.audit_logs.length === 0 ? (
                  <div style={{ color: "var(--text-muted)", fontSize: 13 }}>No mutations audited yet for this patient. Edit patient details to generate an audit record.</div>
                ) : (
                  profile.audit_logs.map((log) => (
                    <div key={log.id} style={{ border: "1px solid var(--border-light)", borderRadius: 12, padding: 12, fontSize: 12 }}>
                      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                        <span className="badge badge-indigo">{log.action}</span>
                        <span style={{ color: "var(--text-muted)" }}>{formatDate(log.changed_at)} by {log.changed_by}</span>
                      </div>
                      <pre className="mono" style={{ margin: 0, fontSize: 11, background: "var(--bg-subtle)", padding: 8, borderRadius: 8, overflowX: "auto" }}>
                        {JSON.stringify({ old: log.old_data, new: log.new_data }, null, 2)}
                      </pre>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
