/**
 * MessageBubble.tsx — one message; assistant bubbles render answer + blocks + citations.
 *
 * Purpose: chat UI building block (plan.md §2.5 chat contract). Build against
 * src/mocks/mock_chat_response.json before wiring the live endpoint.
 *
 * Exports: 1. MessageBubble — the component.
 *
 * Consumes:
 * - VizRenderer
 * - CitationChip
 * - ChatResponse
 *
 * Owner: OMARSALMAN1510
 */

import { VizRenderer } from "../viz/VizRenderer";
import { CitationChip } from "./CitationChip";
import type { Block, CitationWithExcerpt } from "../../api/types";

interface MessageBubbleProps {
  role: "user" | "assistant";
  text: string;
  blocks?: Block[];
  citations?: CitationWithExcerpt[];
}

export function MessageBubble({
  role,
  text,
  blocks = [],
  citations = [],
}: MessageBubbleProps) {
  const isAssistant = role === "assistant";

  return (
    <div
      style={{
        display: "flex",
        justifyContent: isAssistant ? "flex-start" : "flex-end",
        marginBottom: 24,
      }}
    >
      <div
        style={{
          maxWidth: "80%",
          padding: 18,
          borderRadius: 14,
          background: isAssistant ? "#ffffff" : "#2563eb",
          color: isAssistant ? "#111827" : "#ffffff",
          boxShadow: "0 2px 8px rgba(0,0,0,.08)",
        }}
      >
        <p
          style={{
            margin: 0,
            whiteSpace: "pre-wrap",
            lineHeight: 1.6,
          }}
        >
          {text}
        </p>

        {isAssistant && blocks.length > 0 && (
          <div
            style={{
              marginTop: 20,
              display: "grid",
              gap: 20,
            }}
          >
            {blocks.map((block, index) => (
              <VizRenderer
                key={`${block.type}-${index}`}
                block={block}
              />
            ))}
          </div>
        )}

        {isAssistant && citations.length > 0 && (
          <div
            style={{
              marginTop: 18,
            }}
          >
            {citations.map((citation, index) => (
              <CitationChip
                key={`${citation.meeting_id}-${citation.chunk_id}-${index}`}
                citation={citation}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default MessageBubble;