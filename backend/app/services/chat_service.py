"""
chat_service.py — chat orchestration: retrieve -> agents -> cited answer.

Purpose:
    Handles one chat turn: retrieve across all meetings, Agent 1 (0..n blocks),
    Agent 2 (grounded cited answer), persist chat_messages, return the §2.5
    response shape.

Public interface:
    1. answer(session_id, message) -> dict — {session_id, answer, blocks, citations}.

Consumes:  user message + optional session id
Produces:  chat_sessions/chat_messages rows; response dict
Used by:   api/routes_chat.py
Depends on: rag/retriever.py, agents/*, tools/builders.py, db/*

Owner: HyperPacket
"""

from typing import Any


def answer(session_id: int | None, message: str) -> dict[str, Any]:
    """Answer one chat message with full-history RAG.

    Args:
        session_id: Existing chat session, or None to start a new one.
        message: The user's question.

    Returns:
        {"session_id", "answer", "blocks", "citations"} per §2.5.
    """
    raise NotImplementedError
