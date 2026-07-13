/**
 * DashboardPage.tsx
 *
 * Purpose:
 * Hosts the meeting upload/selection sidebar (UploadDropzone + MeetingList)
 * and renders the visualization cards for the currently selected meeting
 * in a responsive grid. While the meeting is still being analyzed, shows
 * "analyzing meeting…" and polls every few seconds until ready.
 *
 * ASSUMPTION (unconfirmed by backend contract — types.ts's DashboardResponse
 * has no `status` field): this treats an HTTP 202 response from the
 * dashboard endpoint as "still processing", and a 200 response as "ready".
 * If HyperPacket confirms the backend signals this differently (e.g. a
 * `status` field in the JSON body), update `fetchDashboard` below —
 * everything else (polling, cleanup, rendering) stays the same.
 *
 * Exports: 1. DashboardPage — the page component.
 * Owner: OMARSALMAN1510
 */

import { useState, useEffect, useRef } from "react";
import { UploadDropzone } from "../components/upload/UploadDropzone";
import { MeetingList } from "../components/upload/MeetingList";
import { VizRenderer } from "../components/viz/VizRenderer";
import type { Block, DashboardResponse, UploadResponse } from "../api/types";

interface DashboardPageProps {
  selectedMeetingId: number | null;
  onSelectMeeting: (meetingId: number) => void;
}

type DashboardStatus = "idle" | "processing" | "ready" | "error";

const POLL_INTERVAL_MS = 4000;

export function DashboardPage({
  selectedMeetingId,
  onSelectMeeting,
}: DashboardPageProps) {
  const [refreshKey, setRefreshKey] = useState(0);
  const [blocks, setBlocks] = useState<Block[]>([]);
  const [status, setStatus] = useState<DashboardStatus>("idle");
  const [loadError, setLoadError] = useState<string | null>(null);

  const pollTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const handleUploadSuccess = (response: UploadResponse) => {
    setRefreshKey((k) => k + 1);
    onSelectMeeting(response.meeting_id);
  };

  useEffect(() => {
    // Clear any pending poll left over from a previous meeting selection.
    if (pollTimerRef.current) {
      clearTimeout(pollTimerRef.current);
      pollTimerRef.current = null;
    }

    if (selectedMeetingId == null) {
      setBlocks([]);
      setStatus("idle");
      setLoadError(null);
      return;
    }

    let cancelled = false;

    const fetchDashboard = () => {
      fetch(`/api/meetings/${selectedMeetingId}/dashboard`)
        .then((res) => {
          if (cancelled) return null;

          // ASSUMPTION: 202 = still analyzing, not ready yet.
          if (res.status === 202) {
            return { processing: true as const };
          }

          if (!res.ok) {
            throw new Error(`Failed to load dashboard (${res.status}).`);
          }

          return res.json().then((data: DashboardResponse) => ({
            processing: false as const,
            data,
          }));
        })
        .then((result) => {
          if (cancelled || result == null) return;

          setLoadError(null);

          if (result.processing) {
            setStatus("processing");
            pollTimerRef.current = setTimeout(fetchDashboard, POLL_INTERVAL_MS);
            return;
          }

          setStatus("ready");
          setBlocks(result.data.blocks ?? []);
        })
        .catch((err: Error) => {
          if (cancelled) return;
          setStatus("error");
          setLoadError(err.message);
        });
    };

    setStatus("processing");
    fetchDashboard();

    return () => {
      cancelled = true;
      if (pollTimerRef.current) {
        clearTimeout(pollTimerRef.current);
      }
    };
  }, [selectedMeetingId]);

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "300px 1fr",
        gap: 24,
        alignItems: "start",
      }}
    >
      <aside>
        <UploadDropzone onUploadSuccess={handleUploadSuccess} />

        <div style={{ marginTop: 24 }}>
          <h3 style={{ marginBottom: 12 }}>Meetings</h3>

          <MeetingList
            selectedMeetingId={selectedMeetingId}
            onSelectMeeting={onSelectMeeting}
            refreshKey={refreshKey}
          />
        </div>
      </aside>

      <section>
        {selectedMeetingId == null && (
          <p style={{ color: "#6b7280" }}>
            Select or upload a meeting to see its dashboard.
          </p>
        )}

        {status === "processing" && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 10,
              padding: 24,
              background: "#fff",
              border: "1px solid #e5e7eb",
              borderRadius: 14,
            }}
          >
            <span className="spinner" aria-hidden="true" />
            <p style={{ color: "#374151", margin: 0 }}>
              🧠 Analyzing meeting…
            </p>
          </div>
        )}

        {status === "error" && loadError && (
          <p style={{ color: "#dc2626" }}>⚠️ {loadError}</p>
        )}

        {status === "ready" && blocks.length === 0 && (
          <p style={{ color: "#6b7280" }}>
            No visualizations available for this meeting yet.
          </p>
        )}

        {status === "ready" && blocks.length > 0 && (
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))",
              gap: 24,
            }}
          >
            {blocks.map((block, index) => (
              <VizRenderer key={index} block={block} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default DashboardPage;