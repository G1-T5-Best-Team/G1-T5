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
    3. ChartPayload        — chart_type, x_label, y_label, series[].
    4. TablePayload        — columns, rows.
    5. MetricPayload       — value, unit, label, delta, delta_direction.
    6. TimelinePayload     — events[].
    7. HierarchyPayload    — root node (recursive).
    8. TextPayload         — markdown string.
    9. BlockType           — literal enum of the six types.
    10. Payload            — Union of all six payload types.

Consumes:  raw dicts from LLM tool calls, HTTP JSON bodies
Produces:  validated Pydantic models
Used by:   tools/registry.py, tools/builders.py, api routes, tests,
           frontend (via JSON serialization)
Depends on: pydantic

Owners: envelope HyperPacket (frozen) · payloads HyperPacket/RahafALmanaseer
(frozen — PR + team approval to change shapes)
"""

from typing import Any, Literal, Union

from pydantic import BaseModel, Field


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
    series: list[dict[str, Any]] = Field(
        ...,
        description="Each: {name: str, points: [{x: number|str, y: number}, ...]}"
    )


class TablePayload(BaseModel):
    """Data for a table.

    Attributes:
        columns: Column headers (list of strings).
        rows: List of rows; each row is a list of cell values.
    """

    columns: list[str]
    rows: list[list[Any]]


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


class TimelinePayload(BaseModel):
    """Data for a timeline (sequence of events).

    Attributes:
        events: List of timeline events, each with time_hint, label, description.
    """

    events: list[dict[str, str]] = Field(
        ...,
        description="Each: {time_hint: str, label: str, description: str}"
    )


class HierarchyNode(BaseModel):
    """A recursive node in a hierarchy (team structure, topic tree, etc.).

    Attributes:
        label: Node label (name, topic, etc.).
        children: Optional list of child nodes (recursive).
    """

    label: str
    children: list["HierarchyNode"] = []


HierarchyNode.model_rebuild()  # Enable recursive forward refs


class HierarchyPayload(BaseModel):
    """Data for a hierarchy/tree visualization.

    Attributes:
        root: The root node of the hierarchy (recursive children).
    """

    root: HierarchyNode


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
    citations: list[Citation] = []
