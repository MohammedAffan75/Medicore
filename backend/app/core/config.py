"""Application configuration for MediCore backend."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


def to_async_database_url(url: str) -> str:
    """Normalize PostgreSQL/SQLite URLs to async SQLAlchemy driver URLs."""
    if url.startswith("postgresql+psycopg://"):
        return url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql+psycopg2://"):
        return url.replace("postgresql+psycopg2://", "postgresql+asyncpg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
    return url


@dataclass
class Settings:
    app_name: str = os.getenv("APP_NAME", "MediCore Clinical & Revenue API")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    environment: str = os.getenv("APP_ENV", "development")
    api_prefix: str = "/api/v1"

    database_url: str = field(
        default_factory=lambda: to_async_database_url(
            os.getenv(
                "DATABASE_URL",
                "postgresql+asyncpg://medicore_user:medicore_password@localhost:5432/medicore",
            )
        )
    )
    sqlite_fallback_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("SQLITE_FALLBACK_PATH", str(PROJECT_ROOT / "data" / "medicore_local.db"))
        )
    )
    allow_sqlite_fallback: bool = os.getenv("ALLOW_SQLITE_FALLBACK", "true").lower() in {
        "1",
        "true",
        "yes",
    }
    sql_echo: bool = os.getenv("SQL_ECHO", "false").lower() in {"1", "true", "yes"}
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    log_file: Path = field(
        default_factory=lambda: Path(os.getenv("BACKEND_LOG_FILE", str(PROJECT_ROOT / "logs" / "backend.log")))
    )
    cors_origins: List[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000,http://127.0.0.1:8000",
            ).split(",")
            if origin.strip()
        ]
    )
    seed_sql_path: Path = field(default_factory=lambda: PROJECT_ROOT / "data" / "db" / "seed.sql")
    frontend_dist_path: Path = field(default_factory=lambda: PROJECT_ROOT / "frontend" / "dist")


settings = Settings()
