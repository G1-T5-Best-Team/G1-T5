"""
registry.py — single mapping from tool name to payload schema + Ollama tool defs.

Purpose:
    The one place that knows which visualization tools exist. Converts each
    payload schema into an Ollama/OpenAI-style function-tool definition; the
    per-tool descriptions written here are half of Agent 1's accuracy.

Public interface:
    1. TOOL_REGISTRY               — {"chart": ChartPayload, "table": ..., ...}.
    2. to_ollama_tools() -> list   — tool definitions for LLMClient.chat_with_tools.

Consumes:  payload models from tools/schemas.py
Produces:  Ollama tool definition dicts
Used by:   agents/agent1_analyst.py, tools/builders.py
Depends on: tools/schemas.py

Owner: RahafALmanaseer
"""

from typing import Any

TOOL_REGISTRY: dict[str, Any] = {}


def to_ollama_tools() -> list[dict[str, Any]]:
    """Convert every registered payload schema into an Ollama function-tool def.

    Returns:
        One well-formed tool definition per registry entry (name, description,
        JSON-schema parameters via model_json_schema()).
    """
    raise NotImplementedError
