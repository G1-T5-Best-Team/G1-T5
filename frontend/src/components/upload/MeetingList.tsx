/**
 * MeetingList.tsx — lists meetings from GET /api/meetings; selection drives the Dashboard tab.
 *
 * Purpose: upload/meeting-selection UI (plan.md §2.5 meetings contract).
 *
 * Exports: 1. MeetingList — the component.
 * Consumes: src/api/client.ts + types.ts.
 * Owner: OMARSALMAN1510
 */

import { useEffect, useState } from "react";

import { listMeetings } from "../../api/client";
import type { MeetingSummary } from "../../api/types";

interface MeetingListProps {
  selectedMeetingId?: number;
  onSelectMeeting?: (meetingId: number) => void;
}

export function MeetingList({
  selectedMeetingId,
  onSelectMeeting,
}: MeetingListProps) {
  const [meetings, setMeetings] = useState<MeetingSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadMeetings() {
      try {
        const data = await listMeetings();
        setMeetings(data);
      } catch (err) {
        console.error(err);
        setError("Failed to load meetings.");
      } finally {
        setLoading(false);
      }
    }

    loadMeetings();
  }, []);

  if (loading) {
    return <p>Loading meetings...</p>;
  }

  if (error) {
    return <p>{error}</p>;
  }

  if (meetings.length === 0) {
    return <p>No meetings found.</p>;
  }

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: 12,
      }}
    >
      <h3>Meetings</h3>

      {meetings.map((meeting) => (
        <button
          key={meeting.meeting_id}
          onClick={() => onSelectMeeting?.(meeting.meeting_id)}
          style={{
            textAlign: "left",
            padding: "14px 18px",
            borderRadius: 10,
            border:
              selectedMeetingId === meeting.meeting_id
                ? "2px solid #2563eb"
                : "1px solid #d1d5db",
            background:
              selectedMeetingId === meeting.meeting_id
                ? "#dbeafe"
                : "#ffffff",
            cursor: "pointer",
          }}
        >
          <strong>{meeting.title}</strong>

          <br />

          <small>
            {meeting.uploaded_at}
          </small>

          <br />

          <small>
            {meeting.num_chunks} chunks
          </small>
        </button>
      ))}
    </div>
  );
}

export default MeetingList;