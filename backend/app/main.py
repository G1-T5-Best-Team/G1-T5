"""
main.py — FastAPI app factory, router mounting, observability.

Purpose:
    Builds the FastAPI application: mounts the two routers, configures
    JSON-line structured logging (python-json-logger), exposes Prometheus
    metrics at /metrics (prometheus-fastapi-instrumentator), and enables CORS
    for the local frontend. Run with: `uvicorn app.main:app --reload` from
    backend/. No business logic here.

Public interface:
    1. configure_logging()     — root logger emits one JSON object per line.
    2. create_app() -> FastAPI — configured application.
    3. app                     — module-level instance for uvicorn.

Consumes:  routers from api/
Produces:  the ASGI app, /metrics endpoint, JSON log lines on stdout
Used by:   uvicorn, tests/test_api_contract.py
Depends on: api/routes_meetings.py, api/routes_chat.py,
            prometheus-fastapi-instrumentator, python-json-logger

Owner: HyperPacket
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from pythonjsonlogger.json import JsonFormatter

from app.api.routes_chat import router as chat_router
from app.api.routes_meetings import router as meetings_router

# Local dev origins (vite dev server + containerized frontend).
CORS_ORIGINS: list[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
LOG_FORMAT: str = "%(asctime)s %(levelname)s %(name)s %(message)s"


def configure_logging() -> None:
    """Configure the root logger to emit one JSON object per line.

    Returns:
        None. Replaces existing root handlers so uvicorn workers don't
        double-log.
    """
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter(LOG_FORMAT))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    # Uvicorn installs its own plain-text handlers before the app imports;
    # strip them and propagate to root so every line on stdout is one JSON object.
    for name in ("uvicorn", "uvicorn.access", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True


def create_app() -> FastAPI:
    """Build the FastAPI application with routers, CORS, and /metrics mounted.

    Returns:
        The configured FastAPI instance.
    """
    configure_logging()
    application = FastAPI(title="G1-T5 Meeting Intelligence API")
    application.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(meetings_router)
    application.include_router(chat_router)
    Instrumentator().instrument(application).expose(application)
    return application


app = create_app()
