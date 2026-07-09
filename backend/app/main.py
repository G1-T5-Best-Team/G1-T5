"""
main.py — FastAPI app factory and router mounting.

Purpose:
    Builds the FastAPI application and mounts the two routers. Run with:
    `uvicorn app.main:app --reload` from backend/. No business logic here.

Public interface:
    1. create_app() -> FastAPI — configured application.
    2. app                     — module-level instance for uvicorn.

Consumes:  routers from api/
Produces:  the ASGI app
Used by:   uvicorn, tests/test_api_contract.py
Depends on: api/routes_meetings.py, api/routes_chat.py

Owner: HyperPacket
"""

from fastapi import FastAPI

from backend.app.api.routes_chat import router as chat_router
from backend.app.api.routes_meetings import router as meetings_router


def create_app() -> FastAPI:
    """Build the FastAPI application with all routers mounted.

    Returns:
        The configured FastAPI instance.
    """
    application = FastAPI(title="G1-T5 Meeting Intelligence API")
    application.include_router(meetings_router)
    application.include_router(chat_router)
    return application


app = create_app()
