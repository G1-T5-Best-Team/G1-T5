/**
 * App.tsx
 *
 * Purpose:
 * 1. Provides the application's root shell.
 * 2. Displays a top bar with the application title and a meeting selector.
 * 3. Configures routing between Dashboard and Chat pages.
 * 4. Owns the selected-meeting state shared across the top-bar selector,
 *    MeetingList, and DashboardPage.
 *
 * Exports:
 * 1. App - Root application component.
 *
 * Owner: OMARSALMAN1510
 */

import { useEffect, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { DashboardPage } from "./pages/DashboardPage";
import { ChatPage } from "./pages/ChatPage";
import type { MeetingSummary } from "./api/types";
import "./App.css";

/**
 * Root application shell.
 *
 * @returns Application layout.
 */
function App() {
  const [meetings, setMeetings] = useState<MeetingSummary[]>([]);
  const [selectedMeetingId, setSelectedMeetingId] = useState<number | null>(null);

  useEffect(() => {
    fetch("/api/meetings")
      .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
      .then((data: MeetingSummary[]) => setMeetings(data))
      .catch(() => setMeetings([]));
  }, []);

  return (
    <BrowserRouter>
      <div className="app">
        <header className="top-bar">
          <div className="brand">
            <div className="brand-icon">🧠</div>

            <div className="brand-info">
              <h1>Meeting Intelligence</h1>
              <p>AI Meeting Analytics Platform</p>
            </div>
          </div>

          <div className="top-actions">
            <select
              className="meeting-selector"
              value={selectedMeetingId ?? ""}
              onChange={(e) =>
                setSelectedMeetingId(
                  e.target.value ? Number(e.target.value) : null
                )
              }
              aria-label="Meeting Selector"
            >
              <option value="" disabled>
                Select Meeting
              </option>

              {meetings.length === 0 && (
                <option value="" disabled>
                  No meetings available
                </option>
              )}

              {meetings.map((meeting) => (
                <option key={meeting.meeting_id} value={meeting.meeting_id}>
                  {meeting.title}
                </option>
              ))}
            </select>
          </div>
        </header>

        <nav className="navigation">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >
            📊 Dashboard
          </NavLink>

          <NavLink
            to="/chat"
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >
            💬 Chat
          </NavLink>
        </nav>

        <main className="page-content">
          <Routes>
            <Route
              path="/"
              element={
                <DashboardPage
                  selectedMeetingId={selectedMeetingId}
                  onSelectMeeting={setSelectedMeetingId}
                />
              }
            />
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;