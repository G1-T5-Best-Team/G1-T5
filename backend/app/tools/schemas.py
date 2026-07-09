"""
schemas.py — the block envelope (frozen contract) + per-type payload models.

Purpose:
    THE core contract (plan.md §2.3): every dashboard card and chat visual is
    one Block. The envelope is HyperPacket's; the six payload models are
    RahafALmanaseer's (plan.md §2.4) and must stay in lockstep with
    frontend/src/api/types.ts.
    Envelope lands in the "contracts as code" bootstrap step; payload
    validators are Rahaf's task A.

Public interface:
    1. Block           — envelope: type, title, payload, narration, citations.
    2. ChartPayload    — chart_type, x_label, y_label, series[].points[] (Rahaf).
    3. TablePayload    — columns, rows (Rahaf).
    4. MetricPayload   — value, unit, label, delta, delta_direction (Rahaf).
    5. TimelinePayload — events[] (Rahaf).
    6. HierarchyPayload— recursive root node (Rahaf).
    7. TextPayload     — markdown (Rahaf).

Consumes:  raw dicts from LLM tool calls
Produces:  validated pydantic models
Used by:   tools/registry.py, tools/builders.py, api routes, tests
Depends on: pydantic

Owners: envelope HyperPacket · payloads RahafALmanaseer (frozen — PR + approval to change)
"""
