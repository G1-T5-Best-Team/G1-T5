"""
ingestion_service.py — orchestrates parse -> clean -> chunk -> embed -> store.

Purpose:
    Glue between ranoomalkaabneh-ui's ingestion pipeline and HyperPacket's
    embed/store. Persists the meetings row and its embedded chunks; returns the
    new meeting id. Called by the upload endpoint.

Public interface:
    1. ingest(raw, filename) -> int — full pipeline; returns meeting_id.

Consumes:  raw uploaded file content + filename
Produces:  meetings + chunks rows
Used by:   api/routes_meetings.py
Depends on: ingestion/*, rag/embedder.py, rag/vector_store.py, db/*

Owners: ranoomalkaabneh-ui + HyperPacket
"""


def ingest(raw: str, filename: str) -> int:
    """Ingest one uploaded transcript end to end.

    Args:
        raw: Full text content of the uploaded file.
        filename: Original filename (drives parser choice).

    Returns:
        The new meeting's id.

    Raises:
        ParseError: If the file cannot be parsed (API maps to 400).
    """
    raise NotImplementedError
