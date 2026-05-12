"""
Structured logging configuration using Loguru.
"""
import sys
from loguru import logger
from app.core.config import settings


def setup_logging() -> None:
    """Configure application-wide logging."""
    logger.remove()  # Remove default handler

    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # Console handler
    logger.add(
        sys.stdout,
        format=log_format,
        level="DEBUG" if settings.DEBUG else "INFO",
        colorize=True,
    )

    # File handler — rotates daily, keeps 7 days
    logger.add(
        "logs/app_{time:YYYY-MM-DD}.log",
        format=log_format,
        level="INFO",
        rotation="00:00",
        retention="7 days",
        compression="zip",
    )

    logger.info(f"Logging initialized | env={settings.ENVIRONMENT}")
