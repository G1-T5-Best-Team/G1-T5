"""
dashboard_service.py — auto-analysis pipeline that populates a meeting's dashboard.

Purpose:
    Runs after upload (as a FastAPI BackgroundTask). Loads the meeting's chunks
    as context, asks Agent 1 for visualization blocks, asks Agent 2 to write one
    grounded insight per block, persists them as dashboard_blocks, and flips the
    meeting status from "processing" to "ready".

Public interface:
    1. generate_dashboard(meeting_id, *, session=None, client=None) -> int
       — build + persist the dashboard blocks; returns how many were stored.

Consumes:  a meeting id (its chunks must already be stored)
Produces:  dashboard_blocks rows + Meeting.meta["status"] = "ready"
Used by:   api/routes_meetings.py (upload background task)
Depends on: agents/agent1_analyst.py, agents/agent2_narrator.py, db/*, rag/retriever.py

Owner: HyperPacket
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import agent1_analyst, agent2_narrator
from app.agents.llm_client import LLMClient, LLMResponseError
from app.db.database import get_session
from app.db.models import Chunk, DashboardBlock, Meeting
from app.rag.retriever import RetrievedChunk
from app.tools import builders

STATUS_READY: str = "ready"
# How many of the meeting's own chunks feed dashboard auto-analysis (MVP cap).
DASHBOARD_CONTEXT_LIMIT: int = 50


def _load_meeting_context(session: Session, meeting_id: int) -> list[RetrievedChunk]:
    """Load a meeting's stored chunks as context for auto-analysis.

    Args:
        session: Open database session.
        meeting_id: The meeting to analyze.

    Returns:
        The meeting's chunks (chunk_index order) as RetrievedChunk context.
    """
    statement = (
        select(Chunk)
        .where(Chunk.meeting_id == meeting_id)
        .order_by(Chunk.chunk_index.asc())
        .limit(DASHBOARD_CONTEXT_LIMIT)
    )
    return [
        RetrievedChunk(meeting_id=meeting_id, chunk_id=row.id, content=row.content, score=1.0)
        for row in session.scalars(statement).all()
    ]


def _narrate_blocks(blocks: list, chunks: list[RetrievedChunk]) -> None:
    """Fill each block's narration with a grounded insight from Agent 2 (in place).

    Args:
        blocks: Agent 1's validated blocks.
        chunks: The context the blocks are grounded in.
    """
    for block in blocks:
        result = agent2_narrator.narrate("dashboard", chunks, [block])
        block.narration = result.text


def _persist_blocks(session: Session, meeting_id: int, blocks: list) -> None:
    """Replace the meeting's dashboard blocks with the freshly built ones.

    Args:
        session: Open database session.
        meeting_id: Owning meeting.
        blocks: Validated block envelopes to store, in display order.
    """
    session.query(DashboardBlock).filter(DashboardBlock.meeting_id == meeting_id).delete()
    for position, block in enumerate(blocks):
        session.add(DashboardBlock(meeting_id=meeting_id, position=position, block=block.model_dump()))


def _mark_ready(session: Session, meeting_id: int) -> None:
    """Set the meeting's status to "ready" in its meta JSON.

    Args:
        session: Open database session.
        meeting_id: The meeting whose analysis just finished.
    """
    meeting = session.get(Meeting, meeting_id)
    if meeting is not None:
        meeting.meta = {**(meeting.meta or {}), "status": STATUS_READY}


def _run(session: Session, meeting_id: int, client: LLMClient | None) -> int:
    """Execute the full dashboard pipeline within an open session.

    Args:
        session: Open database session.
        meeting_id: The meeting to analyze.
        client: LLM client for Agent 1 (defaults to a real client downstream).

    Returns:
        The number of dashboard blocks persisted.
    """
    chunks = _load_meeting_context(session, meeting_id)
    blocks = agent1_analyst.analyze("dashboard", chunks, client=client)
    _narrate_blocks(blocks, chunks)
    _persist_blocks(session, meeting_id, blocks)
    _mark_ready(session, meeting_id)
    return len(blocks)


def generate_dashboard(
    meeting_id: int, *, session: Session | None = None, client: LLMClient | None = None
) -> int:
    """Build and persist the dashboard blocks for a meeting.

    Args:
        meeting_id: The meeting to analyze (chunks already stored).
        session: Optional open session to reuse; when None a session is opened
            and committed here (the background-task path).
        client: Optional LLM client (tests inject a fake).

    Returns:
        The number of dashboard blocks persisted.
    """
    if session is not None:
        return _run(session, meeting_id, client)

    generator = get_session()
    owned_session = next(generator)
    try:
        count = _run(owned_session, meeting_id, client)
        owned_session.commit()
        return count
    except LLMResponseError as exc:
        # ponytail: the LLM died mid-analysis (e.g. transient cloud 500s).
        # Resolve the dashboard with an explanatory text block instead of
        # leaving the meeting stuck on "processing" forever.
        owned_session.rollback()
        note = builders.build_block(
            "text",
            {"markdown": f"_Auto-analysis failed ({exc}). Re-upload the transcript to retry._"},
            citations=[],
        )
        _persist_blocks(owned_session, meeting_id, [note])
        _mark_ready(owned_session, meeting_id)
        owned_session.commit()
        return 1
    finally:
        generator.close()
