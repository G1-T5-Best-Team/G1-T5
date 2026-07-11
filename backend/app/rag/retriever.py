"""
retriever.py — top-k retrieval with meeting scoping; the source of citations.

Purpose:
    Wraps embed + vector search into one call. Every RetrievedChunk carries the
    ids that become the `citations` field in dashboard blocks and chat answers.
    Scoping is by meeting_id: None = all meetings (chat mode); a specific id =
    one meeting (dashboard mode).

Public interface:
    1. RetrievedChunk                              — meeting_id, chunk_id, content, score.
    2. retrieve(query, top_k, meeting_id=None, *, session=None) — ranked chunks.

Consumes:  query string
Produces:  list[RetrievedChunk]
Used by:   services/dashboard_service.py, services/chat_service.py, eval scripts
Depends on: rag/embedder.py, rag/vector_store.py, db/database.py

Owner: HyperPacket
"""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.database import get_session
from app.rag import embedder, vector_store


@dataclass(frozen=True)
class RetrievedChunk:
    """One retrieval hit; feeds agent context and answer citations.

    Attributes:
        meeting_id: Source meeting row id.
        chunk_id: Source chunk row id.
        content: Chunk text (speaker labels inline).
        score: Similarity score in [-1, 1] (higher = more relevant), derived as
            1 - cosine_distance.
    """

    meeting_id: int
    chunk_id: int
    content: str
    score: float


def _search_in_session(
    session: Session, query: str, top_k: int, meeting_id: int | None
) -> list[RetrievedChunk]:
    """Embed the query and search within an already-open session.

    Args:
        session: Open database session.
        query: Natural-language question or analysis instruction.
        top_k: Number of chunks to return.
        meeting_id: Scope to one meeting; None = all meetings.

    Returns:
        Chunks ordered by descending relevance.
    """
    query_vector = embedder.embed([query])[0]
    hits = vector_store.search(session, query_vector, top_k, meeting_id)
    return [
        RetrievedChunk(
            meeting_id=chunk.meeting_id,
            chunk_id=chunk.id,
            content=chunk.content,
            score=1.0 - distance,  # cosine distance -> similarity
        )
        for chunk, distance in hits
    ]


def retrieve(
    query: str, top_k: int, meeting_id: int | None = None, *, session: Session | None = None
) -> list[RetrievedChunk]:
    """Retrieve the most relevant chunks for a query.

    Args:
        query: Natural-language question or analysis instruction.
        top_k: Number of chunks to return.
        meeting_id: Scope to one meeting (dashboard mode); None = all meetings
            (chat mode).
        session: Optional open session to reuse (services pass their request
            session; eval/tests may inject one). When None, a short-lived
            session is opened and closed here.

    Returns:
        Chunks ordered by descending relevance; empty if nothing is stored yet.
    """
    if session is not None:
        return _search_in_session(session, query, top_k, meeting_id)

    session_generator = get_session()
    owned_session = next(session_generator)
    try:
        return _search_in_session(owned_session, query, top_k, meeting_id)
    finally:
        session_generator.close()
