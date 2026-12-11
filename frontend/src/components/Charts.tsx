import React, { useState } from "react";
import { formatCurrency, formatNumber } from "../utils/format";

/* -------------------------------------------------------------------------
 * 1. Dual Monthly Revenue + Cumulative Curve SVG Chart
 * ------------------------------------------------------------------------- */
interface RevenuePoint {
  month: string;
  revenue: number;
  cumulative_revenue: number;
  payment_count: number;
}

export const RevenueTrendChart: React.FC<{ data: RevenuePoint[] }> = ({ data }) => {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  if (!data.length) {
    return <div style={{ padding: 32, color: "var(--text-muted)", textAlign: "center" }}>No payment history available</div>;
  }

  const W = 740;
  const H = 260;
  const pad = { top: 20, right: 56, bottom: 36, left: 54 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;

  const maxRev = Math.max(...data.map((d) => d.revenue), 1);
  const maxCum = Math.max(...data.map((d) => d.cumulative_revenue), 1);
  const stepX = plotW / Math.max(data.length, 1);
  const barW = Math.max(8, Math.min(24, stepX * 0.54));

  const cumPoints = data.map((d, i) => {
    const x = pad.left + i * stepX + stepX / 2;
    const y = pad.top + plotH - (d.cumulative_revenue / maxCum) * plotH;
    return { x, y };
  });

  const linePath = cumPoints
    .map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`)
    .join(" ");
  const areaPath =
    `${linePath} L${cumPoints[cumPoints.length - 1].x.toFixed(1)},${(pad.top + plotH).toFixed(1)} ` +
    `L${cumPoints[0].x.toFixed(1)},${(pad.top + plotH).toFixed(1)} Z`;

  const active = hoverIdx !== null ? data[hoverIdx] : null;

  return (
    <div style={{ position: "relative" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, fontSize: 12 }}>
        <div style={{ display: "flex", gap: 16 }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--text-secondary)" }}>
            <span style={{ width: 10, height: 10, borderRadius: 3, background: "#0ea5e9", display: "inline-block" }} />
            Monthly Payments
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--text-secondary)" }}>
            <span style={{ width: 14, height: 3, borderRadius: 2, background: "#0d9488", display: "inline-block" }} />
            Cumulative Revenue
          </span>
        </div>
        {active && (
          <div className="badge badge-teal tabular">
            {active.month}: {formatCurrency(active.revenue)} ({active.payment_count} txns) · Cum: {formatCurrency(active.cumulative_revenue)}
          </div>
        )}
      </div>

      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", height: "auto", overflow: "visible" }}>
        <defs>
          <linearGradient id="cumAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0d9488" stopOpacity="0.18" />
            <stop offset="100%" stopColor="#0d9488" stopOpacity="0.01" />
          </linearGradient>
          <linearGradient id="barSkyGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0ea5e9" stopOpacity="0.92" />
            <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.55" />
          </linearGradient>
        </defs>

        {/* Horizontal grid lines */}
        {[0, 0.25, 0.5, 0.75, 1].map((t) => {
          const y = pad.top + plotH * (1 - t);
          return (
            <g key={t}>
              <line x1={pad.left} y1={y} x2={W - pad.right} y2={y} stroke="#e2e8f0" strokeDasharray={t === 0 ? undefined : "3 3"} />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="10.5" fill="#64748b">
                ${Math.round((maxRev * t) / 1000)}k
              </text>
              <text x={W - pad.right + 8} y={y + 4} textAnchor="start" fontSize="10.5" fill="#0d9488">
                ${Math.round((maxCum * t) / 1000)}k
              </text>
            </g>
          );
        })}

        {/* Cumulative Area */}
        <path d={areaPath} fill="url(#cumAreaGrad)" />

        {/* Monthly Bars */}
        {data.map((d, i) => {
          const barH = (d.revenue / maxRev) * plotH;
          const x = pad.left + i * stepX + (stepX - barW) / 2;
          const y = pad.top + plotH - barH;
          const isHovered = hoverIdx === i;
          return (
            <g
              key={d.month}
              onMouseEnter={() => setHoverIdx(i)}
              onMouseLeave={() => setHoverIdx(null)}
              style={{ cursor: "pointer" }}
            >
              <rect
                x={pad.left + i * stepX}
                y={pad.top}
                width={stepX}
                height={plotH}
                fill={isHovered ? "rgba(13,148,136,0.05)" : "transparent"}
              />
              <rect
                x={x}
                y={y}
                width={barW}
                height={Math.max(2, barH)}
                rx={4}
                fill={isHovered ? "#0284c7" : "url(#barSkyGrad)"}
              />
              {(i % Math.ceil(data.length / 8) === 0 || i === data.length - 1) && (
                <text
                  x={pad.left + i * stepX + stepX / 2}
                  y={H - 12}
                  textAnchor="middle"
                  fontSize="10.5"
                  fill="#64748b"
                >
                  {d.month.slice(2)}
                </text>
              )}
            </g>
          );
        })}

        {/* Cumulative Line */}
        <path d={linePath} fill="none" stroke="#0d9488" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />

        {cumPoints.map((pt, i) => (
          <circle
            key={i}
            cx={pt.x}
            cy={pt.y}
            r={hoverIdx === i ? 5 : 2.8}
            fill={hoverIdx === i ? "#0d9488" : "#ffffff"}
            stroke="#0d9488"
            strokeWidth="2"
            style={{ pointerEvents: "none" }}
          />
        ))}
      </svg>
    </div>
  );
};

/* -------------------------------------------------------------------------
 * 2. Donut Chart with Interactive Slice Focus
 * ------------------------------------------------------------------------- */
export interface DonutSlice {
  label: string;
  value: number;
  color: string;
}

export const DonutChart: React.FC<{
  slices: DonutSlice[];
  centerLabel: string;
  centerValue: string;
  formatVal?: (v: number) => string;
}> = ({ slices, centerLabel, centerValue, formatVal = formatNumber }) => {
  const [activeIdx, setActiveIdx] = useState<number | null>(null);
  const total = slices.reduce((acc, s) => acc + s.value, 0) || 1;
  const r = 56;
  const c = 2 * Math.PI * r;

  let offset = 0;
  const active = activeIdx !== null ? slices[activeIdx] : null;

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 20, flexWrap: "wrap" }}>
      <svg width="150" height="150" viewBox="0 0 150 150" style={{ flexShrink: 0 }}>
        <circle cx="75" cy="75" r={r} fill="none" stroke="#f1f5f9" strokeWidth="18" />
        {slices.map((s, idx) => {
          const frac = s.value / total;
          const dash = frac * c;
          const dashOffset = -offset;
          offset += dash;
          return (
            <circle
              key={s.label}
              cx="75"
              cy="75"
              r={r}
              fill="none"
              stroke={s.color}
              strokeWidth={activeIdx === idx ? 22 : 18}
              strokeDasharray={`${Math.max(0, dash - 1.5)} ${c}`}
              strokeDashoffset={dashOffset}
              transform="rotate(-90 75 75)"
              style={{ cursor: "pointer", transition: "stroke-width 0.15s ease" }}
              onMouseEnter={() => setActiveIdx(idx)}
              onMouseLeave={() => setActiveIdx(null)}
            />
          );
        })}
        <text x="75" y="70" textAnchor="middle" fontSize="18" fontWeight="800" fill="#0f172a">
          {active ? formatVal(active.value) : centerValue}
        </text>
        <text x="75" y="88" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#64748b">
          {active ? active.label : centerLabel}
        </text>
      </svg>

      <div style={{ flex: 1, minWidth: 140, display: "flex", flexDirection: "column", gap: 7 }}>
        {slices.map((s, idx) => {
          const pct = ((s.value / total) * 100).toFixed(1);
          return (
            <div
              key={s.label}
              onMouseEnter={() => setActiveIdx(idx)}
              onMouseLeave={() => setActiveIdx(null)}
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                fontSize: 12.5,
                padding: "3px 6px",
                borderRadius: 6,
                background: activeIdx === idx ? "var(--bg-subtle)" : "transparent",
                cursor: "pointer",
              }}
            >
              <span style={{ display: "inline-flex", alignItems: "center", gap: 7, color: "var(--text-secondary)", fontWeight: 600 }}>
                <span style={{ width: 9, height: 9, borderRadius: 99, background: s.color }} />
                {s.label}
              </span>
              <span className="tabular" style={{ fontWeight: 700, color: "var(--text-primary)" }}>
                {formatVal(s.value)} <span style={{ color: "var(--text-muted)", fontWeight: 500 }}>({pct}%)</span>
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/* -------------------------------------------------------------------------
 * 3. Stacked Department Appointment Outcomes
 * ------------------------------------------------------------------------- */
interface DeptStat {
  department_name: string;
  total_appointments: number;
  completed_count: number;
  scheduled_count: number;
  noshow_count: number;
  cancelled_count: number;
  noshow_rate_pct: number;
  avg_wait_days: number;
}

export const DepartmentStackedChart: React.FC<{ data: DeptStat[] }> = ({ data }) => {
  const maxTotal = Math.max(...data.map((d) => d.total_appointments), 1);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 11 }}>
      <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 11.5, color: "var(--text-secondary)", marginBottom: 4 }}>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <span style={{ width: 9, height: 9, borderRadius: 2, background: "#10b981" }} /> Completed
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <span style={{ width: 9, height: 9, borderRadius: 2, background: "#0ea5e9" }} /> Scheduled
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <span style={{ width: 9, height: 9, borderRadius: 2, background: "#f59e0b" }} /> No-Show
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <span style={{ width: 9, height: 9, borderRadius: 2, background: "#f43f5e" }} /> Cancelled
        </span>
      </div>

      {data.map((d) => {
        const wTotal = (d.total_appointments / maxTotal) * 100;
        const t = d.total_appointments || 1;
        return (
          <div key={d.department_name}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 4 }}>
              <span style={{ fontWeight: 700, color: "var(--text-primary)" }}>{d.department_name}</span>
              <span className="tabular" style={{ color: "var(--text-muted)", fontSize: 12 }}>
                {formatNumber(d.total_appointments)} visits ·{" "}
                <span style={{ color: d.noshow_rate_pct > 18 ? "var(--rose-600)" : "var(--amber-600)", fontWeight: 700 }}>
                  {d.noshow_rate_pct}% no-show
                </span>{" "}
                · {d.avg_wait_days}d wait
              </span>
            </div>
            <div style={{ width: "100%", height: 11, background: "#f1f5f9", borderRadius: 99, overflow: "hidden" }}>
              <div style={{ width: `${wTotal}%`, height: "100%", display: "flex" }}>
                <div style={{ width: `${(d.completed_count / t) * 100}%`, background: "#10b981" }} title={`Completed: ${d.completed_count}`} />
                <div style={{ width: `${(d.scheduled_count / t) * 100}%`, background: "#0ea5e9" }} title={`Scheduled: ${d.scheduled_count}`} />
                <div style={{ width: `${(d.noshow_count / t) * 100}%`, background: "#f59e0b" }} title={`No-Show: ${d.noshow_count}`} />
                <div style={{ width: `${(d.cancelled_count / t) * 100}%`, background: "#f43f5e" }} title={`Cancelled: ${d.cancelled_count}`} />
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* -------------------------------------------------------------------------
 * 4. Age Group Vertical Bar Chart
 * ------------------------------------------------------------------------- */
export const AgeDistributionChart: React.FC<{ data: { group: string; count: number }[] }> = ({ data }) => {
  const maxVal = Math.max(...data.map((d) => d.count), 1);

  return (
    <div style={{ display: "flex", alignItems: "flex-end", gap: 12, height: 170, paddingTop: 18 }}>
      {data.map((d) => {
        const pct = (d.count / maxVal) * 100;
        return (
          <div key={d.group} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", height: "100%" }}>
            <div style={{ fontSize: 11.5, fontWeight: 700, color: "var(--text-primary)", marginBottom: 6 }} className="tabular">
              {formatNumber(d.count)}
            </div>
            <div style={{ flex: 1, width: "100%", display: "flex", alignItems: "flex-end", justifyContent: "center" }}>
              <div
                style={{
                  width: "72%",
                  height: `${Math.max(8, pct)}%`,
                  background: "linear-gradient(180deg, #0d9488 0%, #5eead4 100%)",
                  borderRadius: "8px 8px 4px 4px",
                  transition: "height 0.25s ease",
                }}
              />
            </div>
            <div style={{ fontSize: 11.5, fontWeight: 600, color: "var(--text-muted)", marginTop: 7 }}>{d.group}</div>
          </div>
        );
      })}
    </div>
  );
};

/* -------------------------------------------------------------------------
 * 5. Grouped Horizontal Bar Chart (Diagnosis Billed vs Paid)
 * ------------------------------------------------------------------------- */
export const DiagnosisRevenueChart: React.FC<{
  data: { category: string; encounter_count: number; total_billed: number; total_paid: number }[];
}> = ({ data }) => {
  const maxVal = Math.max(...data.map((d) => d.total_billed), 1);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", gap: 14, fontSize: 12, color: "var(--text-secondary)" }}>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: 2, background: "#0284c7" }} /> Billed
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: 2, background: "#10b981" }} /> Collected
        </span>
      </div>
      {data.slice(0, 10).map((item) => (
        <div key={item.category}>
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12.5, marginBottom: 4 }}>
            <span style={{ fontWeight: 700 }}>{item.category}</span>
            <span className="tabular" style={{ color: "var(--text-muted)", fontSize: 12 }}>
              {formatCurrency(item.total_billed)} billed ·{" "}
              <strong style={{ color: "var(--emerald-600)" }}>{formatCurrency(item.total_paid)}</strong> paid ({item.encounter_count} visits)
            </span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
            <div style={{ height: 7, background: "#f1f5f9", borderRadius: 99, overflow: "hidden" }}>
              <div style={{ width: `${(item.total_billed / maxVal) * 100}%`, height: "100%", background: "#0284c7", borderRadius: 99 }} />
            </div>
            <div style={{ height: 7, background: "#f1f5f9", borderRadius: 99, overflow: "hidden" }}>
              <div style={{ width: `${(item.total_paid / maxVal) * 100}%`, height: "100%", background: "#10b981", borderRadius: 99 }} />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};
