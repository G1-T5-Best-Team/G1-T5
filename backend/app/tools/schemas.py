
"""
schemas.py — the block envelope (frozen contract) + per-type payload models.

Purpose:
    THE core contract (plan.md §2.3): every dashboard card and chat visual is
    one Block JSON object with a type, title, payload, narration, and citations.
    The envelope structure is frozen by HyperPacket; the six payload models are
    defined here for Agent 1's tool calling. All must stay in lockstep with
    frontend/src/api/types.ts.

Public interface:
    1. Citation            — meeting_id + chunk_id reference.
    2. Block (envelope)    — type, title, payload, narration, citations.
    3. ChartPoint          — one validated x/y chart point.
    4. ChartSeries         — one named collection of chart points.
    5. ChartPayload        — chart_type, x_label, y_label, series[].
    6. TablePayload        — columns, rows.
    7. MetricPayload       — value, unit, label, delta, delta_direction.
    8. TimelineEvent       — time_hint, label, description.
    9. TimelinePayload     — events[].
    10. HierarchyNode      — recursive hierarchy node.
    11. HierarchyPayload   — root node (recursive).
    12. TextPayload        — markdown string.
    13. BlockType          — literal enum of the six types.
    14. Payload            — Union of all six payload types.

Consumes:  raw dicts from LLM tool calls, HTTP JSON bodies
Produces:  validated Pydantic models
Used by:   tools/registry.py, tools/builders.py, api routes, tests,
           frontend (via JSON serialization)
Depends on: pydantic

Owners: envelope HyperPacket (frozen) · payloads HyperPacket/RahafALmanaseer
(frozen — PR + team approval to change shapes)
"""

import math
from typing import Any, Literal, Union

from pydantic import BaseModel, Field, field_validator, model_validator


MAX_HIERARCHY_DEPTH = 5


# ============================================================================
# Citation model
# ============================================================================


class Citation(BaseModel):
    """Reference to a source chunk within a meeting.

    Attributes:
        meeting_id: The meeting ID.
        chunk_id: The chunk ID within that meeting.
    """

    meeting_id: int
    chunk_id: int


# ============================================================================
# Payload models (six types)
# ============================================================================


class ChartPoint(BaseModel):
    """One data point in a chart series.

    Attributes:
        x: Category, label, timestamp, or numeric x-axis value.
        y: Finite and non-negative numeric y-axis value.
    """

    x: Union[str, int, float]
    y: Union[int, float]

    @field_validator("y")
    @classmethod
    def validate_y_value(cls, value: int | float) -> int | float:
        """Validate that the chart value is finite and non-negative.

        Args:
            value: The numeric y-axis value produced by Agent 1.

        Returns:
            The validated numeric value.

        Raises:
            ValueError: If the value is negative, NaN, or infinite.
        """
        numeric_value = float(value)

        if not math.isfinite(numeric_value):
            raise ValueError("y must be a finite number")

        if numeric_value < 0:
            raise ValueError("y must not be negative")

        return value


class ChartSeries(BaseModel):
    """A named collection of chart data points.

    Attributes:
        name: Human-readable name of the data series.
        points: One or more validated chart data points.
    """

    name: str
    points: list[ChartPoint] = Field(min_length=1)


class ChartPayload(BaseModel):
    """Data for a chart visualization.

    Attributes:
        chart_type: "bar", "line", "pie", or "scatter".
        x_label: Label for the x-axis (or category axis for pie).
        y_label: Label for the y-axis (or "percentage" for pie).
        series: List of named data series. Each series has a name and
            a list of points {x, y}.
    """

    chart_type: Literal["bar", "line", "pie", "scatter"]
    x_label: str
    y_label: str
    series: list[ChartSeries] = Field(min_length=1)


class TablePayload(BaseModel):
    """Data for a table.

    Attributes:
        columns: Column headers (list of strings).
        rows: List of rows; each row is a list of cell values.
    """

    columns: list[str]
    rows: list[list[Any]]

    @model_validator(mode="after")
    def validate_row_lengths(self) -> "TablePayload":
        """Ensure every row has the same number of cells as the columns.

        Returns:
            The validated table payload.

        Raises:
            ValueError: If a row length does not match the column count.
        """
        expected_length = len(self.columns)

        for row_index, row in enumerate(self.rows):
            if len(row) != expected_length:
                raise ValueError(
                    f"row {row_index} has {len(row)} cells; "
                    f"expected {expected_length}"
                )

        return self


