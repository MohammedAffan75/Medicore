-- data/db/schema.sql

-- Drop the schema if it exists to allow for clean re-runs
DROP SCHEMA IF EXISTS healthcare CASCADE;

-- Create the schema
CREATE SCHEMA healthcare;

-- Set the default search path to the new schema
SET search_path TO healthcare, public;

-- Enable UUID extension if needed (commonly needed for modern apps, though we'll use serial for simplicity if not strictly requiring UUIDs. Let's use UUIDs for modern practice).
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
-- data/db/tables.sql

SET search_path TO healthcare, public;

CREATE TABLE departments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL,
    location VARCHAR(200),
    contact_phone VARCHAR(20),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE providers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    specialty VARCHAR(100) NOT NULL,
    department_id UUID, -- FK to departments
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    hire_date DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    dob DATE NOT NULL,
    gender VARCHAR(20),
    blood_type VARCHAR(5),
    phone VARCHAR(20),
    email VARCHAR(255) UNIQUE,
    address TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE appointments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL, -- FK to patients
    provider_id UUID NOT NULL, -- FK to providers
    department_id UUID, -- FK to departments
    appointment_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Scheduled', -- Scheduled, Completed, Cancelled, No-Show
    reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE encounters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    appointment_id UUID, -- FK to appointments
    patient_id UUID NOT NULL, -- FK to patients
    provider_id UUID NOT NULL, -- FK to providers
    encounter_date TIMESTAMP WITH TIME ZONE NOT NULL,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE diagnoses (
    code VARCHAR(20) PRIMARY KEY, -- e.g., ICD-10 code
    description TEXT NOT NULL,
    category VARCHAR(100)
);

CREATE TABLE encounter_diagnoses (
    encounter_id UUID NOT NULL, -- FK to encounters
    diagnosis_code VARCHAR(20) NOT NULL, -- FK to diagnoses
    is_primary BOOLEAN DEFAULT false,
    PRIMARY KEY (encounter_id, diagnosis_code)
);

CREATE TABLE medications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(200) NOT NULL,
    brand_name VARCHAR(200),
    category VARCHAR(100),
    dosage_form VARCHAR(50) -- Tablet, Liquid, Injection, etc.
);

CREATE TABLE prescriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    encounter_id UUID NOT NULL, -- FK to encounters
    patient_id UUID NOT NULL, -- FK to patients
    provider_id UUID NOT NULL, -- FK to providers
    medication_id UUID NOT NULL, -- FK to medications
    dosage VARCHAR(100) NOT NULL,
    frequency VARCHAR(100) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    refills INT DEFAULT 0,
    instructions TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE invoices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id UUID NOT NULL, -- FK to patients
    encounter_id UUID, -- FK to encounters
    issue_date DATE NOT NULL,
    due_date DATE NOT NULL,
    total_amount NUMERIC(10, 2) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Unpaid', -- Unpaid, Partially Paid, Paid, Cancelled
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    invoice_id UUID NOT NULL, -- FK to invoices
    payment_date TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    amount NUMERIC(10, 2) NOT NULL,
    payment_method VARCHAR(50), -- Credit Card, Cash, Insurance, Bank Transfer
    reference_number VARCHAR(100)
);

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(100) NOT NULL,
    record_id UUID NOT NULL,
    action VARCHAR(50) NOT NULL, -- UPDATE, DELETE
    old_data JSONB,
    new_data JSONB,
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    changed_by VARCHAR(100) DEFAULT 'system'
);
-- data/db/constraints.sql

SET search_path TO healthcare, public;

-- Foreign Keys

ALTER TABLE providers
    ADD CONSTRAINT fk_providers_department
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL;

