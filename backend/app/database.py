"""
BankShield Database Connection and Session Management.

Provides SQLAlchemy engine, session factory, and ORM base class.
Supports both PostgreSQL and SQLite.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
from typing import Generator

from backend.app.config import get_settings


class Base(DeclarativeBase):
    """SQLAlchemy declarative base for all ORM models."""
    pass


def _get_engine(database_url: str | None = None):
    """Create and return a SQLAlchemy engine."""
    settings = get_settings()
    url = database_url or settings.effective_database_url

    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(
        url,
        connect_args=connect_args,
        echo=False,
        pool_pre_ping=True,
    )

    # Enable WAL mode for SQLite for better concurrent access
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


# Default engine and session factory
engine = _get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a database session.

    Yields a session and ensures it is closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(database_url: str | None = None) -> None:
    """
    Initialize the database by creating all tables.

    Args:
        database_url: Optional override for the database URL.
    """
    if database_url:
        eng = _get_engine(database_url)
    else:
        eng = engine

    # Import models so they are registered with Base
    from backend.app.models import database_models  # noqa: F401

    Base.metadata.create_all(bind=eng)
