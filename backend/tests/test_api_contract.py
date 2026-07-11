"""
test_api_contract.py — every endpoint returns the frozen §2.5 response shape.

Purpose:
    Drives the FastAPI app with a TestClient over an in-memory SQLite session
    (dependency-overridden) and, for the write endpoints, monkeypatched services.
    This asserts the API layer's contract — status codes and response shapes —
    independently of Ollama, pgvector, or teammates' unfinished internals.

Owner: HyperPacket
"""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import get_session
from app.db.models import Base, Chunk, DashboardBlock, Meeting
from app.main import create_app
from app.services import chat_service, dashboard_service, ingestion_service

_SAMPLE_BLOCK = {
    "type": "text",
    "title": "Summary",
    "payload": {"markdown": "A short summary."},
    "narration": "The meeting summary.",
    "citations": [{"meeting_id": 1, "chunk_id": 1}],
}


@pytest.fixture()
def client_and_session():
    """Return (TestClient, Session) sharing an in-memory SQLite DB via override.

    Yields:
        A tuple of the TestClient and the seeded SQLAlchemy Session.
    """
    # StaticPool + check_same_thread=False: the TestClient serves requests in a
    # separate thread, which must share this same in-memory database connection.
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()

    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    client = TestClient(app)
    try:
        yield client, session
    finally:
        app.dependency_overrides.clear()
        session.close()


def _seed_meeting(session, num_chunks: int = 2) -> int:
    """Insert a meeting with chunks and return its id.

    Args:
        session: Open session.
        num_chunks: How many chunk rows to attach.

    Returns:
        The new meeting id.
    """
    meeting = Meeting(
        title="Q3 Planning",
        uploaded_at=datetime(2026, 7, 1, 10, 0, 0),
        source_filename="q3.txt",
        file_format="txt",
        raw_transcript="...",
        speaker_names=["Speaker 1", "Speaker 2"],
        meta={"status": "ready"},
    )
    session.add(meeting)
    session.flush()
    for index in range(num_chunks):
        session.add(Chunk(meeting_id=meeting.id, chunk_index=index, speaker="Speaker 1", content=f"line {index}"))
    session.commit()
    return meeting.id


def test_list_meetings_shape(client_and_session):
    """GET /api/meetings returns the frozen summary shape with chunk counts."""
    client, session = client_and_session
    _seed_meeting(session, num_chunks=3)

    response = client.get("/api/meetings")

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list) and len(body) == 1
    assert set(body[0]) == {"meeting_id", "title", "uploaded_at", "num_chunks"}
    assert body[0]["num_chunks"] == 3


def test_get_meeting_shape_and_404(client_and_session):
    """GET /api/meetings/{id} returns the detail shape, or 404 when missing."""
    client, session = client_and_session
    meeting_id = _seed_meeting(session)

    response = client.get(f"/api/meetings/{meeting_id}")
    assert response.status_code == 200
    assert set(response.json()) == {
        "meeting_id", "title", "uploaded_at", "source_filename", "file_format", "speaker_names",
    }

    assert client.get("/api/meetings/99999").status_code == 404


def test_get_dashboard_shape(client_and_session):
    """GET /api/meetings/{id}/dashboard returns {meeting_id, blocks:[Block]}."""
    client, session = client_and_session
    meeting_id = _seed_meeting(session)
    session.add(DashboardBlock(meeting_id=meeting_id, position=0, block=_SAMPLE_BLOCK))
    session.commit()

    response = client.get(f"/api/meetings/{meeting_id}/dashboard")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"meeting_id", "blocks"}
    assert body["blocks"] == [_SAMPLE_BLOCK]


def test_upload_shape(client_and_session, monkeypatch):
    """POST /api/meetings returns 201 {meeting_id, title, status} (services stubbed)."""
    client, session = client_and_session

    def _fake_ingest(raw, filename, *, session):
        meeting = Meeting(
            title="Uploaded", source_filename=filename, file_format="txt",
            raw_transcript=raw, speaker_names=[], meta={"status": "processing"},
        )
        session.add(meeting)
        session.flush()
        return meeting.id

    monkeypatch.setattr(ingestion_service, "ingest", _fake_ingest)
    monkeypatch.setattr(dashboard_service, "generate_dashboard", lambda meeting_id: None)

    response = client.post("/api/meetings", files={"file": ("m.txt", b"Speaker 1: hi", "text/plain")})

    assert response.status_code == 201
    assert set(response.json()) == {"meeting_id", "title", "status"}
    assert response.json()["status"] == "processing"


def test_chat_shape(client_and_session, monkeypatch):
    """POST /api/chat returns the frozen {session_id, answer, blocks, citations} shape."""
    client, _ = client_and_session
    monkeypatch.setattr(
        chat_service,
        "answer",
        lambda session_id, message, *, session: {
            "session_id": 1, "answer": "Answer.", "blocks": [], "citations": [],
        },
    )

    response = client.post("/api/chat", json={"session_id": None, "message": "hi"})

    assert response.status_code == 200
    assert set(response.json()) == {"session_id", "answer", "blocks", "citations"}
