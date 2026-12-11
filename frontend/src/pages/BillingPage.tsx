import React, { useCallback, useEffect, useState } from "react";
import { CreditCard, DollarSign, Search, X } from "lucide-react";
import { api } from "../api/client";
import { DonutChart } from "../components/Charts";
import type { BillingSummary, Invoice } from "../types/medicore";
import { formatCurrency, formatDate, formatNumber, statusBadgeClass } from "../utils/format";

export const BillingPage: React.FC<{ onSelectPatient: (id: string) => void }> = ({
  onSelectPatient,
}) => {
  const [summary, setSummary] = useState<BillingSummary | null>(null);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");

  const [payingInvoice, setPayingInvoice] = useState<Invoice | null>(null);
  const [payAmount, setPayAmount] = useState("");
  const [payMethod, setPayMethod] = useState("Credit Card");
  const [payRef, setPayRef] = useState("");
  const [payError, setPayError] = useState<string | null>(null);

  const loadSummary = useCallback(() => {
    api.getBillingSummary().then(setSummary);
  }, []);

  const loadInvoices = useCallback(async () => {
    const res = await api.listInvoices({
      status: statusFilter || undefined,
      search: search || undefined,
      page,
      page_size: 15,
    });
    setInvoices(res.items);
    setTotal(res.total);
    setPages(res.pages);
  }, [statusFilter, search, page]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadInvoices();
    }, 180);
    return () => clearTimeout(timer);
  }, [loadInvoices]);

  const openPayModal = (inv: Invoice) => {
    setPayingInvoice(inv);
    setPayAmount(String(inv.balance_due));
    setPayMethod("Credit Card");
    setPayRef(`REF-${Math.floor(1000 + Math.random() * 9000)}`);
    setPayError(null);
  };

  const handlePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payingInvoice) return;
    setPayError(null);
    try {
      await api.recordPayment({
        invoice_id: payingInvoice.id,
        amount: Number(payAmount),
        payment_method: payMethod,
        reference_number: payRef || null,
      });
      setPayingInvoice(null);
      loadSummary();
      loadInvoices();
    } catch (err) {
      setPayError((err as Error).message);
    }
  };

  const methodPalette = ["#0d9488", "#0284c7", "#10b981", "#6366f1", "#f59e0b"];

  return (
    <div>
      {summary && (
        <>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-header">
                <span className="kpi-label">Total Billed</span>
                <div className="kpi-icon" style={{ background: "var(--sky-50)", color: "var(--sky-600)" }}>
                  <DollarSign size={18} />
                </div>
              </div>
              <div className="kpi-value tabular">{formatCurrency(summary.total_billed)}</div>
              <div className="kpi-foot">
                <span>{formatNumber(summary.paid_count + summary.partially_paid_count + summary.unpaid_count)} invoices</span>
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-header">
                <span className="kpi-label">Total Collected</span>
                <div className="kpi-icon" style={{ background: "var(--emerald-50)", color: "var(--emerald-600)" }}>
                  <CreditCard size={18} />
                </div>
              </div>
              <div className="kpi-value tabular">{formatCurrency(summary.total_collected)}</div>
              <div className="kpi-foot">
                <span className="badge badge-emerald">{summary.collection_rate_pct}% Collection Rate</span>
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-header">
                <span className="kpi-label">Outstanding AR</span>
              </div>
              <div className="kpi-value tabular" style={{ color: "var(--amber-600)" }}>
                {formatCurrency(summary.total_outstanding)}
              </div>
              <div className="kpi-foot">
                <span className="badge badge-amber">{formatNumber(summary.unpaid_count)} Unpaid</span>
                <span>{formatNumber(summary.partially_paid_count)} Partial</span>
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-header">
                <span className="kpi-label">Past-Due Invoices</span>
              </div>
              <div className="kpi-value tabular" style={{ color: "var(--rose-600)" }}>
                {formatNumber(summary.overdue_count)}
              </div>
              <div className="kpi-foot">
                <span className="badge badge-rose">Action Required</span>
              </div>
            </div>
          </div>

          <div className="grid-2" style={{ marginBottom: 20 }}>
            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">Settlement Channels</h3>
                  <p className="card-desc">Collected dollar volume by payment method</p>
                </div>
              </div>
              <DonutChart
                centerLabel="Collected"
                centerValue={formatCurrency(summary.total_collected)}
                formatVal={(v) => formatCurrency(v)}
                slices={summary.payment_methods.map((m, i) => ({
                  label: m.method,
                  value: m.total_amount,
                  color: methodPalette[i % methodPalette.length],
                }))}
              />
            </div>

            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">Invoice Status Breakdown</h3>
                  <p className="card-desc">Live ledger settlement distribution</p>
                </div>
              </div>
              <DonutChart
                centerLabel="Invoices"
                centerValue={formatNumber(summary.paid_count + summary.partially_paid_count + summary.unpaid_count)}
                slices={[
                  { label: "Paid", value: summary.paid_count, color: "#10b981" },
                  { label: "Partially Paid", value: summary.partially_paid_count, color: "#0ea5e9" },
                  { label: "Unpaid", value: summary.unpaid_count, color: "#f59e0b" },
                ]}
              />
            </div>
          </div>
        </>
      )}

      {/* Invoices Table */}
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Billing & Payment Settlement Ledger</h3>
            <p className="card-desc">{formatNumber(total)} invoices · Payments automatically recalculate invoice status</p>
          </div>
        </div>

        <div className="toolbar">
          <div style={{ position: "relative", flex: 1, minWidth: 220 }}>
            <Search size={15} style={{ position: "absolute", left: 11, top: 11, color: "var(--text-muted)" }} />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              placeholder="Search patient name or email…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <select className="select" style={{ width: 180 }} value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}>
            <option value="">All Statuses</option>
            <option value="Unpaid">Unpaid</option>
            <option value="Partially Paid">Partially Paid</option>
            <option value="Paid">Paid</option>
            <option value="Cancelled">Cancelled</option>
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Invoice ID</th>
                <th>Patient</th>
                <th>Issue / Due</th>
                <th>Total</th>
                <th>Paid</th>
                <th>Balance Due</th>
                <th>Status</th>
                <th style={{ textAlign: "right" }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map((inv) => (
                <tr key={inv.id}>
                  <td className="mono" style={{ fontSize: 12 }}>{inv.id.slice(0, 8)}</td>
                  <td>
                    <span style={{ fontWeight: 700, color: "var(--teal-600)", cursor: "pointer" }} onClick={() => onSelectPatient(inv.patient_id)}>
                      {inv.patient_name}
                    </span>
                  </td>
                  <td className="tabular" style={{ fontSize: 12.5 }}>
                    {formatDate(inv.issue_date)}
                    <div style={{ color: "var(--text-muted)" }}>Due {formatDate(inv.due_date)}</div>
                  </td>
                  <td className="tabular" style={{ fontWeight: 700 }}>{formatCurrency(inv.total_amount)}</td>
                  <td className="tabular" style={{ color: "var(--emerald-600)" }}>{formatCurrency(inv.paid_amount)}</td>
                  <td className="tabular" style={{ fontWeight: 700, color: Number(inv.balance_due) > 0 ? "var(--amber-600)" : "var(--text-muted)" }}>
                    {formatCurrency(inv.balance_due)}
                  </td>
                  <td><span className={statusBadgeClass(inv.status)}>{inv.status}</span></td>
                  <td style={{ textAlign: "right" }}>
                    {inv.status !== "Paid" && inv.status !== "Cancelled" ? (
                      <button className="btn btn-primary btn-sm" onClick={() => openPayModal(inv)}>
                        Record Payment
                      </button>
                    ) : (
                      <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Settled</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="pagination">
          <span>Page <strong>{page}</strong> of <strong>{pages}</strong></span>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <button className="btn btn-secondary btn-sm" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </div>
      </div>

      {/* Record Payment Modal */}
      {payingInvoice && (
        <div className="modal-backdrop" onClick={() => setPayingInvoice(null)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="card-header">
              <div>
                <h3 className="card-title">Process Payment</h3>
                <p className="card-desc">
                  {payingInvoice.patient_name} · Remaining balance: <strong>{formatCurrency(payingInvoice.balance_due)}</strong>
                </p>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setPayingInvoice(null)}>
                <X size={15} />
              </button>
            </div>
            {payError && <div className="alert-banner error">{payError}</div>}
            <form onSubmit={handlePayment}>
              <div className="form-grid">
                <div className="form-field">
                  <label>Payment Amount ($) *</label>
                  <input
                    className="input"
                    type="number"
                    step="0.01"
                    min="0.01"
                    max={Number(payingInvoice.balance_due)}
                    required
                    value={payAmount}
                    onChange={(e) => setPayAmount(e.target.value)}
                  />
                </div>
                <div className="form-field">
                  <label>Method *</label>
                  <select className="select" value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                    <option value="Credit Card">Credit Card</option>
                    <option value="Insurance">Insurance</option>
                    <option value="Cash">Cash</option>
                    <option value="Bank Transfer">Bank Transfer</option>
                  </select>
                </div>
                <div className="form-field" style={{ gridColumn: "1 / -1" }}>
                  <label>Reference Number</label>
                  <input className="input" value={payRef} onChange={(e) => setPayRef(e.target.value)} />
                </div>
              </div>
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 20 }}>
                <button type="button" className="btn btn-secondary" onClick={() => setPayingInvoice(null)}>Cancel</button>
                <button type="submit" className="btn btn-primary">Submit Payment</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
