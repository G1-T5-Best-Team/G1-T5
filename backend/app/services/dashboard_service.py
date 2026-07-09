"""
dashboard_service.py — auto-analysis on upload: agents -> dashboard blocks.

Purpose:
    After ingestion, runs retrieval (dashboard scope) -> Agent 1 (several
    blocks) -> Agent 2 (narrations) and persists dashboard_blocks. Runs as a
    FastAPI BackgroundTask: meeting status goes processing -> ready.

Public interface:
    1. generate_dashboard(meeting_id) -> None — runs the pipeline, persists blocks.

Consumes:  meeting_id of an ingested meeting
Produces:  dashboard_blocks rows; meeting status flip
Used by:   api/routes_meetings.py (background task on upload)
Depends on: rag/retriever.py, agents/*, tools/builders.py, db/*

Owner: HyperPacket
"""


def generate_dashboard(meeting_id: int) -> None:
    """Run auto-analysis for one meeting and persist its dashboard blocks.

    Args:
        meeting_id: The ingested meeting to analyze.
    """
    raise NotImplementedError
