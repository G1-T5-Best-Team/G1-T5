"""
routes_meetings.py — /api/meetings endpoints (upload, list, get, dashboard).

Purpose:
    Implements the frozen API contract of plan.md §2.5 for meetings:
    POST /api/meetings (upload), GET /api/meetings (list),
    GET /api/meetings/{id} (details), GET /api/meetings/{id}/dashboard (viz blocks).
    Upload ingests the file synchronously (parse->clean->chunk->embed->store) then
    schedules dashboard auto-analysis as a background task. Response shapes are
    frozen and never change. This layer is the ONLY place that maps exceptions to
    HTTP responses.

Public interface:
    1. router                        — APIRouter mounted by main.py.
    2. POST /api/meetings            — multipart upload -> 201 {meeting_id, title, status}.
    3. GET  /api/meetings            — -> 200 [{meeting_id, title, uploaded_at, num_chunks}].
    4. GET  /api/meetings/{id}       — -> 200 {meeting fields + speaker_names}.
    5. GET  /api/meetings/{id}/dashboard — -> 200 {meeting_id, blocks: [Block]}.

Consumes:  HTTP requests (multipart upload for POST)
Produces:  JSON per plan.md §2.5 (exact shapes, never changed)
Used by:   frontend/src/api/client.ts, E2E tests
Depends on: services/*, db/*, ingestion/parsers/base (ParseError)

Owner: HyperPacket (contract frozen)
"""

from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.db.models import Chunk, DashboardBlock, Meeting
from app.ingestion.parsers.base import ParseError
from app.services import dashboard_service, ingestion_service

router = APIRouter(prefix="/api/meetings", tags=["meetings"])

STATUS_PROCESSING: str = "processing"


@router.post("", status_code=201)
async def upload_meeting(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    """Upload a transcript file; ingest it and start dashboard auto-analysis.

    Args:
        background_tasks: FastAPI background-task registry.
        file: The transcript file (.txt, .md, .xml, or .json).
        session: Request-scoped database session.

    Returns:
        201 {"meeting_id", "title", "status": "processing"}.

    Raises:
        HTTPException: 400 if the file cannot be parsed.
    """
    raw = (await file.read()).decode("utf-8", errors="replace")
    filename = file.filename or "upload.txt"
    try:
        meeting_id = ingestion_service.ingest(raw, filename, session=session)
    except ParseError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    title = session.get(Meeting, meeting_id).title
    session.commit()
    # Auto-analysis is slow (LLM calls); run it after the response is sent.
    background_tasks.add_task(dashboard_service.generate_dashboard, meeting_id)
    return {"meeting_id": meeting_id, "title": title, "status": STATUS_PROCESSING}


@router.get("")
async def list_meetings(session: Session = Depends(get_session)) -> list[dict[str, Any]]:
    """List all meetings with their chunk counts.

    Args:
        session: Request-scoped database session.

    Returns:
        200 [{"meeting_id", "title", "uploaded_at", "num_chunks"}, ...].
    """
    statement = (
        select(Meeting.id, Meeting.title, Meeting.uploaded_at, func.count(Chunk.id))
        .outerjoin(Chunk, Chunk.meeting_id == Meeting.id)
        .group_by(Meeting.id)
        .order_by(Meeting.uploaded_at.desc())
    )
    return [
        {
            "meeting_id": meeting_id,
            "title": title,
            "uploaded_at": uploaded_at.isoformat(),
            "num_chunks": num_chunks,
        }
        for meeting_id, title, uploaded_at, num_chunks in session.execute(statement).all()
    ]


@router.get("/{meeting_id}")
async def get_meeting(meeting_id: int, session: Session = Depends(get_session)) -> dict[str, Any]:
    """Fetch one meeting's fields + speaker_names.

    Args:
        meeting_id: Meeting row id.
        session: Request-scoped database session.

    Returns:
        200 meeting fields per §2.5.

    Raises:
        HTTPException: 404 if the meeting does not exist.
    """
    meeting = session.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return {
        "meeting_id": meeting.id,
        "title": meeting.title,
        "uploaded_at": meeting.uploaded_at.isoformat(),
        "source_filename": meeting.source_filename,
        "file_format": meeting.file_format,
        "speaker_names": meeting.speaker_names,
    }


@router.post("/{meeting_id}/dashboard/refresh", status_code=202)
async def refresh_dashboard(
    meeting_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    """Re-run dashboard auto-analysis from scratch, as if just uploaded.

    Deletes the stored blocks immediately (so the UI's empty-blocks polling
    kicks in) and schedules the same background analysis used by upload.

    Args:
        meeting_id: Meeting row id.
        background_tasks: FastAPI background-task registry.
        session: Request-scoped database session.

    Returns:
        202 {"meeting_id", "status": "processing"}.

    Raises:
        HTTPException: 404 if the meeting does not exist.
    """
    meeting = session.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    session.query(DashboardBlock).filter(DashboardBlock.meeting_id == meeting_id).delete()
    meeting.meta = {**(meeting.meta or {}), "status": STATUS_PROCESSING}
    session.commit()
    background_tasks.add_task(dashboard_service.generate_dashboard, meeting_id)
    return {"meeting_id": meeting_id, "status": STATUS_PROCESSING}


@router.get("/{meeting_id}/dashboard")
async def get_dashboard(meeting_id: int, session: Session = Depends(get_session)) -> dict[str, Any]:
    """Fetch the auto-generated dashboard blocks for a meeting.

    Args:
        meeting_id: Meeting row id.
        session: Request-scoped database session.

    Returns:
        200 {"meeting_id", "blocks": [Block envelope]}; empty blocks if not ready.
    """
    statement = (
        select(DashboardBlock.block)
        .where(DashboardBlock.meeting_id == meeting_id)
        .order_by(DashboardBlock.position.asc())
    )
    blocks = list(session.scalars(statement).all())
    return {"meeting_id": meeting_id, "blocks": blocks}
