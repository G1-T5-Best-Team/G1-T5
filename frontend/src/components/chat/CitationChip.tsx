/**
 * CitationChip.tsx — small chip showing the cited meeting; click → excerpt.
 *
 * Purpose: chat UI building block (plan.md §2.5 chat contract). Build against
 * src/mocks/mock_chat_response.json before wiring the live endpoint.
 *
 * Exports: 1. CitationChip — the component.
 *
 * Consumes:
 * CitationWithExcerpt from src/api/types.ts
 *
 * Owner: OMARSALMAN1510
 */

import { useState } from "react";
import type { CitationWithExcerpt } from "../../api/types";

interface CitationChipProps {
  citation: CitationWithExcerpt;
}

export function CitationChip({ citation }: CitationChipProps) {
  const [open, setOpen] = useState(false);

  return (
    <div style={{ display: "inline-block", marginRight: 8, marginBottom: 8 }}>
      <button
        onClick={() => setOpen((prev) => !prev)}
        style={{
          border: "1px solid #d1d5db",
          borderRadius: 16,
          background: "#f3f4f6",
          padding: "6px 12px",
          cursor: "pointer",
          fontSize: 13,
        }}
      >
        Meeting #{citation.meeting_id} · Chunk {citation.chunk_id}
      </button>

      {open && (
        <div
          style={{
            marginTop: 8,
            padding: 12,
            borderRadius: 8,
            background: "#ffffff",
            border: "1px solid #e5e7eb",
            maxWidth: 420,
            fontSize: 14,
            lineHeight: 1.5,
            boxShadow: "0 2px 8px rgba(0,0,0,.08)",
          }}
        >
          {citation.excerpt}
        </div>
      )}
    </div>
  );
}

export default CitationChip;