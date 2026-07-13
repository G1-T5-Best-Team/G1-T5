/**
 * TextCard.tsx — renders markdown text payloads via react-markdown.
 *
 * Purpose: one of the six visualization cards driven by the block envelope
 * (plan.md §2.3–2.4).
 *
 * Owner: OMARSALMAN1510
 */

import ReactMarkdown from "react-markdown";
import type { Block, TextPayload } from "../../api/types";

interface TextCardProps {
  block: Block;
}

export function TextCard({ block }: TextCardProps) {
  const payload = block.payload as TextPayload;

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

      <div
        style={{
          marginTop: 20,
          lineHeight: 1.7,
        }}
      >
        <ReactMarkdown>{payload.markdown}</ReactMarkdown>
      </div>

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

export default TextCard;