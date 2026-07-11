"""
routes_chat.py — POST /api/chat endpoint.

Purpose:
    Implements the frozen chat contract of plan.md §2.5: answer a question over
    all past meetings (full-history RAG) via chat_service, and return the exact
    response shape. This layer only parses the request and serializes the
    response; the orchestration lives in services/chat_service.py.

Public interface:
    1. router          — APIRouter mounted by main.py.
    2. ChatRequest     — request body model {session_id: int|null, message: str}.
    3. POST /api/chat  — -> {session_id, answer, blocks[], citations[]}.

Consumes:  HTTP JSON {session_id: int|null, message: str}
Produces:  JSON per plan.md §2.5 (exact shape, never changed)
Used by:   frontend/src/api/client.ts, chat tab
Depends on: services/chat_service.py, db/*

Owner: HyperPacket (contract frozen)
"""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.services import chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Chat request body.

    Attributes:
        session_id: Existing chat session id, or None to start a new session.
        message: The user's question.
    """

    session_id: int | None = None
    message: str


@router.post("")
async def chat(request: ChatRequest, session: Session = Depends(get_session)) -> dict[str, Any]:
    """Answer a question over all past meetings (full-history RAG).

    Args:
        request: {session_id: int|null, message: str}. session_id=null starts a
            new session.
        session: Request-scoped database session.

    Returns:
        200 {"session_id", "answer", "blocks": [Block], "citations": [...]}.
        blocks and citations may be empty when the question warrants no
        visualization or has no sources.
    """
    response = chat_service.answer(request.session_id, request.message, session=session)
    session.commit()
    return response
