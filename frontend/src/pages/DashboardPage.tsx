/**
 * DashboardPage.tsx — fetches a meeting's dashboard and renders blocks[] through VizRenderer in a responsive grid; polls while status=processing.
 *
 * Purpose: one of the two app tabs (plan.md §1).
 *
 * Exports: 1. DashboardPage — the page component.
 *
 * Consumes:
 * - src/api/client.ts
 * - src/components/viz/VizRenderer
 *
 * Owner: OMARSALMAN1510
 */

import { useEffect, useState } from "react";

import { getDashboard } from "../api/client";
import type { Block } from "../api/types";
import { VizRenderer } from "../components/viz/VizRenderer";

const DEFAULT_MEETING_ID = 1;
const POLL_INTERVAL = 3000;

export function DashboardPage() {
  const [blocks, setBlocks] = useState<Block[]>([]);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let timer: number | undefined;

    async function loadDashboard() {
      try {
        const dashboard = await getDashboard(DEFAULT_MEETING_ID);

        setBlocks(dashboard.blocks);
        setProcessing(false);
        setError("");
      } catch (err) {
        console.error(err);

        // Temporary until backend exposes "status"
        setProcessing(true);

        timer = window.setTimeout(loadDashboard, POLL_INTERVAL);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();

    return () => {
      if (timer) {
        clearTimeout(timer);
      }
    };
  }, []);

  if (loading) {
    return (
      <div style={{ padding: 32 }}>
        <h2>Loading dashboard...</h2>
      </div>
    );
  }

  if (processing) {
    return (
      <div style={{ padding: 32 }}>
        <h2>Analyzing meeting...</h2>
        <p>Please wait while the meeting is being processed.</p>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: 32 }}>
        <h2>{error}</h2>
      </div>
    );
  }

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(360px, 1fr))",
        gap: "24px",
        alignItems: "start",
      }}
    >
      {blocks.map((block, index) => (
        <VizRenderer
          key={`${block.type}-${index}`}
          block={block}
        />
      ))}
    </div>
  );
}

export default DashboardPage;