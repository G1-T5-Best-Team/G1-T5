"""
builders.py — validates raw LLM tool arguments and builds block envelopes.

Purpose:
    The exact function Agent 1 calls with a model's raw tool-call arguments.
    Validates against the registry schema; on failure raises
    ToolValidationError whose message carries the readable pydantic error
    (Agent 1 appends it to its one retry).

Public interface:
    1. ToolValidationError                                  — invalid payload.
    2. build_block(tool_name, raw_args, narration, citations) -> Block.

Consumes:  tool name + raw argument dict from the LLM
Produces:  validated Block envelopes
Used by:   agents/agent1_analyst.py
Depends on: tools/schemas.py, tools/registry.py

Owner: RahafALmanaseer
"""

from typing import Any


class ToolValidationError(Exception):
    """Raised when raw tool arguments fail schema validation; message names the bad field."""


def build_block(
    tool_name: str,
    raw_args: dict[str, Any],
    narration: str = "",
    citations: list[dict[str, int]] | None = None,
) -> Any:
    """Validate raw tool arguments and assemble a Block envelope.

    Args:
        tool_name: Registry key ("chart", "table", "metric", "timeline", "hierarchy", "text").
        raw_args: Raw arguments exactly as the LLM produced them.
        narration: Agent 2 text to embed in the block (may be filled later).
        citations: [{"meeting_id", "chunk_id"}] source references.

    Returns:
        A validated Block.

    Raises:
        ToolValidationError: If tool_name is unknown or raw_args fail validation.
    """
    raise NotImplementedError
