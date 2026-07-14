"""
ingestion_service.py — orchestrates parse -> clean -> chunk -> embed -> store.

Purpose:
    Glue between ranoomalkaabneh-ui's ingestion pipeline and HyperPacket's
    embed/store. Persists the meetings row and its embedded chunks; returns the
    new meeting id. Called by the upload endpoint.

Public interface:
    1. ingest(raw, filename, *, session=None) -> int — full pipeline; returns meeting_id.

Consumes:  raw uploaded file content + filename
Produces:  meetings + chunks rows
Used by:   api/routes_meetings.py
Depends on: ingestion/*, rag/embedder.py, rag/vector_store.py, db/*

Owners: ranoomalkaabneh-ui + HyperPacket
"""

import re
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.database import get_session
from app.db.models import Meeting
from app.ingestion import chunker, cleaner
from app.ingestion.parsers.base import ParsedTranscript, get_parser
from app.rag import embedder, vector_store

# Initial processing status stored in Meeting.meta (no dedicated column in the
# frozen schema); the dashboard service flips it to "ready" when analysis finishes.
STATUS_PROCESSING: str = "processing"

# Parsers fall back to this when the file carries no explicit title.
FALLBACK_TITLE: str = "Untitled Transcript"


def _title_from_filename(filename: str) -> str:
    """Derive a human-readable title from an uploaded filename.

    "atlas_launch-review.txt" -> "Atlas Launch Review". Words that already
    contain capitals (e.g. "FY27") are kept as-is.
    """
    stem = re.sub(r"[_\-]+", " ", Path(filename).stem).strip()
    if not stem:
        return FALLBACK_TITLE
    return " ".join(w.capitalize() if w.islower() else w for w in stem.split())


def _persist_meeting(
    session: Session, raw: str, filename: str, parsed: ParsedTranscript, chunks: list
) -> int:
    """Persist the meeting row and its embedded chunks.

    Args:
        session: Open database session.
        raw: Original file content (stored verbatim).
        filename: Uploaded filename.
        parsed: The cleaned transcript (title/speakers/format).
        chunks: Chunker output (embedded and stored).

    Returns:
        The new meeting id.
    """
    title = parsed.title if parsed.title and parsed.title != FALLBACK_TITLE else _title_from_filename(filename)
    meeting = Meeting(
        title=title,
        source_filename=filename,
        file_format=parsed.source_format,
        raw_transcript=raw,
        speaker_names=parsed.speakers,
        meta={"status": STATUS_PROCESSING},
    )
    session.add(meeting)
    session.flush()  # assign meeting.id

    vectors = embedder.embed([chunk.content for chunk in chunks]) if chunks else []
    vector_store.insert_chunks(session, meeting.id, list(zip(chunks, vectors)))
    return meeting.id


def ingest(raw: str, filename: str, *, session: Session | None = None) -> int:
    """Ingest one uploaded transcript end to end.

    Args:
        raw: Full text content of the uploaded file.
        filename: Original filename (drives parser choice).
        session: Optional open session to reuse; when None a session is opened
            and committed here.

    Returns:
        The new meeting's id.

    Raises:
        ParseError: If the file cannot be parsed (API maps to 400).
    """
    parsed = get_parser(filename).parse(raw)
    cleaned = cleaner.clean(parsed)
    chunks = chunker.chunk(cleaned)

    if session is not None:
        return _persist_meeting(session, raw, filename, cleaned, chunks)

    generator = get_session()
    owned_session = next(generator)
    try:
        meeting_id = _persist_meeting(owned_session, raw, filename, cleaned, chunks)
        owned_session.commit()
        return meeting_id
    finally:
        generator.close()
