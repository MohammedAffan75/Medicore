"""Tests for Patient CRUD, search, 360 profile, and audit logging."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_patient_crud_and_audit_trail(client):
    # Create patient
    create_resp = await client.post(
        "/api/v1/patients",
        json={
            "first_name": "Maya",
            "last_name": "Lin",
            "dob": "1992-04-15",
            "gender": "Female",
            "blood_type": "O+",
            "phone": "555-1234",
            "email": "maya.lin@example.com",
            "address": "100 Medical Way",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    patient_id = created["id"]
    assert created["first_name"] == "Maya"
    assert created["age"] >= 30

    # Duplicate email conflict
    dup_resp = await client.post(
        "/api/v1/patients",
        json={
            "first_name": "Maya",
            "last_name": "Clone",
            "dob": "1992-04-15",
            "email": "maya.lin@example.com",
        },
    )
    assert dup_resp.status_code == 409

    # List & search
    list_resp = await client.get("/api/v1/patients?search=Maya")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Update patient -> creates audit log entry
    patch_resp = await client.patch(
        f"/api/v1/patients/{patient_id}",
        json={"phone": "555-9999", "blood_type": "A+"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["phone"] == "555-9999"

    # Profile includes audit logs
    profile_resp = await client.get(f"/api/v1/patients/{patient_id}/profile")
    assert profile_resp.status_code == 200
    profile = profile_resp.json()
    assert len(profile["audit_logs"]) == 1
    assert profile["audit_logs"][0]["action"] == "UPDATE"

    # Delete patient
    del_resp = await client.delete(f"/api/v1/patients/{patient_id}")
    assert del_resp.status_code == 204

    missing_resp = await client.get(f"/api/v1/patients/{patient_id}")
    assert missing_resp.status_code == 404
