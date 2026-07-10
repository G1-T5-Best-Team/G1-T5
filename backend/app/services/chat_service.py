"""
chat_service.py — chat orchestration: retrieve -> agents -> cited answer.

Purpose:
    Handles one chat turn: retrieve across all meetings, Agent 1 (0..n blocks),
    Agent 2 (grounded cited answer), persist chat_messages, return the §2.5
    response shape.

Public interface:
    1. answer(session_id, message, *, session=None, client=None) -> dict
       — {session_id, answer, blocks, citations}.

Consumes:  user message + optional session id
Produces:  chat_sessions/chat_messages rows; response dict
Used by:   api/routes_chat.py
Depends on: rag/retriever.py, agents/*, db/*

Owner: HyperPacket
"""

from typing import Any

from sqlalchemy.orm import Session

from app.agents import agent1_analyst, agent2_narrator
from app.agents.llm_client import LLMClient
from app.config import get_settings
from app.db.database import get_session
from app.db.models import ChatMessage, ChatSession


def _get_or_create_session(session: Session, session_id: int | None) -> int:
    """Return an existing chat session id, creating a new session when needed.

    Args:
        session: Open database session.
        session_id: Requested chat session id, or None / unknown to start fresh.

    Returns:
        The chat session id to use for this turn.
    """
    if session_id is not None and session.get(ChatSession, session_id) is not None:
        return session_id
    chat_session = ChatSession()
    session.add(chat_session)
    session.flush()  # assign id
    return chat_session.id


def _persist_turn(
    session: Session, session_id: int, message: str, answer_text: str, blocks: list, citations: list
) -> None:
    """Persist the user question and the assistant's cited answer.

    Args:
        session: Open database session.
        session_id: Owning chat session.
        message: The user's question.
        answer_text: Agent 2's grounded answer.
        blocks: Serialized Block dicts (may be empty).
        citations: Citation dicts backing the answer (may be empty).
    """
    session.add(ChatMessage(session_id=session_id, role="user", content=message))
    session.add(
        ChatMessage(
            session_id=session_id,
            role="assistant",
            content=answer_text,
            blocks=blocks or None,
            citations=citations or None,
        )
    )


def _run(session: Session, session_id: int | None, message: str, client: LLMClient | None) -> dict[str, Any]:
    """Execute one chat turn within an open session.

    Args:
        session: Open database session.
        session_id: Existing chat session, or None to start a new one.
        message: The user's question.
        client: LLM client for Agent 1 (defaults to a real client downstream).

    Returns:
        The §2.5 response dict.
    """
    from app.rag import retriever  # local import: retriever opens its own session otherwise

    resolved_id = _get_or_create_session(session, session_id)
    chunks = retriever.retrieve(message, get_settings().top_k, meeting_id=None, session=session)
    blocks = agent1_analyst.analyze("chat", chunks, question=message, client=client)
    narration = agent2_narrator.narrate("chat", chunks, blocks, question=message)

    serialized_blocks = [block.model_dump() for block in blocks]
    _persist_turn(session, resolved_id, message, narration.text, serialized_blocks, narration.citations)
    return {
        "session_id": resolved_id,
        "answer": narration.text,
        "blocks": serialized_blocks,
        "citations": narration.citations,
    }


def answer(
    session_id: int | None,
    message: str,
    *,
    session: Session | None = None,
    client: LLMClient | None = None,
) -> dict[str, Any]:
    """Answer one chat message with full-history RAG.

    Args:
        session_id: Existing chat session, or None to start a new one.
        message: The user's question.
        session: Optional open session to reuse; when None a session is opened
            and committed here.
        client: Optional LLM client (tests inject a fake).

    Returns:
        {"session_id", "answer", "blocks", "citations"} per §2.5.
    """
    if session is not None:
        return _run(session, session_id, message, client)

    generator = get_session()
    owned_session = next(generator)
    try:
        response = _run(owned_session, session_id, message, client)
        owned_session.commit()
        return response
    finally:
        generator.close()
