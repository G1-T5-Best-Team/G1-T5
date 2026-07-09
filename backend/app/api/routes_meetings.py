"""
routes_meetings.py — /api/meetings endpoints (upload, list, get, dashboard).

Purpose:
    Implements the frozen API contract of plan.md §2.5 for meetings:
    POST /api/meetings (upload), GET /api/meetings (list),
    GET /api/meetings/{id} (details), GET /api/meetings/{id}/dashboard (viz blocks).
    The bootstrap step ("contracts as code") makes these return mock data with
    correct shapes per the envelope contract; real services replace the mocks later.
    Response shapes are frozen and never change. Only this layer converts exceptions
    to HTTP responses.

Public interface:
    1. router                        — APIRouter mounted by main.py.
    2. POST /api/meetings            — multipart upload -> 201 {meeting_id, title, status}.
    3. GET  /api/meetings            — -> 200 [{meeting_id, title, uploaded_at, num_chunks}].
    4. GET  /api/meetings/{id}       — -> 200 {meeting fields + speaker_names}.
    5. GET  /api/meetings/{id}/dashboard — -> 200 {meeting_id, blocks: [Block]}.

Consumes:  HTTP requests (multipart upload for POST)
Produces:  JSON per plan.md §2.5 (exact shapes, never changed)
Used by:   frontend/src/api/client.ts, E2E tests
Depends on: services/*, tools/schemas.py

Owner: HyperPacket (contract frozen)
"""

from typing import Any

from fastapi import APIRouter, File, UploadFile

router = APIRouter(prefix="/api/meetings", tags=["meetings"])


# ============================================================================
# Mock response data (for bootstrap; replaced by real services later)
# ============================================================================


MOCK_MEETINGS = [
    {
        "meeting_id": 1,
        "title": "Q3 Planning Kickoff",
        "uploaded_at": "2026-07-01T10:00:00Z",
        "num_chunks": 24,
    },
    {
        "meeting_id": 2,
        "title": "Product Roadmap Review",
        "uploaded_at": "2026-07-02T14:30:00Z",
        "num_chunks": 18,
    },
]

MOCK_MEETING_DETAIL = {
    "meeting_id": 1,
    "title": "Q3 Planning Kickoff",
    "uploaded_at": "2026-07-01T10:00:00Z",
    "source_filename": "q3_kickoff.txt",
    "file_format": "txt",
    "speaker_names": ["Sara", "Omar", "Raneem", "Rahaf"],
}

