
"""
test_registry_builders.py — registry and block builder validation tests.

Purpose:
    1. Verify that the registry contains exactly the six visualization tools.
    2. Verify that to_ollama_tools produces six well-formed function definitions.
    3. Verify that build_block validates payloads and builds Block envelopes.
    4. Verify that unknown tools and invalid payloads raise ToolValidationError.
    5. Verify that validation error messages identify the invalid field.

Consumes:
    TOOL_REGISTRY and to_ollama_tools from app.tools.registry.
    ToolValidationError and build_block from app.tools.builders.

Produces:
    Pytest assertions confirming registry and builder behavior.

Depends on:
    pytest, app.tools.registry, app.tools.builders

Owner: RahafALmanaseer
"""

import pytest

from app.tools.builders import ToolValidationError, build_block
from app.tools.registry import TOOL_REGISTRY, to_ollama_tools
from app.tools.schemas import Block, ChartPayload, Citation


EXPECTED_TOOL_NAMES = {
    "chart",
    "table",
    "metric",
    "timeline",
    "hierarchy",
    "text",
}


def test_registry_contains_six_visualization_tools() -> None:
    """Verify that the registry contains exactly the six agreed tool names."""
    assert set(TOOL_REGISTRY) == EXPECTED_TOOL_NAMES
    assert len(TOOL_REGISTRY) == 6


def test_ollama_tools_returns_six_definitions() -> None:
    """Verify that one Ollama definition is generated for each registry tool."""
    tools = to_ollama_tools()

    assert len(tools) == 6


def test_ollama_tool_definitions_are_well_formed() -> None:
    """Verify that every Ollama definition has the required function fields."""
    tools = to_ollama_tools()
    returned_names: set[str] = set()

    for tool in tools:
        assert tool["type"] == "function"
        assert "function" in tool

        function_definition = tool["function"]

        assert isinstance(function_definition["name"], str)
        assert function_definition["name"]
        assert isinstance(function_definition["description"], str)
        assert function_definition["description"]
        assert isinstance(function_definition["parameters"], dict)
        assert function_definition["parameters"]["type"] == "object"

        returned_names.add(function_definition["name"])

    assert returned_names == EXPECTED_TOOL_NAMES


def test_build_block_accepts_valid_chart_payload() -> None:
    """Verify that a valid chart tool call produces a Block envelope."""
    block = build_block(
        tool_name="chart",
        raw_args={
            "chart_type": "bar",
            "x_label": "Participant",
            "y_label": "Speaking time",
            "series": [
                {
                    "name": "Minutes",
                    "points": [
                        {"x": "Sara", "y": 20},
                        {"x": "Omar", "y": 10},
                    ],
                }
            ],
        },
        narration="Sara had the highest speaking time.",
        citations=[
            {
                "meeting_id": 1,
                "chunk_id": 12,
            }
        ],
    )

    assert isinstance(block, Block)
    assert block.type == "chart"
    assert block.title == "Chart"
    assert isinstance(block.payload, ChartPayload)
    assert block.narration == "Sara had the highest speaking time."
    assert block.citations == [
        Citation(
            meeting_id=1,
            chunk_id=12,
        )
    ]


@pytest.mark.parametrize(
    ("tool_name", "raw_args"),
    [
        (
            "chart",
            {
                "chart_type": "pie",
                "x_label": "Participant",
                "y_label": "Percentage",
                "series": [
                    {
                        "name": "Speaking share",
                        "points": [
                            {"x": "Sara", "y": 60},
                            {"x": "Omar", "y": 40},
                        ],
                    }
                ],
            },
        ),
        (
            "table",
            {
                "columns": ["Task", "Owner"],
                "rows": [["Prepare report", "Sara"]],
            },
        ),
        (
            "metric",
            {
                "value": 7,
                "unit": None,
                "label": "Action items",
                "delta": None,
                "delta_direction": None,
            },
        ),
        (
            "timeline",
            {
                "events": [
                    {
                        "time_hint": "10:05",
                        "label": "Budget review",
                        "description": "The team reviewed the budget.",
                    }
                ]
            },
        ),
        (
            "hierarchy",
            {
                "root": {
                    "label": "Project",
                    "children": [
                        {
                            "label": "Backend",
                            "children": [],
                        }
                    ],
                }
            },
        ),
        (
            "text",
            {
                "markdown": "## Meeting summary",
            },
        ),
    ],
)
def test_build_block_accepts_each_registered_payload(
    tool_name: str,
    raw_args: dict[str, object],
) -> None:
    """Verify that every registered tool accepts a valid payload."""
    block = build_block(
        tool_name=tool_name,
        raw_args=raw_args,
    )

    assert block.type == tool_name
    assert block.title == tool_name.title()
    assert block.narration == ""
    assert block.citations == []


def test_build_block_rejects_unknown_tool() -> None:
    """Verify that an unregistered tool raises ToolValidationError."""
    with pytest.raises(ToolValidationError) as exc_info:
        build_block(
            tool_name="map",
            raw_args={},
        )

    error_message = str(exc_info.value)

    assert "Unknown tool" in error_message
    assert "map" in error_message


def test_build_block_rejects_invalid_chart_payload() -> None:
    """Verify that invalid chart arguments raise ToolValidationError."""
    with pytest.raises(ToolValidationError) as exc_info:
        build_block(
            tool_name="chart",
            raw_args={
                "chart_type": "bar",
                "x_label": "Participant",
                "y_label": "Minutes",
                "series": [],
            },
        )

    error_message = str(exc_info.value)

    assert "chart" in error_message
    assert "series" in error_message


def test_build_block_rejects_invalid_table_payload() -> None:
    """Verify that invalid table arguments name the mismatched rows."""
    with pytest.raises(ToolValidationError) as exc_info:
        build_block(
            tool_name="table",
            raw_args={
                "columns": ["Task", "Owner", "Deadline"],
                "rows": [["Prepare report", "Sara"]],
            },
        )

    error_message = str(exc_info.value)

    assert "table" in error_message
    assert "row 0" in error_message


def test_build_block_rejects_invalid_citation() -> None:
    """Verify that malformed citation data raises ToolValidationError."""
    with pytest.raises(ToolValidationError) as exc_info:
        build_block(
            tool_name="text",
            raw_args={
                "markdown": "Meeting summary",
            },
            citations=[
                {
                    "meeting_id": 1,
                }
            ],
        )

    assert "chunk_id" in str(exc_info.value)
