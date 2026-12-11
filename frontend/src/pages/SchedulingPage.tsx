import React, { useCallback, useEffect, useState } from "react";
import { CalendarPlus, CheckCircle2, Search, ShieldAlert, UserPlus, X } from "lucide-react";
import { api } from "../api/client";
import type { Appointment, Department, Patient, Provider, ProviderUtilizationItem } from "../types/medicore";
import { formatDate, formatNumber, statusBadgeClass } from "../utils/format";

export const SchedulingPage: React.FC<{ onSelectPatient: (id: string) => void }> = ({
  onSelectPatient,
}) => {
  const [departments, setDepartments] = useState<Department[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [utilization, setUtilization] = useState<ProviderUtilizationItem[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);

  const [statusFilter, setStatusFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [provFilter, setProvFilter] = useState("");
  const [search, setSearch] = useState("");

  const [bookOpen, setBookOpen] = useState(false);
  const [providerOpen, setProviderOpen] = useState(false);
  const [providerSaving, setProviderSaving] = useState(false);
  const [providerError, setProviderError] = useState<string | null>(null);
  const [newProvider, setNewProvider] = useState({
    first_name: "",
    last_name: "",
    specialty: "",
    department_id: "",
    email: "",
    phone: "",
  });
  const [patientOptions, setPatientOptions] = useState<Patient[]>([]);
  const [patientQuery, setPatientQuery] = useState("");
  const [availabilityMsg, setAvailabilityMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [booking, setBooking] = useState({
    patient_id: "",
    provider_id: "",
    department_id: "",
    appointment_date: new Date().toISOString().slice(0, 10),
    start_time: "10:00",
    end_time: "11:00",
    reason: "",
  });

  useEffect(() => {
    Promise.all([
      api.listDepartments(),
      api.listProviders(),
      api.getProviderUtilization(),
    ]).then(([d, p, u]) => {
      setDepartments(d);
      setProviders(p);
      setUtilization(u);
      if (p.length > 0) {
        setBooking((b) => ({
          ...b,
          provider_id: p[0].id,
          department_id: p[0].department_id || "",
        }));
      }
    });
  }, []);

  const loadAppointments = useCallback(async () => {
    const res = await api.listAppointments({
      status: statusFilter || undefined,
      department_id: deptFilter || undefined,
      provider_id: provFilter || undefined,
      search: search || undefined,
      page,
      page_size: 15,
    });
    setAppointments(res.items);
    setTotal(res.total);
    setPages(res.pages);
  }, [statusFilter, deptFilter, provFilter, search, page]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadAppointments();
    }, 180);
    return () => clearTimeout(timer);
  }, [loadAppointments]);

  useEffect(() => {
    if (!bookOpen) return;
    api.listPatients({ search: patientQuery || undefined, page: 1, page_size: 12 }).then((res) => {
      setPatientOptions(res.items);
      if (!booking.patient_id && res.items.length > 0) {
        setBooking((b) => ({ ...b, patient_id: res.items[0].id }));
      }
    });
  }, [bookOpen, patientQuery]);

  const handleCheckSlot = async () => {
    if (!booking.provider_id) return;
    try {
      const res = await api.checkAvailability(
        booking.provider_id,
        booking.appointment_date,
        `${booking.start_time}:00`,
        `${booking.end_time}:00`
      );
      setAvailabilityMsg({
        ok: res.available,
        text: res.available
          ? "Slot is open — no provider conflicts detected."
          : "Conflict detected: Provider already has an active appointment in this window.",
      });
    } catch (e) {
      setAvailabilityMsg({ ok: false, text: (e as Error).message });
    }
  };

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      await api.createAppointment({
        ...booking,
        department_id: booking.department_id || null,
        start_time: `${booking.start_time}:00`,
        end_time: `${booking.end_time}:00`,
      });
      setBookOpen(false);
      setAvailabilityMsg(null);
      loadAppointments();
      api.getProviderUtilization().then(setUtilization);
    } catch (err) {
      setFormError((err as Error).message);
    }
  };

  const handleCreateProvider = async (e: React.FormEvent) => {
    e.preventDefault();
    setProviderError(null);
    setProviderSaving(true);
    try {
      const provider = await api.createProvider({
        ...newProvider,
        department_id: newProvider.department_id || null,
        phone: newProvider.phone || null,
      });
      setProviders((current) => [...current, provider]);
      setBooking((current) => ({
        ...current,
        provider_id: provider.id,
        department_id: provider.department_id || "",
      }));
      setNewProvider({
        first_name: "",
        last_name: "",
        specialty: "",
        department_id: "",
        email: "",
        phone: "",
      });
      setProviderOpen(false);
      api.getProviderUtilization().then(setUtilization);
    } catch (err) {
      setProviderError((err as Error).message);
    } finally {
      setProviderSaving(false);
    }
  };

  const handleStatusChange = async (id: string, nextStatus: string) => {
    await api.updateAppointmentStatus(id, nextStatus);
    loadAppointments();
  };

  const maxHours = Math.max(...utilization.map((u) => u.hours_booked), 1);

  return (
    <div>
      {/* Provider Utilization Leaderboard */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div className="card-header">
          <div>
            <h3 className="card-title">Provider Capacity & Booked Hours</h3>
            <p className="card-desc">Total non-cancelled clinical hours booked per practitioner with no-show ratios</p>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span className="badge badge-teal">{providers.length} Active Providers</span>
            <button className="btn btn-primary btn-sm" onClick={() => { setProviderError(null); setProviderOpen(true); }}>
              <UserPlus size={15} /> Add Provider
            </button>
          </div>
        </div>
        {providers.length === 0 && (
          <div className="alert-banner error">
            No providers are available yet. Add a provider before scheduling an appointment.
          </div>
        )}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(290px, 1fr))", gap: 14 }}>
          {utilization.slice(0, 12).map((u) => (
            <div key={u.provider_id} style={{ background: "var(--bg-hover)", border: "1px solid var(--border-light)", borderRadius: 12, padding: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                <strong style={{ fontSize: 13.5 }}>{u.provider_name}</strong>
                <span className="badge badge-sky tabular">{u.hours_booked}h</span>
              </div>
              <div style={{ fontSize: 11.5, color: "var(--text-muted)", marginBottom: 8 }}>
                {u.department_name} · {u.total_appointments} visits · {u.noshow_rate_pct}% no-show
              </div>
              <div style={{ height: 8, background: "#e2e8f0", borderRadius: 99, overflow: "hidden" }}>
                <div
                  style={{
                    width: `${(u.hours_booked / maxHours) * 100}%`,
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

      {/* Appointments Ledger */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Appointment Schedule & Slot Management</h3>
            <p className="card-desc">{formatNumber(total)} appointments · Double-booking prevention enforced automatically</p>
          </div>
          <button className="btn btn-primary" disabled={providers.length === 0} onClick={() => setBookOpen(true)}>
            <CalendarPlus size={16} /> Schedule Appointment
          </button>
        </div>

        <div className="toolbar">
          <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
            <Search size={15} style={{ position: "absolute", left: 11, top: 11, color: "var(--text-muted)" }} />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              placeholder="Search patient, provider, or visit reason…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <select className="select" style={{ width: 160 }} value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}>
            <option value="">All Statuses</option>
            <option value="Scheduled">Scheduled</option>
            <option value="Completed">Completed</option>
            <option value="No-Show">No-Show</option>
            <option value="Cancelled">Cancelled</option>
          </select>
          <select className="select" style={{ width: 180 }} value={deptFilter} onChange={(e) => { setDeptFilter(e.target.value); setPage(1); }}>
            <option value="">All Departments</option>
            {departments.map((d) => (
              <option key={d.id} value={d.id}>{d.name}</option>
            ))}
          </select>
          <select className="select" style={{ width: 200 }} value={provFilter} onChange={(e) => { setProvFilter(e.target.value); setPage(1); }}>
            <option value="">All Providers</option>
            {providers.map((p) => (
              <option key={p.id} value={p.id}>{p.first_name} {p.last_name}</option>
            ))}
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date & Time</th>
                <th>Patient</th>
                <th>Provider</th>
                <th>Department</th>
                <th>Reason</th>
                <th>Status</th>
                <th>Update Status</th>
              </tr>
            </thead>
            <tbody>
              {appointments.map((a) => (
                <tr key={a.id}>
                  <td className="tabular" style={{ whiteSpace: "nowrap" }}>
                    <strong>{formatDate(a.appointment_date)}</strong>
                    <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                      {a.start_time.slice(0, 5)} – {a.end_time.slice(0, 5)}
                    </div>
                  </td>
                  <td>
                    <span style={{ fontWeight: 700, cursor: "pointer", color: "var(--teal-600)" }} onClick={() => onSelectPatient(a.patient_id)}>
                      {a.patient_name}
                    </span>
                  </td>
                  <td>{a.provider_name}</td>
                  <td>
                    <span className="badge badge-slate">{a.department_name}</span>
                  </td>
                  <td style={{ maxWidth: 260, color: "var(--text-secondary)" }}>{a.reason || "—"}</td>
                  <td>
                    <span className={statusBadgeClass(a.status)}>{a.status}</span>
                  </td>
                  <td>
                    <select
                      className="select"
                      style={{ padding: "5px 8px", fontSize: 12, width: 130 }}
                      value={a.status}
                      onChange={(e) => handleStatusChange(a.id, e.target.value)}
                    >
                      <option value="Scheduled">Scheduled</option>
                      <option value="Completed">Completed</option>
                      <option value="No-Show">No-Show</option>
                      <option value="Cancelled">Cancelled</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="pagination">
          <span>Page <strong>{page}</strong> of <strong>{pages}</strong> ({formatNumber(total)} appointments)</span>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <button className="btn btn-secondary btn-sm" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      </div>

      {/* Book Appointment Modal */}
      {bookOpen && (
        <div className="modal-backdrop" onClick={() => setBookOpen(false)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div>
                <h3 className="card-title">Schedule Appointment</h3>
                <p className="card-desc">Mirrors `schedule_appointment()` with real-time slot conflict verification</p>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setBookOpen(false)}>
                <X size={15} />
              </button>
            </div>
            {formError && <div className="alert-banner error">{formError}</div>}
            {availabilityMsg && (
              <div className={`alert-banner ${availabilityMsg.ok ? "success" : "error"}`}>
                {availabilityMsg.ok ? <CheckCircle2 size={16} /> : <ShieldAlert size={16} />}
                {availabilityMsg.text}
              </div>
            )}
            <form onSubmit={handleBook}>
              <div className="form-grid">
                <div className="form-field" style={{ gridColumn: "1 / -1" }}>
                  <label>Filter Patient</label>
                  <input className="input" placeholder="Type patient name…" value={patientQuery} onChange={(e) => setPatientQuery(e.target.value)} />
                </div>
                <div className="form-field" style={{ gridColumn: "1 / -1" }}>
                  <label>Patient *</label>
                  <select className="select" required value={booking.patient_id} onChange={(e) => setBooking({ ...booking, patient_id: e.target.value })}>
                    {patientOptions.map((p) => (
                      <option key={p.id} value={p.id}>{p.first_name} {p.last_name} ({p.email || p.dob})</option>
                    ))}
                  </select>
                </div>
                <div className="form-field">
                  <label>Provider *</label>
                  <select
                    className="select"
                    required
                    value={booking.provider_id}
                    onChange={(e) => {
                      const prov = providers.find((p) => p.id === e.target.value);
                      setBooking({
                        ...booking,
                        provider_id: e.target.value,
                        department_id: prov?.department_id || "",
                      });
                    }}
                  >
                    {providers.map((p) => (
                      <option key={p.id} value={p.id}>{p.first_name} {p.last_name} ({p.department_name || "No department"})</option>
                    ))}
                  </select>
                </div>
                <div className="form-field">
                  <label>Department</label>
                  <select className="select" value={booking.department_id} onChange={(e) => setBooking({ ...booking, department_id: e.target.value })}>
                    <option value="">No department</option>
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>{d.name}</option>
                    ))}
                  </select>
                </div>
                <div className="form-field">
                  <label>Date *</label>
                  <input className="input" type="date" required value={booking.appointment_date} onChange={(e) => setBooking({ ...booking, appointment_date: e.target.value })} />
                </div>
                <div className="form-field" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                  <div>
                    <label>Start *</label>
                    <input className="input" type="time" required value={booking.start_time} onChange={(e) => setBooking({ ...booking, start_time: e.target.value })} />
                  </div>
                  <div>
                    <label>End *</label>
                    <input className="input" type="time" required value={booking.end_time} onChange={(e) => setBooking({ ...booking, end_time: e.target.value })} />
                  </div>
                </div>
                <div className="form-field" style={{ gridColumn: "1 / -1" }}>
                  <label>Reason for Visit</label>
                  <input className="input" placeholder="e.g., Follow-up blood pressure check" value={booking.reason} onChange={(e) => setBooking({ ...booking, reason: e.target.value })} />
                </div>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 20 }}>
                <button type="button" className="btn btn-secondary" onClick={handleCheckSlot}>
                  Check Availability
                </button>
                <div style={{ display: "flex", gap: 10 }}>
                  <button type="button" className="btn btn-secondary" onClick={() => setBookOpen(false)}>Cancel</button>
                  <button type="submit" className="btn btn-primary">Confirm Booking</button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {providerOpen && (
        <div className="modal-backdrop" onClick={() => setProviderOpen(false)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div>
                <h3 className="card-title">Add Provider</h3>
                <p className="card-desc">Create a provider who can be selected for appointments.</p>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setProviderOpen(false)}>
                <X size={15} />
              </button>
            </div>
            {providerError && <div className="alert-banner error">{providerError}</div>}
            <form onSubmit={handleCreateProvider}>
              <div className="form-grid">
                <div className="form-field">
                  <label htmlFor="provider-first-name">First name *</label>
                  <input
                    id="provider-first-name"
                    className="input"
                    required
                    maxLength={100}
                    value={newProvider.first_name}
                    onChange={(e) => setNewProvider({ ...newProvider, first_name: e.target.value })}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="provider-last-name">Last name *</label>
                  <input
                    id="provider-last-name"
                    className="input"
                    required
                    maxLength={100}
                    value={newProvider.last_name}
                    onChange={(e) => setNewProvider({ ...newProvider, last_name: e.target.value })}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="provider-specialty">Specialty *</label>
                  <input
                    id="provider-specialty"
                    className="input"
                    required
                    maxLength={100}
                    value={newProvider.specialty}
                    onChange={(e) => setNewProvider({ ...newProvider, specialty: e.target.value })}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="provider-department">Department</label>
                  <select
                    id="provider-department"
                    className="select"
                    value={newProvider.department_id}
                    onChange={(e) => setNewProvider({ ...newProvider, department_id: e.target.value })}
                  >
                    <option value="">No department</option>
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>{d.name}</option>
                    ))}
                  </select>
                </div>
                <div className="form-field">
                  <label htmlFor="provider-email">Email *</label>
                  <input
                    id="provider-email"
                    className="input"
                    type="email"
                    required
                    maxLength={255}
                    value={newProvider.email}
                    onChange={(e) => setNewProvider({ ...newProvider, email: e.target.value })}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="provider-phone">Phone</label>
                  <input
                    id="provider-phone"
                    className="input"
                    type="tel"
                    maxLength={20}
                    value={newProvider.phone}
                    onChange={(e) => setNewProvider({ ...newProvider, phone: e.target.value })}
                  />
                </div>
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 20 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setProviderOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={providerSaving}>
                  {providerSaving ? "Adding…" : "Add Provider"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
