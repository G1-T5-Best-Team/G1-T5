/**
 * ChatWindow.tsx — the conversation surface; keeps session_id across turns.
 *
 * Purpose: chat UI building block (plan.md §2.5 chat contract). Build against
 * src/mocks/mock_chat_response.json before wiring the live endpoint.
 *
 * Exports: 1. ChatWindow — the component.
 *
 * Consumes:
 * - sendChat()
 * - MessageBubble
 *
 * Owner: OMARSALMAN1510
 */

import { useState } from "react";

import { sendChat } from "../../api/client";
import { MessageBubble } from "./MessageBubble";
import type { Block, CitationWithExcerpt } from "../../api/types";

interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  text: string;
  blocks?: Block[];
  citations?: CitationWithExcerpt[];
}

export function ChatWindow() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSend() {
    const text = input.trim();

    if (!text || loading) return;

    const userMessage: ChatMessage = {
      id: Date.now(),
      role: "user",
      text,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const response = await sendChat({
        session_id: sessionId,
        message: text,
      });

      setSessionId(response.session_id);

      const assistantMessage: ChatMessage = {
        id: Date.now() + 1,
        role: "assistant",
        text: response.answer,
        blocks: response.blocks,
        citations: response.citations,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error(error);

      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          role: "assistant",
          text: "Sorry, something went wrong while generating the answer.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Enter") {
      handleSend();
    }
  }

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "100%",
        gap: 20,
      }}
    >
      <div
        style={{
          flex: 1,
          overflowY: "auto",
          padding: 20,
          border: "1px solid #e5e7eb",
          borderRadius: 12,
          background: "#f9fafb",
          minHeight: 500,
        }}
      >
        {messages.length === 0 && (
          <p style={{ color: "#6b7280" }}>
            Start a conversation about your meetings.
          </p>
        )}

        {messages.map((message) => (
          <MessageBubble
            key={message.id}
            role={message.role}
            text={message.text}
            blocks={message.blocks}
            citations={message.citations}
          />
        ))}

        {loading && (
          <div
            style={{
              padding: 16,
              color: "#6b7280",
              fontStyle: "italic",
            }}
          >
            🤖 The local AI is analyzing your meetings...
          </div>
        )}
      </div>

      <div
        style={{
          display: "flex",
          gap: 12,
        }}
      >
        <input
          type="text"
          placeholder="Ask a question..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          style={{
            flex: 1,
            padding: 14,
            borderRadius: 10,
            border: "1px solid #d1d5db",
            fontSize: 16,
          }}
        />

        <button
          onClick={handleSend}
          disabled={loading}
          style={{
            padding: "0 24px",
            border: "none",
            borderRadius: 10,
            background: "#2563eb",
            color: "#fff",
            cursor: "pointer",
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
}

export default ChatWindow;