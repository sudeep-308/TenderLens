"""FastAPI application entrypoint for TenderLens."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database.connection import init_db
from .routes import analysis, auth, company, dashboard, health, tender

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables on startup without blocking docs if DB is offline."""
    try:
        init_db()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Database initialization skipped or failed on startup: %s", exc)
    yield


def create_app() -> FastAPI:
    """Create and configure the TenderLens FastAPI application."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=settings.APP_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(dashboard.router)
    application.include_router(tender.router)
    application.include_router(company.router)
    application.include_router(analysis.router)
    return application


app = create_app()
