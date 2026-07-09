"""
vector_store.py — inserts and searches chunk vectors in Postgres/pgvector.

Purpose:
    The only file that runs vector SQL. Stores embedded chunks and performs
    cosine-distance top-k search, optionally scoped to one meeting
    (meeting_id=None searches all meetings — the MVP default).

Public interface:
    1. insert_chunks(session, meeting_id, chunks_with_vectors) — persist chunks + embeddings.
    2. search(session, query_vector, top_k, meeting_id=None) -> list[ChunkRow] — nearest chunks.

Consumes:  Chunks + vectors from embedder, a SQLAlchemy session
Produces:  chunks table rows / ranked search results
Used by:   rag/retriever.py, services/ingestion_service.py
Depends on: db/models.py, pgvector

Owner: HyperPacket
"""

from typing import Any

from sqlalchemy.orm import Session


def insert_chunks(
    session: Session, meeting_id: int, chunks_with_vectors: list[tuple[Any, list[float]]]
) -> None:
    """Persist a meeting's chunks with their embeddings.

    Args:
        session: Open database session.
        meeting_id: Owning meeting row id.
        chunks_with_vectors: (Chunk, embedding vector) pairs, chunk_index order.
    """
    raise NotImplementedError


def search(
    session: Session, query_vector: list[float], top_k: int, meeting_id: int | None = None
) -> list[Any]:
    """Return the top_k nearest chunks by cosine distance.

    Args:
        session: Open database session.
        query_vector: Embedded query.
        top_k: Number of results.
        meeting_id: Restrict to one meeting; None = all meetings.

    Returns:
        Chunk rows ordered by ascending distance.
    """
    raise NotImplementedError
