export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  dialect: string;
  fallback_active: boolean;
}

export interface DashboardKPIs {
  total_patients: number;
  total_providers: number;
  total_departments: number;
  total_appointments: number;
  completed_appointments: number;
  scheduled_appointments: number;
  noshow_appointments: number;
  cancelled_appointments: number;
  noshow_rate_pct: number;
  total_encounters: number;
  total_prescriptions: number;
  total_billed: number;
  total_collected: number;
  outstanding_balance: number;
  collection_rate_pct: number;
}

export interface MonthlyRevenuePoint {
  month: string;
  revenue: number;
  cumulative_revenue: number;
  payment_count: number;
}

export interface DepartmentAppointmentStat {
  department_name: string;
  total_appointments: number;
  completed_count: number;
  scheduled_count: number;
  noshow_count: number;
  cancelled_count: number;
  noshow_rate_pct: number;
  avg_wait_days: number;
}

export interface DemographicsBreakdown {
  gender_distribution: { name: string; count: number }[];
  blood_type_distribution: { blood_type: string; count: number }[];
  age_groups: { group: string; count: number }[];
}

export interface ProviderUtilizationItem {
  provider_id: string;
  provider_name: string;
  department_name: string;
  specialty: string;
  total_appointments: number;
  completed_count: number;
  noshow_count: number;
  noshow_rate_pct: number;
  hours_booked: number;
  utilization_pct: number;
}

export interface DiagnosisRevenueItem {
  category: string;
  encounter_count: number;
  total_billed: number;
  total_paid: number;
}

export interface ComorbidityItem {
  primary_code: string;
  primary_diagnosis: string;
  secondary_code: string;
  secondary_diagnosis: string;
  co_occurrence_count: number;
}

export interface TopDepartmentMedication {
  department_name: string;
  medication_name: string;
  category?: string;
  prescription_count: number;
  rank: number;
}

export interface MedicationCategoryStat {
  category: string;
  prescription_count: number;
}

export interface OperationalAlerts {
  high_noshow_providers: {
    provider_name: string;
    department_name: string;
    total_appointments: number;
    noshow_count: number;
    noshow_rate_pct: number;
    network_avg_pct: number;
  }[];
  consecutive_noshow_patients: {
    patient_id: string;
    patient_name: string;
    phone?: string;
    consecutive_noshows: number;
    last_noshow_date: string;
  }[];
  medication_conflicts: {
    patient_id: string;
    patient_name: string;
    category: string;
    med1: string;
    med2: string;
    provider1: string;
    provider2: string;
  }[];
  multi_department_patients: {
    patient_id: string;
    patient_name: string;
    departments_visited: number;
  }[];
  overdue_invoices: {
    invoice_id: string;
    patient_id: string;
    patient_name: string;
    due_date: string;
    total_amount: number;
    status: string;
  }[];
}

export interface Patient {
  id: string;
  first_name: string;
  last_name: string;
  dob: string;
  age: number;
  gender?: string;
  blood_type?: string;
  phone?: string;
  email?: string;
  address?: string;
  outstanding_balance: number;
  last_encounter_date?: string;
  created_at: string;
  updated_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface PatientProfile {
  patient: Patient;
  appointment_count: number;
  encounter_count: number;
  active_prescription_count: number;
  appointments: {
    id: string;
    appointment_date: string;
    start_time: string;
    end_time: string;
    status: string;
    reason?: string;
    provider_name: string;
    department_name: string;
  }[];
  encounters: {
    id: string;
    encounter_date: string;
    provider_name: string;
    notes?: string;
    diagnoses: {
      code: string;
      description: string;
      category?: string;
      is_primary: boolean;
    }[];
  }[];
  prescriptions: {
    id: string;
    medication_name: string;
    brand_name?: string;
    category?: string;
    dosage_form?: string;
    dosage: string;
    frequency: string;
    start_date: string;
    end_date?: string;
    refills: number;
    instructions?: string;
    prescribed_by: string;
    is_active: boolean;
  }[];
  invoices: {
    id: string;
    issue_date: string;
    due_date: string;
    total_amount: number;
    paid_amount: number;
    status: string;
  }[];
  audit_logs: {
    id: string;
    table_name: string;
    record_id: string;
    action: string;
    old_data?: Record<string, unknown>;
    new_data?: Record<string, unknown>;
    changed_at: string;
    changed_by: string;
  }[];
}

export interface Department {
  id: string;
  name: string;
  location?: string;
  contact_phone?: string;
  provider_count: number;
}

export interface Provider {
  id: string;
  first_name: string;
  last_name: string;
  specialty: string;
  department_id?: string;
  department_name?: string;
  email: string;
  phone?: string;
  hire_date?: string;
}

export interface ProviderCreate {
  first_name: string;
  last_name: string;
  specialty: string;
  department_id?: string | null;
  email: string;
  phone?: string | null;
  hire_date?: string | null;
}

export interface Appointment {
  id: string;
  patient_id: string;
  provider_id: string;
  department_id?: string;
  patient_name?: string;
  provider_name?: string;
  department_name?: string;
  appointment_date: string;
  start_time: string;
  end_time: string;
  status: "Scheduled" | "Completed" | "Cancelled" | "No-Show";
  reason?: string;
  created_at: string;
}

export interface Diagnosis {
  code: string;
  description: string;
  category?: string;
}

export interface Medication {
  id: string;
  name: string;
  brand_name?: string;
  category?: string;
  dosage_form?: string;
}

export interface Prescription {
  id: string;
  encounter_id: string;
  patient_id: string;
  provider_id: string;
  medication_id: string;
  patient_name?: string;
  provider_name?: string;
  medication_name?: string;
  medication_category?: string;
  dosage: string;
  frequency: string;
  start_date: string;
  end_date?: string;
  refills: number;
  instructions?: string;
}

export interface Payment {
  id: string;
  invoice_id: string;
  payment_date: string;
  amount: number;
  payment_method?: string;
  reference_number?: string;
}

export interface Invoice {
  id: string;
  patient_id: string;
  patient_name?: string;
  encounter_id?: string;
  issue_date: string;
  due_date: string;
  total_amount: number;
  paid_amount: number;
  balance_due: number;
  status: "Unpaid" | "Partially Paid" | "Paid" | "Cancelled";
  created_at: string;
  payments: Payment[];
}

export interface BillingSummary {
  total_billed: number;
  total_collected: number;
  total_outstanding: number;
  collection_rate_pct: number;
  paid_count: number;
  partially_paid_count: number;
  unpaid_count: number;
  overdue_count: number;
  payment_methods: {
    method: string;
    payment_count: number;
    total_amount: number;
  }[];
}

export interface DatabaseOverview {
  dialect: string;
  fallback_active: boolean;
  tables: { table_name: string; row_count: number }[];
  recent_audit_logs: {
    id: string;
    table_name: string;
    record_id: string;
    action: string;
    changed_at: string;
    changed_by: string;
  }[];
}
