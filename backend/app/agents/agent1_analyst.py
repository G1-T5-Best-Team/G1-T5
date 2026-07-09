"""
agent1_analyst.py — Agent 1: reason over context, pick visualizations, produce blocks.

Purpose:
    The Reason+Execute agent. System prompt = skill file + tool definitions;
    input = retrieved chunks (+ question in chat mode, or an auto-analysis
    instruction in dashboard mode); output = validated block envelopes built
    via tools/builders.build_block.
    Failure rule (frozen): invalid tool call -> retry once with the validation
    error appended -> still invalid -> degrade to a text block. Never raises to
    the API layer.

Public interface:
    1. analyze(mode, chunks, question=None) -> list — validated block envelopes.

Consumes:  RetrievedChunks, optional user question
Produces:  block envelopes (tools/schemas.Block)
Used by:   services/dashboard_service.py, services/chat_service.py
Depends on: agents/llm_client.py, agents/skill_loader.py, tools/registry.py, tools/builders.py

Owner: HyperPacket
"""

from typing import Any, Literal

from backend.app.rag.retriever import RetrievedChunk


def analyze(
    mode: Literal["dashboard", "chat"],
    chunks: list[RetrievedChunk],
    question: str | None = None,
) -> list[Any]:
    """Run Agent 1 and return validated block envelopes.

    Args:
        mode: "dashboard" (auto-analysis) or "chat" (answer support).
        chunks: Retrieved transcript context.
        question: User question; required in chat mode.

    Returns:
        Zero or more validated block envelopes (never raises on bad LLM output).
    """
    raise NotImplementedError
