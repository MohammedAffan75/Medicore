"""FastAPI application entrypoint for MediCore."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.router import api_router
from .core.config import settings
from .core.database import db_manager
from .core.exceptions import register_exception_handlers
from .core.logger import configure_logging, logger


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    await db_manager.init()
    yield
    await db_manager.close()
    logger.info("MediCore backend shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)

    # Serve production frontend build if present
    if settings.frontend_dist_path.exists():
        app.mount(
            "/",
            StaticFiles(directory=str(settings.frontend_dist_path), html=True),
            name="frontend",
        )

    return app


app = create_app()
