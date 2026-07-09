"""
routes_chat.py — POST /api/chat endpoint.

Purpose:
    Implements the frozen chat contract of plan.md §2.5. Mock-shaped response
    first (bootstrap), real chat_service later; shape never changes.

Public interface:
    1. router          — APIRouter mounted by main.py.
    2. POST /api/chat  — {session_id|null, message} ->
                         {session_id, answer, blocks[], citations[]}.

Consumes:  HTTP JSON {session_id, message}
Produces:  JSON per §2.5
Used by:   main.py, frontend/src/api/client.ts
Depends on: services/chat_service.py

Owner: HyperPacket (contract frozen)
"""

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
async def chat() -> dict[str, Any]:
    """Answer a question over all past meetings (full-history RAG).

    Returns:
        {"session_id": int, "answer": str, "blocks": [Block], "citations": [...]}.
    """
    raise NotImplementedError
