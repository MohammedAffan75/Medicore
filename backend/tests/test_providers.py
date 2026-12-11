"""Tests for provider creation and scheduling availability."""

from __future__ import annotations

from datetime import date, timedelta

import pytest


@pytest.mark.asyncio
async def test_create_provider_and_schedule_appointment(client):
    department = (await client.get("/api/v1/departments")).json()[0]
    provider_response = await client.post(
        "/api/v1/providers",
        json={
            "first_name": "Ava",
            "last_name": "Morgan",
            "specialty": "Family Medicine",
            "department_id": department["id"],
            "email": "ava.morgan@example.com",
            "phone": "555-0102",
        },
    )

    assert provider_response.status_code == 201
    provider = provider_response.json()
    assert provider["department_name"] == department["name"]
    assert provider in (await client.get("/api/v1/providers")).json()

    patient_response = await client.post(
        "/api/v1/patients",
        json={
            "first_name": "Noah",
            "last_name": "Kim",
            "dob": "1990-04-12",
            "email": "noah.kim@example.com",
        },
    )
    appointment_response = await client.post(
        "/api/v1/appointments",
        json={
            "patient_id": patient_response.json()["id"],
            "provider_id": provider["id"],
            "department_id": department["id"],
            "appointment_date": (date.today() + timedelta(days=1)).isoformat(),
            "start_time": "09:00:00",
            "end_time": "10:00:00",
            "reason": "New patient visit",
        },
    )

    assert patient_response.status_code == 201
    assert appointment_response.status_code == 201
    assert appointment_response.json()["provider_id"] == provider["id"]


@pytest.mark.asyncio
async def test_create_provider_rejects_duplicate_email(client):
    payload = {
        "first_name": "Ava",
        "last_name": "Morgan",
        "specialty": "Family Medicine",
        "email": "ava.morgan@example.com",
    }

    first_response = await client.post("/api/v1/providers", json=payload)
    duplicate_response = await client.post(
        "/api/v1/providers",
        json={**payload, "first_name": "Another"},
    )

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 409
