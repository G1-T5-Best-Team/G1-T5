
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

from pydantic import ValidationError

from app.tools.registry import TOOL_REGISTRY
from app.tools.schemas import Block, Citation


class ToolValidationError(Exception):
    """Raised when raw tool arguments fail schema validation.

    The exception message includes the unknown tool name or the readable
    Pydantic validation error so Agent 1 can use it during its retry.
    """


def build_block(
    tool_name: str,
    raw_args: dict[str, Any],
    narration: str = "",
    citations: list[dict[str, int]] | None = None,
) -> Block:
    """Validate raw tool arguments and assemble a Block envelope.

    Args:
        tool_name: Registry key ("chart", "table", "metric", "timeline",
            "hierarchy", or "text").
        raw_args: Raw arguments exactly as the LLM produced them.
        narration: Agent 2 text to embed in the block; may be filled later.
        citations: Source references containing meeting_id and chunk_id.

    Returns:
        A validated Block envelope.

    Raises:
        ToolValidationError: If tool_name is unknown, raw_args fail payload
            validation, or citations fail validation.
    """
    if tool_name not in TOOL_REGISTRY:
        available_tools = ", ".join(sorted(TOOL_REGISTRY))
        raise ToolValidationError(
            f"Unknown tool '{tool_name}'. Available tools: {available_tools}"
        )

    schema = TOOL_REGISTRY[tool_name]

    try:
        validated_payload = schema.model_validate(raw_args)
        validated_citations = [
            Citation.model_validate(citation)
            for citation in (citations or [])
        ]

        return Block(
            type=tool_name,
            title=_build_default_title(tool_name),
            payload=validated_payload,
            narration=narration,
            citations=validated_citations,
        )
    except ValidationError as exc:
        raise ToolValidationError(
            f"Invalid payload for tool '{tool_name}': {exc}"
        ) from exc


def _build_default_title(tool_name: str) -> str:
    """Build a readable default title from a registered tool name.

    Args:
        tool_name: Registered visualization tool name.

    Returns:
        A human-readable title for the block.
    """
    return tool_name.replace("_", " ").title()
