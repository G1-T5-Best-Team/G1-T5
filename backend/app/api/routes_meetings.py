"""
routes_meetings.py — /api/meetings endpoints (upload, list, get, dashboard).

Purpose:
    Implements the frozen API contract of plan.md §2.5 for meetings. The
    "contracts as code" bootstrap step makes these return mock data with
    correct shapes; real services replace the mocks later. Response shapes
    never change. Only this layer converts exceptions to HTTP responses.

Public interface:
    1. router                        — APIRouter mounted by main.py.
    2. POST /api/meetings            — upload -> 201 {meeting_id, title, status}.
    3. GET  /api/meetings            — list -> [{meeting_id, title, uploaded_at, num_chunks}].
    4. GET  /api/meetings/{id}       — meeting fields + speaker_names.
    5. GET  /api/meetings/{id}/dashboard — {meeting_id, blocks: [Block]}.

Consumes:  HTTP requests (multipart upload)
Produces:  JSON per §2.5
Used by:   main.py, frontend/src/api/client.ts
Depends on: services/*, tools/schemas.py

Owner: HyperPacket (contract frozen)
"""

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api/meetings", tags=["meetings"])


@router.post("", status_code=201)
async def upload_meeting() -> dict[str, Any]:
    """Upload a transcript file; starts ingestion + dashboard auto-analysis.

    Returns:
        {"meeting_id": int, "title": str, "status": "processing"|"ready"}.
    """
    raise NotImplementedError


@router.get("")
async def list_meetings() -> list[dict[str, Any]]:
    """List all meetings.

    Returns:
        [{"meeting_id", "title", "uploaded_at", "num_chunks"}].
    """
    raise NotImplementedError


@router.get("/{meeting_id}")
async def get_meeting(meeting_id: int) -> dict[str, Any]:
    """Fetch one meeting's fields + speaker_names.

    Args:
        meeting_id: Meeting row id.

    Returns:
        Meeting fields per §2.5.
    """
    raise NotImplementedError


@router.get("/{meeting_id}/dashboard")
async def get_dashboard(meeting_id: int) -> dict[str, Any]:
    """Fetch the auto-generated dashboard blocks for a meeting.

    Args:
        meeting_id: Meeting row id.

    Returns:
        {"meeting_id": int, "blocks": [Block envelope]}.
    """
    raise NotImplementedError
