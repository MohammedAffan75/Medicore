# MediCore - Enterprise PostgreSQL Healthcare Database

MediCore is a relational healthcare database layer built on **PostgreSQL 15+**. It features a 3NF-normalized schema designed to model clinical workflows, patient scheduling, encounters, diagnoses, pharmacy prescriptions, billing, and audit tracking.

---

## 📊 Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    DEPARTMENTS ||--o{ PROVIDERS : "employs"
    DEPARTMENTS ||--o{ APPOINTMENTS : "hosts"
    PROVIDERS ||--o{ APPOINTMENTS : "conducts"
    PATIENTS ||--o{ APPOINTMENTS : "schedules"
    APPOINTMENTS ||--o| ENCOUNTERS : "results in"
    PATIENTS ||--o{ ENCOUNTERS : "attends"
    PROVIDERS ||--o{ ENCOUNTERS : "leads"
    ENCOUNTERS ||--o{ ENCOUNTER_DIAGNOSES : "documents"
    DIAGNOSES ||--o{ ENCOUNTER_DIAGNOSES : "classified under"
    ENCOUNTERS ||--o{ PRESCRIPTIONS : "originates"
    PATIENTS ||--o{ PRESCRIPTIONS : "prescribed for"
    PROVIDERS ||--o{ PRESCRIPTIONS : "ordered by"
    MEDICATIONS ||--o{ PRESCRIPTIONS : "dispensed"
    PATIENTS ||--o{ INVOICES : "billed to"
    ENCOUNTERS ||--o| INVOICES : "generated from"
    INVOICES ||--o{ PAYMENTS : "settled through"

    DEPARTMENTS {
        uuid id PK
        varchar name
        varchar location
        varchar contact_phone
        timestamptz created_at
    }

    PROVIDERS {
        uuid id PK
        varchar first_name
        varchar last_name
        varchar specialty
        uuid department_id FK
        varchar email
        varchar phone
        date hire_date
    }

    PATIENTS {
        uuid id PK
        varchar first_name
        varchar last_name
        date dob
        varchar gender
        varchar blood_type
        varchar phone
        varchar email
        text address
        timestamptz created_at
        timestamptz updated_at
    }

    APPOINTMENTS {
        uuid id PK
        uuid patient_id FK
        uuid provider_id FK
        uuid department_id FK
        date appointment_date
        time start_time
        time end_time
        varchar status
        text reason
    }

    ENCOUNTERS {
        uuid id PK
        uuid appointment_id FK
        uuid patient_id FK
        uuid provider_id FK
        timestamptz encounter_date
        text notes
    }

    DIAGNOSES {
        varchar code PK
        text description
        varchar category
    }

    ENCOUNTER_DIAGNOSES {
        uuid encounter_id PK,FK
        varchar diagnosis_code PK,FK
        boolean is_primary
    }

    MEDICATIONS {
        uuid id PK
        varchar name
        varchar brand_name
        varchar category
        varchar dosage_form
    }

    PRESCRIPTIONS {
        uuid id PK
        uuid encounter_id FK
        uuid patient_id FK
        uuid provider_id FK
        uuid medication_id FK
        varchar dosage
        varchar frequency
        date start_date
        date end_date
        int refills
        text instructions
    }

    INVOICES {
        uuid id PK
        uuid patient_id FK
        uuid encounter_id FK
        date issue_date
        date due_date
        numeric total_amount
        varchar status
    }

    PAYMENTS {
        uuid id PK
        uuid invoice_id FK
        timestamptz payment_date
        numeric amount
        varchar payment_method
        varchar reference_number
    }

    AUDIT_LOGS {
        uuid id PK
        varchar table_name
        uuid record_id
        varchar action
        jsonb old_data
        jsonb new_data
        timestamptz changed_at
        varchar changed_by
    }
```

---

## 🗂 Database Schema & Structure

All SQL scripts reside under [`data/db/`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/):

| Script | Description |
|---|---|
| [`schema.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/schema.sql) | Creates and initializes the `healthcare` schema and enables the `uuid-ossp` extension. |
| [`tables.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/tables.sql) | DDL for 12 normalized tables: `departments`, `providers`, `patients`, `appointments`, `encounters`, `diagnoses`, `encounter_diagnoses`, `medications`, `prescriptions`, `invoices`, `payments`, and `audit_logs`. |
| [`constraints.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/constraints.sql) | Foreign key relational integrity, cascade behaviors, and validation rules (`CHECK` constraints for appointment start/end, status enums, amounts). |
| [`indexes.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/indexes.sql) | Optimized B-Tree and partial indexes for schedule lookups, patient search, status queries, and foreign keys. |
| [`functions.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/functions.sql) | 3 PL/pgSQL functions: `calculate_patient_age()`, `get_outstanding_balance()`, and `is_provider_available()`. |
| [`procedures.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/procedures.sql) | 2 Transactional stored procedures: `schedule_appointment()` and `process_payment()`. |
| [`triggers.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/triggers.sql) | 3 Business triggers: automated invoice settlement on payment, provider double-booking prevention, and audit logging on patient mutations. |
| [`views.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/views.sql) | 5 Analytical reporting views: `v_patient_summary`, `v_provider_schedule`, `v_monthly_revenue`, `v_appointment_statistics`, and `v_prescription_history`. |
| [`queries.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/queries.sql) | 10 Complex analytical queries demonstrating CTEs, window functions (`ROW_NUMBER`, `LAG`, `SUM OVER`), subqueries, and multi-table joins. |
| [`seed.sql`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/db/seed.sql) | Realistic synthetic clinical data (~9.7 MB) generated via [`data/scripts/generate_seed_data.py`](file:///c:/Users/MOHAMMED%20AFFAN/OneDrive/Desktop/Projects/medicore/data/scripts/generate_seed_data.py). |

---

## 📈 Synthetic Dataset Scale

- **Patients**: 5,500 records
- **Providers**: 25 healthcare practitioners
- **Departments**: 10 clinical hospital divisions
- **Diagnoses**: 20 ICD-10 standardized codes & descriptions
- **Medications**: 50 clinical pharmaceutical formulations
- **Appointments**: 12,000 scheduled & historical bookings
- **Encounters & Diagnoses**: 7,000+ completed visits with multi-tier primary & secondary diagnoses
- **Prescriptions**: 4,000+ active and completed medication orders
- **Invoices & Payments**: Full billing ledger with complete and partial settlement records

---

## 🚀 Execution & Setup Instructions

The quickest way to start PostgreSQL and the backend is:

```powershell
docker compose up --build -d
```

Compose initializes the database schema and seed data on the first startup. Start the React frontend separately as described in [Run the Full Stack](#run-the-full-stack). To stop the containers, run `docker compose down`.

If you already have a PostgreSQL container with an existing data volume, apply the provider scheduling fix once:

```powershell
Get-Content -Raw backend/sql/02_provider_availability_search_path.sql | docker exec -i medicore_db psql -U medicore_user -d medicore
```

To regenerate fresh synthetic data with custom batch sizes:
```powershell
python data/scripts/generate_seed_data.py
```

---

## ⚡ Full-Stack Application (FastAPI + Modern React Frontend)

### Backend API (`backend/app/`)
- **FastAPI + Async SQLAlchemy 2.0**: Serves `/api/v1` endpoints for Patients (with 360° clinical profiles & audit trail), Scheduling & Provider Availability, Clinical Encounters & Prescriptions, Billing & Payment Settlement, ETL Preview Validation, and Analytical Reports.
- **PostgreSQL Primary + Automatic Local Preview**: Uses PostgreSQL (`healthcare` schema) when available; automatically seeds and runs against a local SQLite database (`data/medicore_local.db`) from `data/db/seed.sql` when Postgres is offline.

### Frontend (`frontend/`)
- **Modern Light Clinical UI**: Built with React, TypeScript, Vite, Lucide icons, and custom interactive SVG visualizations (`Overview`, `Patients & 360°`, `Scheduling & Capacity`, `Clinical & Pharmacy`, `Revenue & Billing`, `Schema & ETL Ops`).

### Run the Full Stack

Prerequisites: Python 3.12, Node.js 18 or newer, and Docker Desktop with Docker Compose.

#### Option 1: Docker PostgreSQL and API + local frontend

From the project root, start PostgreSQL and the API:

```powershell
docker compose up --build -d
```

In another PowerShell terminal, start the frontend:

```powershell
cd frontend
npm ci
npm run dev
```

Open the frontend at `http://localhost:5173` and the API docs at `http://localhost:8000/docs`.

Stop the containers from the project root:

```powershell
docker compose down
```

PostgreSQL runs its initialization scripts only when its data volume is first created.

#### Option 2: Run the backend locally (SQLite fallback)

From the project root, create a virtual environment and install the Python dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the backend:

```powershell
python -m uvicorn backend.app.main:app --reload --port 8000
```

If PostgreSQL is unavailable, the backend uses a local SQLite database by default. In another terminal, start the frontend:

```powershell
cd frontend
npm ci
npm run dev
```

#### Build and tests

From the project root, run the tests:

```powershell
python -m pytest -v
```

To build the frontend bundle:

```powershell
cd frontend
npm ci
npm run build
```
The backend serves the built frontend on port `8000`.
