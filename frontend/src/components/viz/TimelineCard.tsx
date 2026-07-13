/**
 * TimelineCard.tsx — vertical ordered list of timeline events.
 *
 * Owner: OMARSALMAN1510
 */

import type { Block, TimelinePayload } from "../../api/types";

interface TimelineCardProps {
  block: Block;
}

export function TimelineCard({ block }: TimelineCardProps) {
  const payload = block.payload as TimelinePayload;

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

      <ol
        style={{
          marginTop: 20,
          paddingLeft: 24,
        }}
      >
        {payload.events.map((event, index) => (
          <li
            key={index}
            style={{
              marginBottom: 24,
            }}
          >
            <strong>{event.time_hint}</strong>

            <h4
              style={{
                margin: "6px 0",
              }}
            >
              {event.label}
            </h4>

            <p>{event.description}</p>
          </li>
        ))}
      </ol>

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

export default TimelineCard;