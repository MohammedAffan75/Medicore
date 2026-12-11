"""SQLAlchemy ORM base metadata and cross-dialect custom column types."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import JSON, MetaData, String
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

HEALTHCARE_SCHEMA = "healthcare"


class GUID(TypeDecorator):
    """Platform-independent UUID string type.

    Uses PostgreSQL native UUID on Postgres and hyphenated CHAR/VARCHAR(36)
    on SQLite so seed.sql UUIDs remain identical across dialects.
    """

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.UUID(as_uuid=False))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        return str(uuid.UUID(str(value)))

    def process_result_value(self, value: Any, dialect: Any) -> str | None:
        if value is None:
            return None
        return str(value)


JSONType = JSON().with_variant(postgresql.JSONB(), "postgresql")


class Base(DeclarativeBase):
    """Declarative base bound to the `healthcare` schema."""

    metadata = MetaData(schema=HEALTHCARE_SCHEMA)


from .appointment import Appointment  # noqa: E402
from .billing import Invoice, Payment  # noqa: E402
from .encounter import (  # noqa: E402
    Diagnosis,
    Encounter,
    EncounterDiagnosis,
    Medication,
    Prescription,
)
from .patient import AuditLog, Patient  # noqa: E402
from .provider import Department, Provider  # noqa: E402

__all__ = [
    "Base",
    "GUID",
    "HEALTHCARE_SCHEMA",
    "JSONType",
    "Department",
    "Provider",
    "Patient",
    "AuditLog",
    "Appointment",
    "Encounter",
    "Diagnosis",
    "EncounterDiagnosis",
    "Medication",
    "Prescription",
    "Invoice",
    "Payment",
]
