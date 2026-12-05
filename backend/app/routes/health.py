"""Home and health-check API endpoints."""

from fastapi import APIRouter

from ..config import settings
from ..database.connection import check_db_connection

router = APIRouter(tags=["Health"])


@router.get("/", summary="API Home")
def read_root() -> dict[str, str]:
    """Return service metadata and navigation links."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


@router.get("/health", summary="Health Check")
def health_check() -> dict[str, str | None]:
    """Verify API availability and PostgreSQL database connectivity."""
    db_ok, db_error = check_db_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "disconnected",
        "detail": None if db_ok else db_error,
    }
