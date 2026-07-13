/**
 * MetricCard.tsx — big value + label + optional up/down/flat delta arrow.
 *
 * Purpose: one of the six visualization cards driven by the block envelope
 * (plan.md §2.3–2.4). Build against src/mocks/mock_dashboard.json first; every
 * card also renders the block's narration text and CitationChips when present.
 *
 * Exports: 1. MetricCard — the card component.
 * Consumes: a Block from src/api/types.ts. Renders: one dashboard/chat card.
 * Owner: OMARSALMAN1510
 */

import type { Block, MetricPayload } from "../../api/types";

interface MetricCardProps {
  block: Block;
}

export function MetricCard({ block }: MetricCardProps) {
  const payload = block.payload as MetricPayload;

  const arrow =
    payload.delta_direction === "up"
      ? "▲"
      : payload.delta_direction === "down"
      ? "▼"
      : "➜";

  const color =
    payload.delta_direction === "up"
      ? "#16a34a"
      : payload.delta_direction === "down"
      ? "#dc2626"
      : "#6b7280";

  return (
    <div
      style={{
        background: "#fff",
        borderRadius: 14,
        padding: 24,
        border: "1px solid #e5e7eb",
        boxShadow: "0 2px 10px rgba(0,0,0,.05)",
      }}
    >
      <h2>{block.title}</h2>

      <h1
        style={{
          fontSize: "3rem",
          margin: "20px 0 8px",
        }}
      >
        {payload.value}
        {payload.unit ?? ""}
      </h1>

      <h3>{payload.label}</h3>

      {payload.delta != null && (
        <p
          style={{
            color,
            fontWeight: 600,
          }}
        >
          {arrow} {payload.delta}%
        </p>
      )}

      <hr />

      <p>{block.narration}</p>

      {block.citations.length > 0 && (
        <div
          style={{
            display: "flex",
            gap: 8,
            flexWrap: "wrap",
            marginTop: 16,
          }}
        >
          {block.citations.map((citation) => (
            <span
              key={`${citation.meeting_id}-${citation.chunk_id}`}
              style={{
                background: "#dbeafe",
                color: "#1d4ed8",
                padding: "4px 10px",
                borderRadius: 999,
                fontSize: 12,
              }}
            >
              Meeting {citation.meeting_id} • Chunk {citation.chunk_id}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default MetricCard;