class MetricPayload(BaseModel):
    """Data for a metric card (single headline number).

    Attributes:
        value: The metric value (string or number).
        unit: Optional unit label (e.g. "%", "minutes", None).
        label: Human-readable metric name (e.g. "Speaking time").
        delta: Optional change from a baseline (number, can be negative).
        delta_direction: Direction of "good" — "up", "down", or "flat".
    """

    value: Union[str, int, float]
    unit: Union[str, None] = None
    label: str
    delta: Union[int, float, None] = None
    delta_direction: Union[Literal["up", "down", "flat"], None] = None


class TimelineEvent(BaseModel):
    """One event in a meeting timeline.

    Attributes:
        time_hint: Approximate or exact event time.
        label: Short event label.
        description: Optional human-readable event description. The LLM often
            omits it, and the frontend renders it only when present.
    """

    time_hint: str
    label: str
    description: str = ""


class TimelinePayload(BaseModel):
    """Data for a timeline (sequence of events).

    Attributes:
        events: List of timeline events, each with time_hint, label, description.
    """

    events: list[TimelineEvent]


class HierarchyNode(BaseModel):
    """A recursive node in a hierarchy (team structure, topic tree, etc.).

    Attributes:
        label: Node label (name, topic, etc.).
        children: Optional list of child nodes (recursive).
    """

    label: str
    children: list["HierarchyNode"] = Field(default_factory=list)


HierarchyNode.model_rebuild()  # Enable recursive forward refs


class HierarchyPayload(BaseModel):
    """Data for a hierarchy/tree visualization.

    Attributes:
        root: The root node of the hierarchy (recursive children).
    """

    root: HierarchyNode

    @model_validator(mode="after")
    def validate_hierarchy_depth(self) -> "HierarchyPayload":
        """Ensure the hierarchy does not exceed the maximum allowed depth.

        Returns:
            The validated hierarchy payload.

        Raises:
            ValueError: If the hierarchy contains more than five levels.
        """
        hierarchy_depth = self._calculate_depth(self.root)

        if hierarchy_depth > MAX_HIERARCHY_DEPTH:
            raise ValueError(
                f"hierarchy depth must not exceed {MAX_HIERARCHY_DEPTH}"
            )

        return self

    @staticmethod
    def _calculate_depth(node: HierarchyNode) -> int:
        """Calculate the maximum depth of a hierarchy branch.

        Args:
            node: The root node of the current hierarchy branch.

        Returns:
            The maximum depth, including the current node.
        """
        if not node.children:
            return 1

        return 1 + max(
            HierarchyPayload._calculate_depth(child)
            for child in node.children
        )


class TextPayload(BaseModel):
    """Data for a text block.

    Attributes:
        markdown: The content in markdown format.
    """

    markdown: str


# ============================================================================
# Block envelope (frozen contract)
# ============================================================================


BlockType = Literal["chart", "table", "metric", "timeline", "hierarchy", "text"]

Payload = Union[
    ChartPayload,
    TablePayload,
    MetricPayload,
    TimelinePayload,
    HierarchyPayload,
    TextPayload,
]


class Block(BaseModel):
    """THE visualization block envelope (frozen contract, plan.md §2.3).

    Every dashboard card and every chat visualization is one Block. Agent 1
    produces the type+payload; Agent 2 writes the narration. The shape never
    changes without a team-wide PR.

    Attributes:
        type: The visualization type.
        title: Short title for the visualization.
        payload: Type-specific data (chart, table, metric, timeline, hierarchy, text).
        narration: Human-written insight or answer text by Agent 2.
        citations: Sources (meeting + chunk references).
    """

    type: BlockType
    title: str
    payload: Payload
    narration: str
    citations: list[Citation] = Field(default_factory=list)

