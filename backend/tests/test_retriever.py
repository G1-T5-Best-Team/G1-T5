"""
test_retriever.py — known chunks in, correct one ranks first; citation fields populated.

Purpose:
    Exercises the real RAG path (embedder -> vector_store -> retriever) against a
    live Postgres+pgvector database. Embeddings are stubbed to deterministic
    one-hot vectors (via monkeypatching embedder.embed) so the test needs no
    Ollama, yet cosine ranking is fully real pgvector SQL.

    The test SKIPS (never fails) when no pgvector database is reachable at
    TEST_DATABASE_URL / config.database_url — pgvector cosine search cannot run
    on the SQLite db_session fixture in conftest.py.

Owner: HyperPacket
"""

import os
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.db.models import Base, Meeting
from app.rag import embedder, retriever
from app.rag.embedder import EMBEDDING_DIM

# Each known chunk gets a one-hot vector at a distinct axis so cosine distance
# is 0 to its own query and ~1 to the others — deterministic, model-free ranking.
_AXIS = {"api": 0, "timeline": 1, "budget": 2}


def _one_hot(axis: int) -> list[float]:
    """Return a EMBEDDING_DIM vector that is 1.0 at `axis`, 0.0 elsewhere.

    Args:
        axis: Index of the single non-zero component.

    Returns:
        A unit vector along the given axis.
    """
    vector = [0.0] * EMBEDDING_DIM
    vector[axis] = 1.0
    return vector


@pytest.fixture()
def pg_session():
    """Yield a Session bound to a live pgvector DB, or skip if none is reachable.

    Runs entirely inside a transaction that is rolled back on teardown, so no
    test data persists.

    Yields:
        An open SQLAlchemy Session against Postgres+pgvector.
    """
    url = os.environ.get("TEST_DATABASE_URL", get_settings().database_url)
    engine = create_engine(url)
    try:
        connection = engine.connect()
    except Exception as exc:  # noqa: BLE001 — any driver/connect error means "no DB"
        pytest.skip(f"No pgvector database reachable at {url}: {exc}")

    transaction = connection.begin()
    try:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    except Exception as exc:  # noqa: BLE001 — server without pgvector is unusable here
        transaction.rollback()
        connection.close()
        pytest.skip(f"pgvector extension unavailable: {exc}")

    Base.metadata.create_all(bind=connection)
    session = sessionmaker(bind=connection)()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()  # undo everything, including CREATE TABLE
        connection.close()


def _seed_meeting(session, title: str) -> int:
    """Insert a Meeting row and return its id.

    Args:
        session: Open session.
        title: Meeting title.

    Returns:
        The new meeting id.
    """
    meeting = Meeting(
        title=title,
        source_filename=f"{title}.txt",
        file_format="txt",
        raw_transcript="...",
        speaker_names=["Speaker 1"],
        meta={},
    )
    session.add(meeting)
    session.flush()
    return meeting.id


def _chunk(index: int, content: str) -> SimpleNamespace:
    """Build an ingestion-style chunk object accepted by vector_store.insert_chunks.

    Args:
        index: chunk_index.
        content: Chunk text.

    Returns:
        An object exposing chunk_index, speaker, start_hint, content.
    """
    return SimpleNamespace(chunk_index=index, speaker="Speaker 1", start_hint=None, content=content)


def test_correct_chunk_ranks_first(pg_session, monkeypatch):
    """The chunk whose embedding matches the query ranks first with full citation fields."""
    from app.rag import vector_store

    meeting_id = _seed_meeting(pg_session, "Q3 Planning")
    seeds = [
        ("api", "Speaker 1: We must cut API latency by 40 percent this quarter."),
        ("timeline", "Speaker 1: Feature freeze lands on July 10th."),
        ("budget", "Speaker 1: The budget allocates 70 percent to core features."),
    ]
    pairs = [(_chunk(i, content), _one_hot(_AXIS[key])) for i, (key, content) in enumerate(seeds)]
    vector_store.insert_chunks(pg_session, meeting_id, pairs)

    # The query embeds onto the "api" axis, so the API chunk must win.
    monkeypatch.setattr(embedder, "embed", lambda texts: [_one_hot(_AXIS["api"])])

    results = retriever.retrieve("How much are we cutting API latency?", top_k=3, session=pg_session)

    assert len(results) == 3
    top = results[0]
    assert "API latency" in top.content  # the API chunk ranked first
    # Citation fields are all populated (these become the answer's citations).
    assert top.meeting_id == meeting_id
    assert isinstance(top.chunk_id, int) and top.chunk_id > 0
    assert top.content
    assert top.score > 0.9  # cosine distance ~0 -> score ~1
    # Ranking is strictly descending by score.
    assert results[0].score >= results[1].score >= results[2].score


def test_meeting_scope_filters_other_meetings(pg_session, monkeypatch):
    """meeting_id scope restricts results to a single meeting; None searches all."""
    from app.rag import vector_store

    meeting_a = _seed_meeting(pg_session, "Meeting A")
    meeting_b = _seed_meeting(pg_session, "Meeting B")
    vector_store.insert_chunks(
        pg_session, meeting_a, [(_chunk(0, "Speaker 1: API latency in meeting A."), _one_hot(_AXIS["api"]))]
    )
    vector_store.insert_chunks(
        pg_session, meeting_b, [(_chunk(0, "Speaker 1: API latency in meeting B."), _one_hot(_AXIS["api"]))]
    )
    monkeypatch.setattr(embedder, "embed", lambda texts: [_one_hot(_AXIS["api"])])

    scoped = retriever.retrieve("api", top_k=10, meeting_id=meeting_b, session=pg_session)
    assert {r.meeting_id for r in scoped} == {meeting_b}

    all_meetings = retriever.retrieve("api", top_k=10, meeting_id=None, session=pg_session)
    assert {r.meeting_id for r in all_meetings} == {meeting_a, meeting_b}
