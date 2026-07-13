/**
 * MeetingList.tsx — lists meetings from GET /api/meetings.
 *
 * Purpose:
 * Fetches the list of uploaded meetings and lets the user select one.
 * Selecting a meeting is reported to the parent via onSelectMeeting so it
 * can drive the Dashboard tab.
 *
 * Exports: 1. MeetingList — the component.
 * Owner: OMARSALMAN1510
 */

import { useEffect, useState, useCallback } from "react";
import type { MeetingSummary } from "../../api/types";

interface MeetingListProps {
  selectedMeetingId?: number | null;
  onSelectMeeting?: (meetingId: number) => void;
  /** Bump this value to force a refetch (e.g. after a new upload). */
  refreshKey?: number;
}

type ListState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; meetings: MeetingSummary[] };

export function MeetingList({
  selectedMeetingId,
  onSelectMeeting,
  refreshKey,
}: MeetingListProps) {
  const [state, setState] = useState<ListState>({ status: "loading" });

  const fetchMeetings = useCallback(() => {
    setState({ status: "loading" });

    fetch("/api/meetings")
      .then((res) => {
        if (!res.ok) throw new Error(`Failed to load meetings (${res.status}).`);
        return res.json();
      })
      .then((data: MeetingSummary[]) => {
        setState({ status: "ready", meetings: data });
      })
      .catch((err: Error) => {
        setState({ status: "error", message: err.message });
      });
  }, []);

  useEffect(() => {
    fetchMeetings();
  }, [fetchMeetings, refreshKey]);

  if (state.status === "loading") {
    return <p style={{ color: "#6b7280" }}>Loading meetings…</p>;
  }

  if (state.status === "error") {
    return (
      <div>
        <p style={{ color: "#dc2626" }}>⚠️ {state.message}</p>
        <button onClick={fetchMeetings}>Retry</button>
      </div>
    );
  }

  if (state.meetings.length === 0) {
    return <p style={{ color: "#6b7280" }}>No meetings uploaded yet.</p>;
  }

  return (
    <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
      {state.meetings.map((meeting) => {
        const isSelected = meeting.meeting_id === selectedMeetingId;

        return (
          <li key={meeting.meeting_id} style={{ marginBottom: 8 }}>
            <button
              onClick={() => onSelectMeeting?.(meeting.meeting_id)}
              style={{
                width: "100%",
                textAlign: "left",
                padding: "12px 16px",
                borderRadius: 10,
                border: `1px solid ${isSelected ? "#2563eb" : "#e5e7eb"}`,
                background: isSelected ? "#eff6ff" : "#fff",
                cursor: "pointer",
              }}
            >
              <div style={{ fontWeight: 600 }}>{meeting.title}</div>

              <div style={{ fontSize: 12, color: "#6b7280", marginTop: 4 }}>
                {new Date(meeting.uploaded_at).toLocaleString()} •{" "}
                {meeting.num_chunks} chunks
              </div>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

export default MeetingList;