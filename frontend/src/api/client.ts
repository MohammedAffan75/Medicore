import type {
  Appointment,
  BillingSummary,
  ComorbidityItem,
  DashboardKPIs,
  DatabaseOverview,
  DemographicsBreakdown,
  Department,
  DepartmentAppointmentStat,
  Diagnosis,
  DiagnosisRevenueItem,
  HealthStatus,
  Invoice,
  Medication,
  MedicationCategoryStat,
  MonthlyRevenuePoint,
  OperationalAlerts,
  PaginatedResponse,
  Patient,
  PatientProfile,
  Prescription,
  ProviderCreate,
  Provider,
  ProviderUtilizationItem,
  TopDepartmentMedication,
} from "../types/medicore";

const API_BASE = "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      message = data.message || data.detail?.[0]?.msg || data.detail || message;
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(message);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthStatus>("/health"),

  // Reports & Visualizations
  getOverviewKPIs: () => request<DashboardKPIs>("/reports/overview"),
  getMonthlyRevenue: () => request<MonthlyRevenuePoint[]>("/reports/revenue"),
  getDepartmentStats: () => request<DepartmentAppointmentStat[]>("/reports/departments"),
  getDemographics: () => request<DemographicsBreakdown>("/reports/demographics"),
  getProviderUtilization: () => request<ProviderUtilizationItem[]>("/reports/providers/utilization"),
  getDiagnosisRevenue: () => request<DiagnosisRevenueItem[]>("/reports/diagnoses/revenue"),
  getComorbidities: (limit = 10) => request<ComorbidityItem[]>(`/reports/diagnoses/comorbidities?limit=${limit}`),
  getTopDeptMeds: (topN = 5) =>
    request<TopDepartmentMedication[]>(`/reports/medications/top-by-department?top_n=${topN}`),
  getMedCategories: () => request<MedicationCategoryStat[]>("/reports/medications/categories"),
  getAlerts: () => request<OperationalAlerts>("/reports/alerts"),
  getDatabaseOverview: () => request<DatabaseOverview>("/reports/database-overview"),
  validateEtlPreview: (entity: string, file: File) => {
    const form = new FormData();
    form.append("entity", entity);
    form.append("file", file);
    return request<{
      entity: string;
      filename: string;
      total_rows: number;
      valid_rows: number;
      rejected_rows: number;
      errors: string[];
      preview: Record<string, unknown>[];
      columns: string[];
    }>("/reports/etl/validate-preview", { method: "POST", body: form });
  },

  // Patients
  listPatients: (params: {
    search?: string;
    gender?: string;
    blood_type?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.search) qs.set("search", params.search);
    if (params.gender) qs.set("gender", params.gender);
    if (params.blood_type) qs.set("blood_type", params.blood_type);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    return request<PaginatedResponse<Patient>>(`/patients?${qs.toString()}`);
  },
  getPatientProfile: (id: string) => request<PatientProfile>(`/patients/${id}/profile`),
  createPatient: (payload: Record<string, unknown>) =>
    request<Patient>("/patients", { method: "POST", body: JSON.stringify(payload) }),
  updatePatient: (id: string, payload: Record<string, unknown>) =>
    request<Patient>(`/patients/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deletePatient: (id: string) =>
    request<void>(`/patients/${id}`, { method: "DELETE" }),

  // Scheduling
  listDepartments: () => request<Department[]>("/departments"),
  listProviders: (departmentId?: string) =>
    request<Provider[]>(departmentId ? `/providers?department_id=${departmentId}` : "/providers"),
  createProvider: (payload: ProviderCreate) =>
    request<Provider>("/providers", { method: "POST", body: JSON.stringify(payload) }),
  checkAvailability: (
    providerId: string,
    appointmentDate: string,
    startTime: string,
    endTime: string
  ) =>
    request<{ available: boolean }>(
      `/providers/${providerId}/availability?appointment_date=${appointmentDate}&start_time=${startTime}&end_time=${endTime}`
    ),
  listAppointments: (params: {
    status?: string;
    department_id?: string;
    provider_id?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set("status", params.status);
    if (params.department_id) qs.set("department_id", params.department_id);
    if (params.provider_id) qs.set("provider_id", params.provider_id);
    if (params.search) qs.set("search", params.search);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    return request<PaginatedResponse<Appointment>>(`/appointments?${qs.toString()}`);
  },
  createAppointment: (payload: Record<string, unknown>) =>
    request<Appointment>("/appointments", { method: "POST", body: JSON.stringify(payload) }),
  updateAppointmentStatus: (id: string, status: string) =>
    request<Appointment>(`/appointments/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  // Clinical
  listDiagnoses: () => request<Diagnosis[]>("/clinical/diagnoses"),
  listMedications: () => request<Medication[]>("/clinical/medications"),
  listPrescriptions: (params: {
    active_only?: boolean;
    category?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.active_only) qs.set("active_only", "true");
    if (params.category) qs.set("category", params.category);
    if (params.search) qs.set("search", params.search);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    return request<PaginatedResponse<Prescription>>(`/clinical/prescriptions?${qs.toString()}`);
  },
  createEncounter: (payload: Record<string, unknown>) =>
    request("/clinical/encounters", { method: "POST", body: JSON.stringify(payload) }),

  // Billing
  getBillingSummary: () => request<BillingSummary>("/billing/summary"),
  listInvoices: (params: {
    status?: string;
    search?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set("status", params.status);
    if (params.search) qs.set("search", params.search);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    return request<PaginatedResponse<Invoice>>(`/billing/invoices?${qs.toString()}`);
  },
  recordPayment: (payload: Record<string, unknown>) =>
    request<Invoice>("/billing/payments", { method: "POST", body: JSON.stringify(payload) }),
};