# These are from frontend/src/mocks/ (6 example blocks for the dashboard)
MOCK_DASHBOARD_BLOCKS = [
    {
        "type": "metric",
        "title": "Speaking Time Distribution",
        "payload": {
            "value": "42%",
            "unit": "%",
            "label": "Sara's Speaking Time",
            "delta": 5,
            "delta_direction": "up",
        },
        "narration": "Sara led the discussion with 42% of talk time, up 5% from last week's sync.",
        "citations": [{"meeting_id": 1, "chunk_id": 3}],
    },
    {
        "type": "chart",
        "title": "Topic Distribution",
        "payload": {
            "chart_type": "pie",
            "x_label": "Topics",
            "y_label": "percentage",
            "series": [
                {
                    "name": "Distribution",
                    "points": [
                        {"x": "Q3 Goals", "y": 35},
                        {"x": "Resource Allocation", "y": 30},
                        {"x": "Risk Mitigation", "y": 20},
                        {"x": "Timeline", "y": 15},
                    ],
                }
            ],
        },
        "narration": "The team spent most time on Q3 goals and resource allocation.",
        "citations": [{"meeting_id": 1, "chunk_id": 5}],
    },
    {
        "type": "table",
        "title": "Action Items",
        "payload": {
            "columns": ["Owner", "Action", "Due Date"],
            "rows": [
                ["Sara", "Finalize Q3 roadmap", "2026-07-15"],
                ["Omar", "Design new dashboard UI", "2026-07-20"],
                ["Raneem", "Setup CI/CD pipeline", "2026-07-10"],
                ["Rahaf", "Optimize retrieval model", "2026-07-25"],
            ],
        },
        "narration": "Four action items were assigned with clear ownership and deadlines.",
        "citations": [{"meeting_id": 1, "chunk_id": 12}],
    },
    {
        "type": "timeline",
        "title": "Q3 Milestones",
        "payload": {
            "events": [
                {
                    "time_hint": "July 10",
                    "label": "MVP Feature Freeze",
                    "description": "All features must be code-complete.",
                },
                {
                    "time_hint": "July 15",
                    "label": "Internal Testing Begins",
                    "description": "QA team starts comprehensive testing.",
                },
                {
                    "time_hint": "July 25",
                    "label": "Public Beta Launch",
                    "description": "Limited release to early users.",
                },
            ]
        },
        "narration": "Three major milestones were agreed upon for Q3.",
        "citations": [{"meeting_id": 1, "chunk_id": 18}],
    },
    {
        "type": "hierarchy",
        "title": "Team Organization",
        "payload": {
            "root": {
                "label": "Engineering",
                "children": [
                    {
                        "label": "Backend",
                        "children": [
                            {"label": "Database", "children": []},
                            {"label": "API", "children": []},
                        ],
                    },
                    {
                        "label": "Frontend",
                        "children": [
                            {"label": "Components", "children": []},
                            {"label": "Pages", "children": []},
                        ],
                    },
                ],
            }
        },
        "narration": "The team structure reflects separation of concerns across frontend and backend.",
        "citations": [{"meeting_id": 1, "chunk_id": 7}],
    },
    {
        "type": "text",
        "title": "Summary",
        "payload": {
            "markdown": "## Q3 Planning Kickoff Summary\n\nThe team met to discuss Q3 objectives and resource allocation. Key decisions:\n\n- **Roadmap**: Focus on MVP features with stretch goals for advanced analytics.\n- **Resources**: Allocate 70% to core features, 20% to DevOps/infrastructure, 10% to technical debt.\n- **Timeline**: Feature freeze on July 10, public beta by July 25.\n\nAll team members acknowledged the aggressive timeline but expressed confidence in delivery."
        },
        "narration": "A comprehensive summary of the Q3 planning meeting was recorded.",
        "citations": [{"meeting_id": 1, "chunk_id": 1}],
    },
]


# ============================================================================
# Endpoints (bootstrap mock responses)
# ============================================================================


@router.post("")
async def upload_meeting(file: UploadFile = File(...)) -> dict[str, Any]:
    """Upload a new transcript file and trigger ingestion.

    Args:
        file: The transcript file (.txt, .md, .xml, or .json).

    Returns:
        201 {meeting_id, title, status}.

    Side effects (real service):
        - Parse → clean → chunk → embed → store.
        - Run dashboard auto-analysis (Agent 1 + Agent 2).
        - Persist dashboard_blocks.

    Currently (bootstrap):
        Returns mock data; real ingestion_service replaces this.
    """
    # Mock response
    return {
        "meeting_id": 3,
        "title": file.filename or "Untitled Meeting",
        "status": "processing",
    }


@router.get("")
async def list_meetings() -> list[dict[str, Any]]:
    """List all uploaded meetings (summaries only).

    Returns:
        200 [{meeting_id, title, uploaded_at, num_chunks}, ...].

    Currently (bootstrap):
        Returns mock data.
    """
    return MOCK_MEETINGS


@router.get("/{meeting_id}")
async def get_meeting(meeting_id: int) -> dict[str, Any]:
    """Retrieve full details of one meeting.

    Args:
        meeting_id: The meeting ID.

    Returns:
        200 {meeting_id, title, uploaded_at, source_filename, file_format,
             speaker_names}.

    Currently (bootstrap):
        Returns mock data for meeting_id=1; 404 otherwise.
    """
    if meeting_id == 1:
        return MOCK_MEETING_DETAIL
    return {"error": "Meeting not found"}


@router.get("/{meeting_id}/dashboard")
async def get_dashboard(meeting_id: int) -> dict[str, Any]:
    """Retrieve the dashboard visualization blocks for a meeting.

    Args:
        meeting_id: The meeting ID.

    Returns:
        200 {meeting_id, blocks: [Block, ...]}.
        Each Block matches the envelope from plan.md §2.3.

    Currently (bootstrap):
        Returns 6 mock blocks for meeting_id=1; empty for others.
    """
    if meeting_id == 1:
        return {
            "meeting_id": 1,
            "blocks": MOCK_DASHBOARD_BLOCKS,
        }
    return {
        "meeting_id": meeting_id,
        "blocks": [],
    }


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
