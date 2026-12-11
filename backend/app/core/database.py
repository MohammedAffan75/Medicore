"""Async database engine management with PostgreSQL primary and SQLite fallback."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import AsyncGenerator, Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ..models import Base, HEALTHCARE_SCHEMA
from .config import settings
from .logger import logger


class DatabaseManager:
    """Manages the active async SQLAlchemy engine and session factory."""

    def __init__(self) -> None:
        self.engine: Optional[AsyncEngine] = None
        self.session_factory: Optional[async_sessionmaker[AsyncSession]] = None
        self.dialect: str = "unknown"
        self.fallback_active: bool = False

    def _build_engine(self, url: str) -> AsyncEngine:
        is_sqlite = url.startswith("sqlite")
        kwargs: dict = {"echo": settings.sql_echo, "future": True}
        if is_sqlite:
            kwargs["execution_options"] = {"schema_translate_map": {HEALTHCARE_SCHEMA: None}}
            kwargs["connect_args"] = {"check_same_thread": False}
        else:
            kwargs["pool_pre_ping"] = True
            kwargs["pool_size"] = 10
            kwargs["max_overflow"] = 20

        engine = create_async_engine(url, **kwargs)

        if is_sqlite:
            @event.listens_for(engine.sync_engine, "connect")
            def _set_sqlite_pragma(dbapi_connection, _connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON;")
                cursor.execute("PRAGMA journal_mode=WAL;")
                cursor.close()

        return engine

    async def init(self, custom_url: str | None = None) -> None:
        """Initialize the engine, verifying Postgres or falling back to local SQLite."""
        target_url = custom_url or settings.database_url

        if not target_url.startswith("sqlite"):
            pg_engine = self._build_engine(target_url)
            try:
                async with pg_engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))
                self.engine = pg_engine
                self.session_factory = async_sessionmaker(
                    pg_engine, expire_on_commit=False, class_=AsyncSession
                )
                self.dialect = "postgresql"
                self.fallback_active = False
                logger.info("Connected to primary PostgreSQL database")
                return
            except Exception as exc:
                await pg_engine.dispose()
                if not settings.allow_sqlite_fallback or custom_url is not None:
                    raise
                logger.warning(
                    f"PostgreSQL unavailable ({exc}); activating local SQLite fallback at {settings.sqlite_fallback_path}"
                )
                target_url = f"sqlite+aiosqlite:///{settings.sqlite_fallback_path.as_posix()}"

        # SQLite initialization (local preview or test engine)
        if target_url != "sqlite+aiosqlite:///:memory:":
            Path(settings.sqlite_fallback_path).parent.mkdir(parents=True, exist_ok=True)
        sqlite_engine = self._build_engine(target_url)
        async with sqlite_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        self.engine = sqlite_engine
        self.session_factory = async_sessionmaker(
            sqlite_engine, expire_on_commit=False, class_=AsyncSession
        )
        self.dialect = "sqlite"
        self.fallback_active = custom_url is None and not settings.database_url.startswith("sqlite")

        if target_url != "sqlite+aiosqlite:///:memory:":
            await self._seed_sqlite_if_empty(settings.sqlite_fallback_path)

    async def _seed_sqlite_if_empty(self, db_path: Path) -> None:
        """Load synthetic clinical data from data/db/seed.sql if local SQLite is empty."""
        if not settings.seed_sql_path.exists():
            logger.warning(f"Seed SQL not found at {settings.seed_sql_path}; local DB starts empty")
            return

        assert self.session_factory is not None
        async with self.session_factory() as session:
            count = (await session.execute(text("SELECT COUNT(*) FROM departments"))).scalar_one()
        if count > 0:
            logger.info(f"Local SQLite database ready ({count} departments)")
            return

        logger.info(f"Seeding local SQLite database from {settings.seed_sql_path} ...")
        sql_text = settings.seed_sql_path.read_text(encoding="utf-8")
        # Strip PostgreSQL-specific search_path directive
        cleaned_lines = [
            line for line in sql_text.splitlines() if not line.strip().upper().startswith("SET SEARCH_PATH")
        ]
        script = "\n".join(cleaned_lines)

        def _exec_seed() -> None:
            conn = sqlite3.connect(str(db_path))
            try:
                conn.executescript(script)
                conn.commit()
            finally:
                conn.close()

        import asyncio

        await asyncio.to_thread(_exec_seed)
        logger.info("Local SQLite database seeded successfully")

    async def close(self) -> None:
        if self.engine is not None:
            await self.engine.dispose()
            self.engine = None
            self.session_factory = None

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        if self.session_factory is None:
            await self.init()
        assert self.session_factory is not None
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise


db_manager = DatabaseManager()
