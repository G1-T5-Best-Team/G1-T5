/**
 * VizRenderer.tsx — switches on block.type and renders the matching card; unknown type → graceful fallback, never crash.
 *
 * Purpose: one of the six visualization cards driven by the block envelope
 * (plan.md §2.3–2.4). Build against src/mocks/mock_dashboard.json first; every
 * card also renders the block's narration text and CitationChips when present.
 *
 * Exports: 1. VizRenderer — the card component.
 * Consumes: a Block from src/api/types.ts. Renders: one dashboard/chat card.
 * Owner: OMARSALMAN1510
 */

import type { Block } from "../../api/types";

import { ChartCard } from "./ChartCard";
import { TableCard } from "./TableCard";
import { MetricCard } from "./MetricCard";
import { TimelineCard } from "./TimelineCard";
import { HierarchyCard } from "./HierarchyCard";
import { TextCard } from "./TextCard";

interface VizRendererProps {
  block: Block;
}

export function VizRenderer({ block }: VizRendererProps) {
  switch (block.type) {
    case "chart":
      return <ChartCard block={block} />;

    case "table":
      return <TableCard block={block} />;

    case "metric":
      return <MetricCard block={block} />;

    case "timeline":
      return <TimelineCard block={block} />;

    case "hierarchy":
      return <HierarchyCard block={block} />;

    case "text":
      return <TextCard block={block} />;

    default:
      return (
        <div
          style={{
            border: "1px solid #ddd",
            borderRadius: 12,
            padding: 20,
            background: "#fff",
          }}
        >
          <h3>{block.title}</h3>

          <p>
            <strong>Unsupported block type:</strong> {block.type}
          </p>

          <pre>{JSON.stringify(block, null, 2)}</pre>
        </div>
      );
  }
}

export default VizRenderer;