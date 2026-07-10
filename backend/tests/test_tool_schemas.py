
"""
test_tool_schemas.py — valid and invalid payload tests for all six block types.

Purpose:
    1. Verify that valid visualization payloads pass Pydantic validation.
    2. Verify that invalid chart payloads reject empty series, empty points,
       negative values, and NaN values.
    3. Verify that table rows match the number of columns.
    4. Verify that valid metric, timeline, hierarchy, and text payloads pass.
    5. Verify that hierarchy depth greater than five levels is rejected.

Consumes:
    Pydantic payload models from app.tools.schemas.

Produces:
    Pytest assertions confirming payload validation behavior.

Depends on:
    pytest, pydantic, app.tools.schemas

Owner: RahafALmanaseer
"""

import math

import pytest
from pydantic import ValidationError

from app.tools.schemas import (
    ChartPayload,
    HierarchyPayload,
    MetricPayload,
    TablePayload,
    TextPayload,
    TimelinePayload,
)


def test_chart_payload_accepts_valid_data() -> None:
    """Verify that a valid chart payload passes validation."""
    payload = ChartPayload(
        chart_type="bar",
        x_label="Participant",
        y_label="Speaking time",
        series=[
            {
                "name": "Minutes",
                "points": [
                    {"x": "Sara", "y": 20},
                    {"x": "Omar", "y": 10},
                ],
            }
        ],
    )

    assert payload.chart_type == "bar"
    assert len(payload.series) == 1
    assert payload.series[0].name == "Minutes"
    assert payload.series[0].points[0].y == 20


def test_chart_payload_rejects_empty_series() -> None:
    """Verify that a chart without data series is rejected."""
    with pytest.raises(ValidationError) as exc_info:
        ChartPayload(
            chart_type="bar",
            x_label="Participant",
            y_label="Speaking time",
            series=[],
        )

    assert "series" in str(exc_info.value)


def test_chart_payload_rejects_empty_points() -> None:
    """Verify that a chart series without points is rejected."""
    with pytest.raises(ValidationError) as exc_info:
        ChartPayload(
            chart_type="bar",
            x_label="Participant",
            y_label="Speaking time",
            series=[
                {
                    "name": "Minutes",
                    "points": [],
                }
            ],
        )

    assert "points" in str(exc_info.value)


def test_chart_payload_rejects_negative_value() -> None:
    """Verify that a negative chart value is rejected."""
    with pytest.raises(ValidationError) as exc_info:
        ChartPayload(
            chart_type="bar",
            x_label="Participant",
            y_label="Speaking time",
            series=[
                {
                    "name": "Minutes",
                    "points": [
                        {
                            "x": "Sara",
                            "y": -1,
                        }
                    ],
                }
            ],
        )

    assert "negative" in str(exc_info.value).lower()


def test_chart_payload_rejects_nan_value() -> None:
    """Verify that a NaN chart value is rejected."""
    with pytest.raises(ValidationError) as exc_info:
        ChartPayload(
            chart_type="line",
            x_label="Meeting",
            y_label="Score",
            series=[
                {
                    "name": "Trend",
                    "points": [
                        {
                            "x": "Meeting 1",
                            "y": math.nan,
                        }
                    ],
                }
            ],
        )

    assert "finite" in str(exc_info.value).lower()


def test_table_payload_accepts_matching_rows() -> None:
    """Verify that rows matching the column count pass validation."""
    payload = TablePayload(
        columns=["Task", "Owner", "Deadline"],
        rows=[
            ["Prepare report", "Sara", "Monday"],
            ["Review budget", "Omar", "Wednesday"],
        ],
    )

    assert len(payload.columns) == 3
    assert len(payload.rows) == 2


def test_table_payload_rejects_mismatched_row_length() -> None:
    """Verify that rows with the wrong number of cells are rejected."""
    with pytest.raises(ValidationError) as exc_info:
        TablePayload(
            columns=["Task", "Owner", "Deadline"],
            rows=[
                ["Prepare report", "Sara"],
            ],
        )

    error_message = str(exc_info.value)

    assert "row 0" in error_message
    assert "expected 3" in error_message


def test_metric_payload_accepts_valid_data() -> None:
    """Verify that a valid metric payload passes validation."""
    payload = MetricPayload(
        value=42,
        unit="%",
        label="Speaking time",
        delta=8,
        delta_direction="up",
    )

    assert payload.value == 42
    assert payload.unit == "%"
    assert payload.delta == 8
    assert payload.delta_direction == "up"


def test_timeline_payload_accepts_valid_events() -> None:
    """Verify that valid timeline events pass validation."""
    payload = TimelinePayload(
        events=[
            {
                "time_hint": "10:05",
                "label": "Budget review",
                "description": "The team reviewed the Q3 budget.",
            }
        ]
    )

    assert len(payload.events) == 1
    assert payload.events[0].time_hint == "10:05"
    assert payload.events[0].label == "Budget review"


def test_hierarchy_payload_accepts_five_levels() -> None:
    """Verify that a hierarchy with five levels passes validation."""
    root = {
        "label": "Level 1",
        "children": [
            {
                "label": "Level 2",
                "children": [
                    {
                        "label": "Level 3",
                        "children": [
                            {
                                "label": "Level 4",
                                "children": [
                                    {
                                        "label": "Level 5",
                                        "children": [],
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        ],
    }

    payload = HierarchyPayload(root=root)

    assert payload.root.label == "Level 1"


def test_hierarchy_payload_rejects_more_than_five_levels() -> None:
    """Verify that a hierarchy deeper than five levels is rejected."""
    root = {
        "label": "Level 1",
        "children": [
            {
                "label": "Level 2",
                "children": [
                    {
                        "label": "Level 3",
                        "children": [
                            {
                                "label": "Level 4",
                                "children": [
                                    {
                                        "label": "Level 5",
                                        "children": [
                                            {
                                                "label": "Level 6",
                                                "children": [],
                                            }
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        ],
    }

    with pytest.raises(ValidationError) as exc_info:
        HierarchyPayload(root=root)

    assert "depth" in str(exc_info.value).lower()
    assert "5" in str(exc_info.value)


def test_text_payload_accepts_markdown() -> None:
    """Verify that valid markdown passes text payload validation."""
    payload = TextPayload(markdown="## Meeting summary")

    assert payload.markdown == "## Meeting summary"
