"""
vector_store.py — inserts and searches chunk vectors in Postgres/pgvector.

Purpose:
    The only file that runs vector SQL. Stores embedded chunks and performs
    cosine-distance top-k search, optionally scoped to one meeting
    (meeting_id=None searches all meetings — the MVP default).

Public interface:
    1. insert_chunks(session, meeting_id, chunks_with_vectors) — persist chunks + embeddings.
    2. search(session, query_vector, top_k, meeting_id=None) -> list[tuple[Chunk, float]]
       — (chunk, cosine_distance) pairs, nearest first.

Consumes:  Chunks + vectors from embedder, a SQLAlchemy session
Produces:  chunks table rows / ranked (Chunk, distance) results
Used by:   rag/retriever.py, services/ingestion_service.py
Depends on: db/models.py, pgvector

Owner: HyperPacket
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Chunk


def insert_chunks(
    session: Session, meeting_id: int, chunks_with_vectors: list[tuple[Any, list[float]]]
) -> None:
    """Persist a meeting's chunks with their embeddings.

    Args:
        session: Open database session.
        meeting_id: Owning meeting row id.
        chunks_with_vectors: (ingestion Chunk, embedding vector) pairs, in
            chunk_index order. The ingestion Chunk carries chunk_index, speaker,
            content, and start_hint (see ingestion/parsers/base.Chunk).

    Side effects:
        Adds Chunk rows to the session and flushes so their ids are assigned.
    """
    rows = [
        Chunk(
            meeting_id=meeting_id,
            chunk_index=source_chunk.chunk_index,
            speaker=source_chunk.speaker,
            start_hint=source_chunk.start_hint,
            content=source_chunk.content,
            embedding=vector,
        )
        for source_chunk, vector in chunks_with_vectors
    ]
    session.add_all(rows)
    session.flush()  # assign primary keys without committing the caller's transaction


def search(
    session: Session, query_vector: list[float], top_k: int, meeting_id: int | None = None
) -> list[tuple[Chunk, float]]:
    """Return the top_k nearest chunks by cosine distance.

    Args:
        session: Open database session.
        query_vector: Embedded query.
        top_k: Number of results.
        meeting_id: Restrict to one meeting; None = all meetings (MVP default).

    Returns:
        (Chunk, cosine_distance) pairs ordered by ascending distance (nearest
        first). cosine_distance is in [0, 2]; 0 means identical direction.
    """
    distance = Chunk.embedding.cosine_distance(query_vector).label("distance")
    statement = select(Chunk, distance)
    if meeting_id is not None:
        statement = statement.where(Chunk.meeting_id == meeting_id)
    statement = statement.order_by(distance.asc()).limit(top_k)
    return [(chunk, float(dist)) for chunk, dist in session.execute(statement).all()]
