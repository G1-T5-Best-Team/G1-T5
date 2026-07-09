"""
agent2_narrator.py — Agent 2: writes the human-readable, cited text.

Purpose:
    Dashboard mode: one insight sentence/paragraph per block. Chat mode: a
    direct answer grounded ONLY in the retrieved chunks, with citations for
    every claim; if the chunks lack the answer, it says so — never guesses.

Public interface:
    1. NarrationResult                                  — text + citations.
    2. narrate(mode, chunks, blocks, question=None)     — the narration/answer.

Consumes:  RetrievedChunks, Agent 1's blocks, optional question
Produces:  NarrationResult
Used by:   services/dashboard_service.py, services/chat_service.py
Depends on: agents/llm_client.py

Owner: RahafALmanaseer
"""

from dataclasses import dataclass
from typing import Any, Literal

from backend.app.rag.retriever import RetrievedChunk


@dataclass(frozen=True)
class NarrationResult:
    """Agent 2 output.

    Attributes:
        text: The narration (dashboard) or answer (chat).
        citations: [{"meeting_id": int, "chunk_id": int}] backing the claims.
    """

    text: str
    citations: list[dict[str, int]]


def narrate(
    mode: Literal["dashboard", "chat"],
    chunks: list[RetrievedChunk],
    blocks: list[Any],
    question: str | None = None,
) -> NarrationResult:
    """Write grounded narration or a cited answer.

    Args:
        mode: "dashboard" or "chat".
        chunks: Retrieved transcript context (the only allowed knowledge source).
        blocks: Agent 1's structured output to narrate.
        question: User question; required in chat mode.

    Returns:
        NarrationResult with citations for every claim.
    """
    raise NotImplementedError
