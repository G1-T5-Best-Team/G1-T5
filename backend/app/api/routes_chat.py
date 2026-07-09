"""
routes_chat.py — POST /api/chat endpoint.

Purpose:
    Implements the frozen chat contract of plan.md §2.5. The bootstrap step
    ("contracts as code") makes this return mock data with correct shapes;
    real chat_service replaces it later. Response shape never changes.

Public interface:
    1. router          — APIRouter mounted by main.py.
    2. POST /api/chat  — {session_id|null, message} ->
                         {session_id, answer, blocks[], citations[]}.

Consumes:  HTTP JSON {session_id: int|null, message: str}
Produces:  JSON per plan.md §2.5 (exact shape, never changed)
Used by:   frontend/src/api/client.ts, chat tab
Depends on: services/chat_service.py

Owner: HyperPacket (contract frozen)
"""

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api/chat", tags=["chat"])


# ============================================================================
# Mock response data (for bootstrap; replaced by real chat_service later)
# ============================================================================


MOCK_CITATIONS = [
    {"meeting_id": 1, "chunk_id": 5, "excerpt": "Sara: We need to allocate resources carefully."},
    {"meeting_id": 2, "chunk_id": 8, "excerpt": "Omar: The timeline is tight but achievable."},
]

MOCK_CHAT_BLOCKS = [
    {
        "type": "chart",
        "title": "Resource Allocation Across Meetings",
        "payload": {
            "chart_type": "bar",
            "x_label": "Resource Type",
            "y_label": "Percentage",
            "series": [
                {
                    "name": "Meeting 1",
                    "points": [
                        {"x": "Backend", "y": 40},
                        {"x": "Frontend", "y": 35},
                        {"x": "DevOps", "y": 25},
                    ],
                },
                {
                    "name": "Meeting 2",
                    "points": [
                        {"x": "Backend", "y": 45},
                        {"x": "Frontend", "y": 30},
                        {"x": "DevOps", "y": 25},
                    ],
                },
            ],
        },
        "narration": "Resource allocation has been consistent across recent planning meetings.",
        "citations": [{"meeting_id": 1, "chunk_id": 5}, {"meeting_id": 2, "chunk_id": 8}],
    },
]


# ============================================================================
# Endpoint
# ============================================================================


@router.post("")
async def chat(request_body: dict[str, Any]) -> dict[str, Any]:
    """Answer a question over all past meetings (full-history RAG).

    Args:
        request_body: {session_id: int|null, message: str}.
            session_id=null starts a new session.

    Returns:
        200 {session_id: int, answer: str, blocks: [Block], citations: [...]}.
            blocks and citations may be empty if the question doesn't warrant
            a visualization or has no sources.

    Side effects (real service):
        - Retrieve top-k chunks from all meetings (pgvector RAG).
        - Agent 1 decides visualization tools (optional).
        - Agent 2 writes cited answer.
        - Persist chat_message to the session.

    Currently (bootstrap):
        Returns mock data; real chat_service replaces this.
    """
    # Mock response
    return {
        "session_id": 1,
        "answer": "Resource allocation has been a key topic across meetings. The team consistently dedicates 40-45% to backend, 30-35% to frontend, and 20-25% to DevOps. This reflects our priority on core infrastructure while maintaining UI quality.",
        "blocks": MOCK_CHAT_BLOCKS,
        "citations": MOCK_CITATIONS,
    }
