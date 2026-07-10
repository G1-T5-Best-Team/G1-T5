"""
test_services.py — ingestion/dashboard/chat orchestration against a real DB.

Purpose:
    Verifies the service glue that HyperPacket owns while stubbing the teammate
    pieces it orchestrates (parser/cleaner/chunker and Agent 1 / Agent 2) with
    canned outputs, plus embed(). This isolates the persistence + wiring logic:
    - ingest() persists a meeting and its embedded chunks,
    - generate_dashboard() persists narrated blocks and flips status to "ready",
    - answer() persists the chat turn and returns the §2.5 shape.
    Uses the real pgvector DB (pg_session); skips if none is reachable.

Owner: HyperPacket
"""

from types import SimpleNamespace

from app.agents.agent2_narrator import NarrationResult
from app.db.models import ChatMessage, ChatSession, Chunk, DashboardBlock, Meeting
from app.ingestion.parsers.base import Chunk as IngestChunk
from app.ingestion.parsers.base import ParsedTranscript
from app.services import chat_service, dashboard_service, ingestion_service
from app.tools.schemas import Block, Citation, MetricPayload

_DIM = 768


def _fake_metric_block() -> Block:
    """Return a valid metric Block for stubbing Agent 1 output."""
    return Block(
        type="metric",
        title="Speaking Time",
        payload=MetricPayload(value="42%", unit="%", label="Speaker 1"),
        narration="",
        citations=[Citation(meeting_id=1, chunk_id=1)],
    )


def test_ingest_persists_meeting_and_chunks(pg_session, monkeypatch):
    """ingest() runs the pipeline (stubbed) and stores a meeting + its chunks."""
    parsed = ParsedTranscript(
        title="Q3 Kickoff",
        speakers=["Speaker 1", "Speaker 2"],
        utterances=[],
        source_format="txt",
    )
    ingest_chunks = [
        IngestChunk(chunk_index=0, speaker="Speaker 1", content="Speaker 1: hello", start_hint=None),
        IngestChunk(chunk_index=1, speaker="Speaker 2", content="Speaker 2: hi", start_hint=None),
    ]
    monkeypatch.setattr(ingestion_service, "get_parser", lambda fn: SimpleNamespace(parse=lambda raw: parsed))
    monkeypatch.setattr(ingestion_service.cleaner, "clean", lambda t: t)
    monkeypatch.setattr(ingestion_service.chunker, "chunk", lambda t: ingest_chunks)
    monkeypatch.setattr(ingestion_service.embedder, "embed", lambda texts: [[0.1] * _DIM for _ in texts])

    meeting_id = ingestion_service.ingest("raw text", "kickoff.txt", session=pg_session)

    meeting = pg_session.get(Meeting, meeting_id)
    assert meeting.title == "Q3 Kickoff"
    assert meeting.file_format == "txt"
    assert meeting.meta["status"] == "processing"
    stored = pg_session.query(Chunk).filter(Chunk.meeting_id == meeting_id).all()
    assert len(stored) == 2
    assert stored[0].content == "Speaker 1: hello"


def test_generate_dashboard_persists_narrated_blocks(pg_session, monkeypatch):
    """generate_dashboard() narrates blocks, persists them, and marks the meeting ready."""
    meeting = Meeting(
        title="M", source_filename="m.txt", file_format="txt",
        raw_transcript="...", speaker_names=["Speaker 1"], meta={"status": "processing"},
    )
    pg_session.add(meeting)
    pg_session.flush()
    pg_session.add(Chunk(meeting_id=meeting.id, chunk_index=0, speaker="Speaker 1", content="Speaker 1: hi"))
    pg_session.flush()

    monkeypatch.setattr(dashboard_service.agent1_analyst, "analyze", lambda *a, **k: [_fake_metric_block()])
    monkeypatch.setattr(
        dashboard_service.agent2_narrator,
        "narrate",
        lambda *a, **k: NarrationResult(text="Speaker 1 led the meeting.", citations=[]),
    )

    count = dashboard_service.generate_dashboard(meeting.id, session=pg_session)

    assert count == 1
    blocks = pg_session.query(DashboardBlock).filter(DashboardBlock.meeting_id == meeting.id).all()
    assert len(blocks) == 1
    assert blocks[0].block["narration"] == "Speaker 1 led the meeting."
    assert pg_session.get(Meeting, meeting.id).meta["status"] == "ready"


def test_answer_persists_turn_and_returns_shape(pg_session, monkeypatch):
    """answer() persists the user+assistant messages and returns the §2.5 shape."""
    from app.rag import retriever

    monkeypatch.setattr(retriever, "retrieve", lambda *a, **k: [])
    monkeypatch.setattr(chat_service.agent1_analyst, "analyze", lambda *a, **k: [])
    monkeypatch.setattr(
        chat_service.agent2_narrator,
        "narrate",
        lambda *a, **k: NarrationResult(text="Here is the answer.", citations=[{"meeting_id": 1, "chunk_id": 2}]),
    )

    response = chat_service.answer(None, "What happened?", session=pg_session)

    assert set(response) == {"session_id", "answer", "blocks", "citations"}
    assert response["answer"] == "Here is the answer."
    assert response["citations"] == [{"meeting_id": 1, "chunk_id": 2}]
    assert pg_session.query(ChatSession).count() == 1
    roles = [m.role for m in pg_session.query(ChatMessage).order_by(ChatMessage.id).all()]
    assert roles == ["user", "assistant"]
