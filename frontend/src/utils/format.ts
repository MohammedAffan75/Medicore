export function formatCurrency(value: number | string | undefined): string {
  const num = Number(value ?? 0);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: num >= 10000 ? 0 : 2,
  }).format(num);
}

export function formatNumber(value: number | string | undefined): string {
  return new Intl.NumberFormat("en-US").format(Number(value ?? 0));
}

export function formatDate(value?: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function statusBadgeClass(status: string): string {
  switch (status) {
    case "Completed":
    case "Paid":
      return "badge badge-emerald";
    case "Scheduled":
    case "Partially Paid":
      return "badge badge-sky";
    case "No-Show":
    case "Unpaid":
      return "badge badge-amber";
    case "Cancelled":
      return "badge badge-rose";
    default:
      return "badge badge-slate";
  }
}
