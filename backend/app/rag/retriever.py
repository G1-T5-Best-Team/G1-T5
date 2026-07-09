"""
retriever.py — top-k retrieval with meeting scoping; the source of citations.

Purpose:
    Wraps embed + vector search into one call. Every RetrievedChunk carries the
    ids that become the `citations` field in dashboard blocks and chat answers.
    Scopes: chat = all meetings; dashboard = current meeting + top-k historical.

Public interface:
    1. RetrievedChunk                     — meeting_id, chunk_id, content, score.
    2. retrieve(query, top_k, scope)      — ranked chunks for a query.

Consumes:  query string
Produces:  list[RetrievedChunk]
Used by:   services/dashboard_service.py, services/chat_service.py, eval scripts
Depends on: rag/embedder.py, rag/vector_store.py

Owner: HyperPacket
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedChunk:
    """One retrieval hit; feeds agent context and answer citations.

    Attributes:
        meeting_id: Source meeting row id.
        chunk_id: Source chunk row id.
        content: Chunk text (speaker labels inline).
        score: Similarity score (higher = more relevant).
    """

    meeting_id: int
    chunk_id: int
    content: str
    score: float


def retrieve(query: str, top_k: int, meeting_id: int | None = None) -> list[RetrievedChunk]:
    """Retrieve the most relevant chunks for a query.

    Args:
        query: Natural-language question or analysis instruction.
        top_k: Number of chunks to return.
        meeting_id: Scope to one meeting (dashboard mode); None = all meetings (chat mode).

    Returns:
        Chunks ordered by descending relevance.
    """
    raise NotImplementedError
