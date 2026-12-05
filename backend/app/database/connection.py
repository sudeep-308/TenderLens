"""SQLAlchemy database engine, session management, and health helpers."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from ..config import settings


def _build_engine():
    """Create a SQLAlchemy engine configured for PostgreSQL or SQLite."""
    connect_args = {}
    engine_kwargs: dict = {"pool_pre_ping": True}

    if settings.DATABASE_URL.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        engine_kwargs.pop("pool_pre_ping", None)

    return create_engine(
        settings.DATABASE_URL,
        connect_args=connect_args,
        **engine_kwargs,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Import all ORM models and create database tables if they do not exist."""
    from ..models import company, requirement, tender  # noqa: F401

    Base.metadata.create_all(bind=engine)


def check_db_connection() -> tuple[bool, str | None]:
    """Verify database connectivity with a lightweight SELECT 1 query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, None
    except SQLAlchemyError as exc:
        return False, str(exc)
