"""End-to-end tests for scheduling, clinical encounters, billing, and analytics."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_scheduling_billing_and_analytics_flow(client):
    # 1. Create patient
    p_resp = await client.post(
        "/api/v1/patients",
        json={
            "first_name": "Liam",
            "last_name": "Patel",
            "dob": "1985-08-20",
            "gender": "Male",
            "blood_type": "B+",
            "email": "liam.patel@example.com",
        },
    )
    assert p_resp.status_code == 201
    patient_id = p_resp.json()["id"]

    # 2. Fetch department & provider
    depts = (await client.get("/api/v1/departments")).json()
    provs = (await client.get("/api/v1/providers")).json()
    assert len(depts) == 1
    assert len(provs) == 1
    dept_id = depts[0]["id"]
    prov_id = provs[0]["id"]

    # 3. Schedule appointment
    appt_payload = {
        "patient_id": patient_id,
        "provider_id": prov_id,
        "department_id": dept_id,
        "appointment_date": "2026-12-20",
        "start_time": "09:00:00",
        "end_time": "10:00:00",
        "reason": "Annual cardiac checkup",
    }
    appt_resp = await client.post("/api/v1/appointments", json=appt_payload)
    assert appt_resp.status_code == 201
    appt_id = appt_resp.json()["id"]

    # 4. Double booking is rejected
    conflict_resp = await client.post(
        "/api/v1/appointments",
        json={
            **appt_payload,
            "start_time": "09:30:00",
            "end_time": "10:30:00",
        },
    )
    assert conflict_resp.status_code == 409

    # 5. Complete appointment and record encounter + diagnoses + prescription
    status_resp = await client.patch(
        f"/api/v1/appointments/{appt_id}/status",
        json={"status": "Completed"},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "Completed"

    enc_resp = await client.post(
        "/api/v1/clinical/encounters",
        json={
            "appointment_id": appt_id,
            "patient_id": patient_id,
            "provider_id": prov_id,
            "notes": "Blood pressure elevated; starting Lisinopril.",
            "diagnosis_codes": [
                {"diagnosis_code": "I10", "is_primary": True},
                {"diagnosis_code": "E78.5", "is_primary": False},
            ],
        },
    )
    assert enc_resp.status_code == 201
    enc_id = enc_resp.json()["id"]

    meds = (await client.get("/api/v1/clinical/medications")).json()
    rx_resp = await client.post(
        "/api/v1/clinical/prescriptions",
        json={
            "encounter_id": enc_id,
            "patient_id": patient_id,
            "provider_id": prov_id,
            "medication_id": meds[0]["id"],
            "dosage": "10mg",
            "frequency": "Once daily",
            "start_date": "2026-12-20",
            "refills": 2,
        },
    )
    assert rx_resp.status_code == 201

    # 6. Create invoice and verify partial -> full payment settlement
    inv_resp = await client.post(
        "/api/v1/billing/invoices",
        json={
            "patient_id": patient_id,
            "encounter_id": enc_id,
            "issue_date": "2026-12-20",
            "due_date": "2027-01-20",
            "total_amount": "200.00",
        },
    )
    assert inv_resp.status_code == 201
    inv_id = inv_resp.json()["id"]

    pay1 = await client.post(
        "/api/v1/billing/payments",
        json={
            "invoice_id": inv_id,
            "amount": "75.00",
            "payment_method": "Credit Card",
            "reference_number": "TXN-1001",
        },
    )
    assert pay1.status_code == 201
    assert pay1.json()["status"] == "Partially Paid"
    assert float(pay1.json()["balance_due"]) == 125.0

    pay2 = await client.post(
        "/api/v1/billing/payments",
        json={
            "invoice_id": inv_id,
            "amount": "125.00",
            "payment_method": "Insurance",
            "reference_number": "INS-2002",
        },
    )
    assert pay2.status_code == 201
    assert pay2.json()["status"] == "Paid"
    assert float(pay2.json()["balance_due"]) == 0.0

    # 7. Verify reporting & analytics endpoints
    for path in [
        "/api/v1/reports/overview",
        "/api/v1/reports/revenue",
        "/api/v1/reports/departments",
        "/api/v1/reports/demographics",
        "/api/v1/reports/providers/utilization",
        "/api/v1/reports/diagnoses/revenue",
        "/api/v1/reports/diagnoses/comorbidities",
        "/api/v1/reports/medications/top-by-department",
        "/api/v1/reports/medications/categories",
        "/api/v1/reports/alerts",
        "/api/v1/reports/database-overview",
    ]:
        r = await client.get(path)
        assert r.status_code == 200, f"{path} failed: {r.text}"
