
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

from app.tools.schemas import (
    ChartPayload,
    HierarchyPayload,
    MetricPayload,
    TablePayload,
    TextPayload,
    TimelinePayload,
)


TOOL_REGISTRY: dict[str, Any] = {
    "chart": ChartPayload,
    "table": TablePayload,
    "metric": MetricPayload,
    "timeline": TimelinePayload,
    "hierarchy": HierarchyPayload,
    "text": TextPayload,
}


TOOL_DESCRIPTIONS: dict[str, str] = {
    "chart": (
        "Use chart when numeric values should be visualized. "
        "Choose bar for category comparisons, line for trends over time, "
        "pie for proportions of a whole, and scatter for relationships."
    ),
    "table": (
        "Use table for structured information such as action items, "
        "decisions, owners, deadlines, or comparisons."
    ),
    "metric": (
        "Use metric for one important headline number, optionally with "
        "a comparison against a previous meeting."
    ),
    "timeline": (
        "Use timeline when information is naturally ordered in time or "
        "represents a sequence of meeting events."
    ),
    "hierarchy": (
        "Use hierarchy for parent-child relationships such as organization "
        "structures, topic trees, or nested categories."
    ),
    "text": (
        "Use text when no visualization would improve understanding. "
        "Return markdown only."
    ),
}


def to_ollama_tools() -> list[dict[str, Any]]:
    """Convert every registered payload schema into an Ollama function-tool definition.

    Returns:
        One well-formed tool definition per registry entry (name, description,
        JSON-schema parameters via model_json_schema()).
    """
    tools: list[dict[str, Any]] = []

    for tool_name, schema in TOOL_REGISTRY.items():
        tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": TOOL_DESCRIPTIONS[tool_name],
                    "parameters": schema.model_json_schema(),
                },
            }
        )

    return tools
