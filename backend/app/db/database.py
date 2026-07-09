"""
database.py — SQLAlchemy engine and session factory.

Purpose:
    Creates the engine from Settings.DATABASE_URL and exposes the session
    dependency used by API routes and services. Only this file constructs
    engines/sessions.

Public interface:
    1. get_engine()   — lazily-created singleton engine.
    2. get_session()  — session generator (FastAPI dependency).

Consumes:  Settings.DATABASE_URL
Produces:  SQLAlchemy Engine / Session
Used by:   api routes, services, rag/vector_store.py, Alembic env
Depends on: config.py, sqlalchemy

Owner: HyperPacket
"""

from typing import Any


def get_engine() -> Any:
    """Return the process-wide SQLAlchemy engine (created on first call).

    Returns:
        The Engine bound to Settings.DATABASE_URL.
    """
    raise NotImplementedError


def get_session() -> Any:
    """Yield a database session (FastAPI dependency).

    Yields:
        An open Session, closed after the request.
    """
    raise NotImplementedError