ALTER TABLE appointments
    ADD CONSTRAINT fk_appointments_patient
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_appointments_provider
    FOREIGN KEY (provider_id) REFERENCES providers(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_appointments_department
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL;

ALTER TABLE encounters
    ADD CONSTRAINT fk_encounters_appointment
    FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE SET NULL,
    ADD CONSTRAINT fk_encounters_patient
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_encounters_provider
    FOREIGN KEY (provider_id) REFERENCES providers(id) ON DELETE CASCADE;

ALTER TABLE encounter_diagnoses
    ADD CONSTRAINT fk_ed_encounter
    FOREIGN KEY (encounter_id) REFERENCES encounters(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_ed_diagnosis
    FOREIGN KEY (diagnosis_code) REFERENCES diagnoses(code) ON DELETE CASCADE;

ALTER TABLE prescriptions
    ADD CONSTRAINT fk_prescriptions_encounter
    FOREIGN KEY (encounter_id) REFERENCES encounters(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_prescriptions_patient
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_prescriptions_provider
    FOREIGN KEY (provider_id) REFERENCES providers(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_prescriptions_medication
    FOREIGN KEY (medication_id) REFERENCES medications(id) ON DELETE RESTRICT;

ALTER TABLE invoices
    ADD CONSTRAINT fk_invoices_patient
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_invoices_encounter
    FOREIGN KEY (encounter_id) REFERENCES encounters(id) ON DELETE SET NULL;

ALTER TABLE payments
    ADD CONSTRAINT fk_payments_invoice
    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE;


-- Check Constraints

ALTER TABLE appointments
    ADD CONSTRAINT chk_appointments_time
    CHECK (end_time > start_time),
    ADD CONSTRAINT chk_appointments_status
    CHECK (status IN ('Scheduled', 'Completed', 'Cancelled', 'No-Show'));

ALTER TABLE invoices
    ADD CONSTRAINT chk_invoices_amount
    CHECK (total_amount >= 0),
    ADD CONSTRAINT chk_invoices_dates
    CHECK (due_date >= issue_date),
    ADD CONSTRAINT chk_invoices_status
    CHECK (status IN ('Unpaid', 'Partially Paid', 'Paid', 'Cancelled'));

ALTER TABLE payments
    ADD CONSTRAINT chk_payments_amount
    CHECK (amount > 0);

ALTER TABLE prescriptions
    ADD CONSTRAINT chk_prescriptions_dates
    CHECK (end_date IS NULL OR end_date >= start_date),
    ADD CONSTRAINT chk_prescriptions_refills
    CHECK (refills >= 0);
-- data/db/indexes.sql

SET search_path TO healthcare, public;

-- Indexes for Foreign Keys to optimize joins
CREATE INDEX idx_appointments_patient_id ON appointments(patient_id);
CREATE INDEX idx_appointments_provider_id ON appointments(provider_id);
CREATE INDEX idx_encounters_patient_id ON encounters(patient_id);
CREATE INDEX idx_encounters_provider_id ON encounters(provider_id);
CREATE INDEX idx_encounters_appointment_id ON encounters(appointment_id);
CREATE INDEX idx_prescriptions_patient_id ON prescriptions(patient_id);
CREATE INDEX idx_prescriptions_provider_id ON prescriptions(provider_id);
CREATE INDEX idx_invoices_patient_id ON invoices(patient_id);
CREATE INDEX idx_payments_invoice_id ON payments(invoice_id);

-- Meaningful Indexes based on query patterns

-- 1. Provider Schedule: Frequently queried by provider and date
CREATE INDEX idx_appointments_provider_date ON appointments(provider_id, appointment_date);

-- 2. Patient Search: Searching by name and dob
CREATE INDEX idx_patients_name ON patients(last_name, first_name);
CREATE INDEX idx_patients_dob ON patients(dob);

-- 3. Invoice lookup by status for outstanding balances
CREATE INDEX idx_invoices_status ON invoices(status) WHERE status != 'Paid';

-- 4. Appointment Status lookup for reporting
CREATE INDEX idx_appointments_status ON appointments(status);

-- 5. Encounter Dates for time-based reporting
CREATE INDEX idx_encounters_date ON encounters(encounter_date);

-- 6. Medication Category lookup
CREATE INDEX idx_medications_category ON medications(category);
-- data/db/functions.sql

SET search_path TO healthcare, public;

-- 1. Function to calculate patient age
CREATE OR REPLACE FUNCTION calculate_patient_age(dob DATE)
RETURNS INTEGER AS $$
BEGIN
    RETURN EXTRACT(YEAR FROM age(CURRENT_DATE, dob))::INTEGER;
END;
$$ LANGUAGE plpgsql IMMUTABLE;


-- 2. Function to get outstanding balance for a patient
CREATE OR REPLACE FUNCTION get_outstanding_balance(p_patient_id UUID)
RETURNS NUMERIC AS $$
DECLARE
    total_balance NUMERIC := 0;
BEGIN
    SELECT COALESCE(SUM(total_amount), 0) INTO total_balance
    FROM invoices
    WHERE patient_id = p_patient_id
      AND status IN ('Unpaid', 'Partially Paid');
      
    -- Subtract partial payments if 'Partially Paid' means payments exist
    -- Actually, a better way is to sum total_amount and subtract sum(payment_amount)
    
    RETURN (
        SELECT COALESCE(SUM(i.total_amount), 0) - COALESCE(SUM(p.amount), 0)
        FROM invoices i
        LEFT JOIN payments p ON i.id = p.invoice_id
        WHERE i.patient_id = p_patient_id
    );
END;
$$ LANGUAGE plpgsql SET search_path = healthcare, public;


-- 3. Function to check if a provider is available for a given time slot
CREATE OR REPLACE FUNCTION is_provider_available(
    p_provider_id UUID, 
    p_appt_date DATE, 
    p_start_time TIME, 
    p_end_time TIME
)
RETURNS BOOLEAN AS $$
DECLARE
    conflict_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO conflict_count
    FROM appointments
    WHERE provider_id = p_provider_id
      AND appointment_date = p_appt_date
      AND status NOT IN ('Cancelled', 'No-Show')
      AND (
          (p_start_time >= start_time AND p_start_time < end_time) OR
          (p_end_time > start_time AND p_end_time <= end_time) OR
          (p_start_time <= start_time AND p_end_time >= end_time)
      );
      
    RETURN conflict_count = 0;
END;
$$ LANGUAGE plpgsql SET search_path = healthcare, public;
-- data/db/procedures.sql

SET search_path TO healthcare, public;

-- 1. Procedure to schedule an appointment
CREATE OR REPLACE PROCEDURE schedule_appointment(
    p_patient_id UUID,
    p_provider_id UUID,
    p_department_id UUID,
    p_appointment_date DATE,
    p_start_time TIME,
    p_end_time TIME,
    p_reason TEXT
)
LANGUAGE plpgsql
SET search_path = healthcare, public
AS $$
BEGIN
    -- Check if end time is after start time
    IF p_end_time <= p_start_time THEN
        RAISE EXCEPTION 'End time must be after start time';
    END IF;

    -- Check provider availability
    IF NOT is_provider_available(p_provider_id, p_appointment_date, p_start_time, p_end_time) THEN
        RAISE EXCEPTION 'Provider is not available at the requested time';
    END IF;

    -- Insert the appointment
    INSERT INTO appointments (
        patient_id, provider_id, department_id, appointment_date, start_time, end_time, reason, status
    ) VALUES (
        p_patient_id, p_provider_id, p_department_id, p_appointment_date, p_start_time, p_end_time, p_reason, 'Scheduled'
    );
END;
$$;


-- 2. Procedure to process a payment and update invoice status
CREATE OR REPLACE PROCEDURE process_payment(
    p_invoice_id UUID,
    p_amount NUMERIC,
    p_payment_method VARCHAR,
    p_reference_number VARCHAR
)
LANGUAGE plpgsql
SET search_path = healthcare, public
AS $$
DECLARE
    v_total_amount NUMERIC;
    v_total_paid NUMERIC;
BEGIN
    -- Check if amount is valid
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'Payment amount must be greater than zero';
    END IF;

    -- Insert the payment
    INSERT INTO payments (invoice_id, amount, payment_method, reference_number)
    VALUES (p_invoice_id, p_amount, p_payment_method, p_reference_number);

    -- Calculate total paid for this invoice (handled partially by the trigger, but we can do it here if we don't have a trigger. We WILL have a trigger to do this, so this procedure mainly acts as a unified entry point, but let's implement the logic in the trigger instead of here to prevent duplicate code. Alternatively, we can just do the insert here, and let the trigger fire.)
    
    -- Actually, a procedure can be useful to wrap business logic.
    -- The prompt asked for 3 triggers and 2 procedures.
    -- We'll rely on the trigger for status update, so this procedure just wraps the insert.
    -- Or we can make this procedure do the status update and NOT use a trigger for it. Let's do the status update here so the procedure has meat.
    
    SELECT total_amount INTO v_total_amount FROM invoices WHERE id = p_invoice_id;
    SELECT COALESCE(SUM(amount), 0) INTO v_total_paid FROM payments WHERE invoice_id = p_invoice_id;
    
    IF v_total_paid >= v_total_amount THEN
        UPDATE invoices SET status = 'Paid' WHERE id = p_invoice_id;
    ELSIF v_total_paid > 0 THEN
        UPDATE invoices SET status = 'Partially Paid' WHERE id = p_invoice_id;
    END IF;
    
END;
$$;
-- data/db/triggers.sql

SET search_path TO healthcare, public;

-- 1. Trigger to update invoice status after a payment is made or updated
CREATE OR REPLACE FUNCTION trg_func_update_invoice_status()
RETURNS TRIGGER AS $$
DECLARE
    v_total_amount NUMERIC;
    v_total_paid NUMERIC;
BEGIN
    SELECT total_amount INTO v_total_amount FROM invoices WHERE id = NEW.invoice_id;
    SELECT COALESCE(SUM(amount), 0) INTO v_total_paid FROM payments WHERE invoice_id = NEW.invoice_id;
    
    IF v_total_paid >= v_total_amount THEN
        UPDATE invoices SET status = 'Paid' WHERE id = NEW.invoice_id;
    ELSIF v_total_paid > 0 THEN
        UPDATE invoices SET status = 'Partially Paid' WHERE id = NEW.invoice_id;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = healthcare, public;

CREATE TRIGGER trg_update_invoice_status
AFTER INSERT OR UPDATE ON payments
FOR EACH ROW
EXECUTE FUNCTION trg_func_update_invoice_status();


-- 2. Trigger to prevent double booking of providers
CREATE OR REPLACE FUNCTION trg_func_prevent_double_booking()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT is_provider_available(NEW.provider_id, NEW.appointment_date, NEW.start_time, NEW.end_time) THEN
        RAISE EXCEPTION 'Double booking error: Provider is already booked for this time slot.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = healthcare, public;

CREATE TRIGGER trg_prevent_double_booking
BEFORE INSERT ON appointments
FOR EACH ROW
EXECUTE FUNCTION trg_func_prevent_double_booking();


-- 3. Trigger to audit patient updates
CREATE OR REPLACE FUNCTION trg_func_audit_patient_updates()
RETURNS TRIGGER AS $$
BEGIN
    IF ROW(OLD.*) IS DISTINCT FROM ROW(NEW.*) THEN
        INSERT INTO audit_logs (table_name, record_id, action, old_data, new_data, changed_by)
        VALUES (
            'patients',
            NEW.id,
            'UPDATE',
            row_to_json(OLD)::jsonb,
            row_to_json(NEW)::jsonb,
            current_user
        );
        
        -- Also update the updated_at timestamp
        NEW.updated_at = CURRENT_TIMESTAMP;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = healthcare, public;

CREATE TRIGGER trg_audit_patient_updates
BEFORE UPDATE ON patients
FOR EACH ROW
EXECUTE FUNCTION trg_func_audit_patient_updates();
-- data/db/views.sql

SET search_path TO healthcare, public;

-- 1. Patient Summary View
CREATE OR REPLACE VIEW v_patient_summary AS
SELECT 
    p.id AS patient_id,
    p.first_name,
    p.last_name,
    p.dob,
    calculate_patient_age(p.dob) AS age,
    p.gender,
    get_outstanding_balance(p.id) AS outstanding_balance,
    (SELECT encounter_date FROM encounters e WHERE e.patient_id = p.id ORDER BY encounter_date DESC LIMIT 1) AS last_encounter_date
FROM patients p;


-- 2. Provider Schedule View
CREATE OR REPLACE VIEW v_provider_schedule AS
SELECT 
    a.appointment_date,
    a.start_time,
    a.end_time,
    p.first_name || ' ' || p.last_name AS provider_name,
    d.name AS department_name,
    pat.first_name || ' ' || pat.last_name AS patient_name,
    a.status,
    a.reason
FROM appointments a
JOIN providers p ON a.provider_id = p.id
JOIN departments d ON a.department_id = d.id
JOIN patients pat ON a.patient_id = pat.id
ORDER BY a.appointment_date, a.start_time;


-- 3. Monthly Revenue View
CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT 
    DATE_TRUNC('month', payment_date) AS month,
    SUM(amount) AS total_revenue,
    COUNT(id) AS payment_count
FROM payments
GROUP BY DATE_TRUNC('month', payment_date)
ORDER BY month DESC;


-- 4. Appointment Statistics View
CREATE OR REPLACE VIEW v_appointment_statistics AS
SELECT 
    d.name AS department_name,
    DATE_TRUNC('month', a.appointment_date) AS month,
    COUNT(a.id) AS total_appointments,
    SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_count,
    SUM(CASE WHEN a.status = 'No-Show' THEN 1 ELSE 0 END) AS noshow_count,
    SUM(CASE WHEN a.status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_count,
    ROUND(SUM(CASE WHEN a.status = 'No-Show' THEN 1 ELSE 0 END) * 100.0 / COUNT(a.id), 2) AS noshow_rate_pct
FROM appointments a
JOIN departments d ON a.department_id = d.id
GROUP BY d.name, DATE_TRUNC('month', a.appointment_date)
ORDER BY d.name, month DESC;


-- 5. Prescription History View
CREATE OR REPLACE VIEW v_prescription_history AS
SELECT 
    rx.id AS prescription_id,
    pat.first_name || ' ' || pat.last_name AS patient_name,
    prov.first_name || ' ' || prov.last_name AS prescribed_by,
    m.name AS medication_name,
    m.category AS medication_category,
    rx.dosage,
    rx.frequency,
    rx.start_date,
    rx.end_date,
    rx.refills
FROM prescriptions rx
JOIN patients pat ON rx.patient_id = pat.id
JOIN providers prov ON rx.provider_id = prov.id
JOIN medications m ON rx.medication_id = m.id
ORDER BY rx.start_date DESC;
