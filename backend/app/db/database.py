"""
database.py — SQLAlchemy engine and session factory.

Purpose:
    Creates the engine from Settings.DATABASE_URL and exposes the session
    dependency used by API routes and services. Only this file constructs
    engines/sessions. The pgvector extension is assumed to be enabled in the
    database before creating the engine (see docker-compose.yml).

Public interface:
    1. get_engine()   — lazily-created singleton engine.
    2. get_session()  — session generator (FastAPI dependency).

Consumes:  Settings.DATABASE_URL (from config.py)
Produces:  SQLAlchemy Engine / Session
Used by:   api routes, services, rag/vector_store.py, Alembic env
Depends on: config.py, sqlalchemy, sqlalchemy.orm

Owner: HyperPacket
"""

from functools import lru_cache
from typing import Any, Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> Any:
    """Return the process-wide SQLAlchemy engine (created on first call).

    Returns:
        The Engine bound to Settings.DATABASE_URL. Uses psycopg binary driver
        for Postgres+pgvector.

    Raises:
        SQLAlchemy connection errors if the database is unavailable.
    """
    settings = get_settings()
    return create_engine(settings.database_url, echo=False)


_SessionLocal: sessionmaker | None = None


def _get_session_factory() -> sessionmaker:
    """Return the session factory (create once, reuse).

    Returns:
        sessionmaker bound to the engine.
    """
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal


def get_session() -> Generator[Session, None, None]:
    """Yield a database session (FastAPI dependency).

    Usage in FastAPI routes:
        @router.get("/something")
        async def my_route(session: Session = Depends(get_session)):
            ...

    Yields:
        An open Session; automatically closed (and rolled back on error) after
        the request completes.
    """
    factory = _get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.close()
