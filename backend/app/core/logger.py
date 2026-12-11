"""Structured Loguru logging configuration."""

from __future__ import annotations

import sys
from loguru import logger

from .config import settings


def configure_logging() -> None:
    """Configure console and rotating file logs."""
    settings.log_file.parent.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    )
    logger.add(
        str(settings.log_file),
        rotation="10 MB",
        retention="14 days",
        level=settings.log_level,
        enqueue=True,
    )


__all__ = ["configure_logging", "logger"]
