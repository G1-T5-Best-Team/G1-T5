/**
 * ChatPage.tsx — hosts ChatWindow; full-history Q&A with cited answers.
 *
 * Purpose: one of the two app tabs (plan.md §1).
 *
 * Exports:
 * 1. ChatPage — the page component.
 *
 * Consumes:
 * - ChatWindow
 *
 * Owner: OMARSALMAN1510
 */

import { ChatWindow } from "../components/chat/ChatWindow";

export function ChatPage() {
  return (
    <main
      style={{
        maxWidth: "1200px",
        margin: "0 auto",
        padding: "24px",
      }}
    >
      <ChatWindow />
    </main>
  );
}

export default ChatPage;