"""
agent1_analyst.py — Agent 1: reason over context, pick visualizations, produce blocks.

Purpose:
    The Reason+Execute agent. System prompt = skill file (skill_loader) + tool
    definitions (registry); input = retrieved chunks (+ question in chat mode, or
    an auto-analysis instruction in dashboard mode); output = validated block
    envelopes built via tools/builders.build_block.
    Failure rule (frozen): an invalid tool call is retried once with the
    validation error appended; if still invalid it degrades to a text block.
    analyze() never raises tool/validation problems to the API layer.

Public interface:
    1. analyze(mode, chunks, question=None, *, client=None) -> list[Block].

Consumes:  RetrievedChunks, optional user question
Produces:  block envelopes (tools/schemas.Block)
Used by:   services/dashboard_service.py, services/chat_service.py
Depends on: agents/llm_client.py, agents/skill_loader.py, tools/registry.py, tools/builders.py

Owner: HyperPacket
"""

import json
import logging
from typing import Any, Literal

from app.agents import skill_loader
from app.agents.llm_client import LLMClient, LLMResponseError, ToolCall
from app.rag.retriever import RetrievedChunk
from app.tools import builders, registry
from app.tools.builders import ToolValidationError

logger = logging.getLogger(__name__)

# Instructions appended to the retrieved context, per mode.
DASHBOARD_INSTRUCTION: str = (
    "Auto-analyze this meeting. Call visualization tools to surface the most "
    "important metrics, distributions, action items, and structure you find in "
    "the transcript context above. Make 3-5 tool calls in this single response, "
    "each a different visualization of a different aspect (e.g. one metric, one "
    "chart, one table). Ground every tool call in that context."
)
CHAT_INSTRUCTION: str = (
    "Answer the user's question using only the transcript context above. Call "
    "visualization tools only when a chart, table, metric, timeline, or hierarchy "
    "genuinely helps; otherwise call no tools."
)


def _citations_from_chunks(chunks: list[RetrievedChunk]) -> list[dict[str, int]]:
    """Turn retrieved chunks into citation references for every produced block.

    Args:
        chunks: The context chunks the blocks are grounded in.

    Returns:
        [{"meeting_id", "chunk_id"}] for each chunk.
    """
    return [{"meeting_id": c.meeting_id, "chunk_id": c.chunk_id} for c in chunks]


def _format_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks as a numbered context block for the prompt.

    Args:
        chunks: Retrieved transcript context.

    Returns:
        A newline-joined, source-labelled context string.
    """
    lines = [
        f"[meeting {c.meeting_id} / chunk {c.chunk_id}] {c.content}" for c in chunks
    ]
    return "\n".join(lines) if lines else "(no transcript context retrieved)"


def _build_user_message(
    mode: Literal["dashboard", "chat"], chunks: list[RetrievedChunk], question: str | None
) -> dict[str, str]:
    """Build the single user message: context + the mode-specific instruction.

    Args:
        mode: "dashboard" or "chat".
        chunks: Retrieved transcript context.
        question: User question; required in chat mode.

    Returns:
        An Ollama-format user message.
    """
    context = f"Transcript context:\n{_format_context(chunks)}\n\n"
    if mode == "chat":
        body = f"{context}User question: {question or ''}\n\n{CHAT_INSTRUCTION}"
    else:
        body = f"{context}{DASHBOARD_INSTRUCTION}"
    return {"role": "user", "content": body}


def _degraded_text_block(call: ToolCall, error: Exception, citations: list[dict[str, int]]) -> Any:
    """Build a safe text block when a tool call cannot be validated.

    Args:
        call: The tool call that failed validation twice.
        error: The last validation error.
        citations: Citations to attach.

    Returns:
        A validated text Block describing the degraded result.
    """
    # The raw validation error is developer noise — keep it in the log, not the card.
    logger.warning("Tool call %r failed validation twice: %s", call.name, error)
    markdown = (
        f"_A {call.name} visualization couldn't be generated for this meeting. "
        "Use the refresh button to re-run the analysis._"
    )
    return builders.build_block("text", {"markdown": markdown}, citations=citations)


def _build_block_with_retry(
    client: LLMClient,
    system: str,
    messages: list[dict[str, str]],
    tools: list[dict[str, Any]],
    call: ToolCall,
    citations: list[dict[str, int]],
) -> Any:
    """Validate one tool call; retry once with the error appended, else degrade.

    Args:
        client: LLM client (real or fake).
        system: System prompt.
        messages: The original conversation messages.
        tools: Tool definitions for the retry turn.
        call: The tool call to validate.
        citations: Citations to attach to the resulting block.

    Returns:
        A validated Block (from the call, its correction, or a text fallback).
    """
    try:
        return builders.build_block(call.name, call.arguments, citations=citations)
    except ToolValidationError as first_error:
        retry_messages = [
            *messages,
            {"role": "assistant", "content": f"{call.name}({json.dumps(call.arguments)})"},
            {
                "role": "user",
                "content": (
                    f"That {call.name} call was invalid: {first_error}. "
                    f"Return a corrected {call.name} call."
                ),
            },
        ]
        try:
            retry_calls = client.chat_with_tools(system, retry_messages, tools)
        except LLMResponseError:
            # The correction turn itself failed (e.g. transient Ollama error):
            # degrade rather than crash the whole analysis.
            return _degraded_text_block(call, first_error, citations)
        corrected = _first_call_named(retry_calls, call.name)
        if corrected is not None:
            try:
                return builders.build_block(corrected.name, corrected.arguments, citations=citations)
            except ToolValidationError as second_error:
                return _degraded_text_block(corrected, second_error, citations)
        return _degraded_text_block(call, first_error, citations)


def _first_call_named(calls: list[ToolCall], name: str) -> ToolCall | None:
    """Return the first tool call matching `name`, or the first call, or None.

    Args:
        calls: Tool calls from the retry turn.
        name: The tool name we asked the model to correct.

    Returns:
        The best candidate correction, or None if the model returned nothing.
    """
    for call in calls:
        if call.name == name:
            return call
    return calls[0] if calls else None


def analyze(
    mode: Literal["dashboard", "chat"],
    chunks: list[RetrievedChunk],
    question: str | None = None,
    *,
    client: LLMClient | None = None,
) -> list[Any]:
    """Run Agent 1 and return validated block envelopes.

    Args:
        mode: "dashboard" (auto-analysis) or "chat" (answer support).
        chunks: Retrieved transcript context.
        question: User question; required in chat mode.
        client: LLM client to use; defaults to a real LLMClient (tests inject a fake).

    Returns:
        Zero or more validated block envelopes. Invalid model output degrades to
        a text block rather than raising to the caller.
    """
    client = client or LLMClient()
    system = skill_loader.load()
    tools = registry.to_ollama_tools()
    messages = [_build_user_message(mode, chunks, question)]
    citations = _citations_from_chunks(chunks)

    calls = client.chat_with_tools(system, messages, tools)
    if not calls and mode == "dashboard":
        # ponytail: one retry — the model occasionally answers in prose instead
        # of calling tools, which would leave a "ready" dashboard with 0 blocks.
        retry_messages = [
            *messages,
            {
                "role": "user",
                "content": "You responded without tool calls. Call the visualization tools now.",
            },
        ]
        calls = client.chat_with_tools(system, retry_messages, tools)
    return [
        _build_block_with_retry(client, system, messages, tools, call, citations)
        for call in calls
    ]
