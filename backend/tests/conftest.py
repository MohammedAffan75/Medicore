"""Pytest fixtures for MediCore FastAPI backend tests."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from decimal import Decimal
import uuid

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.api.dependencies import get_db
from backend.app.main import create_app
from backend.app.models import (
    Base,
    Department,
    Diagnosis,
    HEALTHCARE_SCHEMA,
    Medication,
    Patient,
    Provider,
)


@pytest_asyncio.fixture
async def async_session():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        execution_options={"schema_translate_map": {HEALTHCARE_SCHEMA: None}},
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    async with session_factory() as session:
        # Seed minimal reference records for tests
        dept = Department(
            id=str(uuid.uuid4()),
            name="Cardiology",
            location="Building A, 1st Floor",
            contact_phone="555-0101",
        )
        prov = Provider(
            id=str(uuid.uuid4()),
            first_name="Elena",
            last_name="Rostova",
            specialty="Cardiologist",
            department_id=dept.id,
            email="elena.rostova@medicore.org",
            phone="555-0199",
            hire_date=date(2021, 5, 1),
        )
        diag1 = Diagnosis(code="I10", description="Essential hypertension", category="Cardiology")
        diag2 = Diagnosis(code="E78.5", description="Hyperlipidemia", category="Cardiology")
        med = Medication(
            id=str(uuid.uuid4()),
            name="Lisinopril",
            brand_name="Prinivil",
            category="Antihypertensive",
            dosage_form="Tablet",
        )
        session.add_all([dept, prov, diag1, diag2, med])
        await session.commit()

        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(async_session: AsyncSession):
    app = create_app()

    async def override_get_db():
        try:
            yield async_session
            await async_session.commit()
        except Exception:
            await async_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
