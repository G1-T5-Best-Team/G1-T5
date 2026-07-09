/**
 * types.ts — TypeScript mirror of the backend block envelope + payload types.
 *
 * Purpose:
 *   THE frontend side of the frozen contract (plan.md §2.3–2.5). Every API
 *   response shape lives here; components never declare inline API shapes.
 *   This file is filled in the "contracts as code" bootstrap step and
 *   maintained by OMARSALMAN1510 in strict lockstep with
 *   backend/app/tools/schemas.py. Changing a type here requires a
 *   HyperPacket-approved PR (backend must change in parallel).
 *
 * Exports:
 *   1. Citation                — meeting_id + chunk_id reference.
 *   2. BlockType               — literal union of six types.
 *   3. ChartPayload            — chart_type, x_label, y_label, series[].
 *   4. TablePayload            — columns, rows.
 *   5. MetricPayload           — value, unit, label, delta, delta_direction.
 *   6. TimelinePayload         — events[].
 *   7. HierarchyNode           — recursive node structure.
 *   8. HierarchyPayload        — root node.
 *   9. TextPayload             — markdown string.
 *   10. Payload                — union of all six payload types.
 *   11. Block                  — the envelope (type, title, payload, narration, citations).
 *   12. API request/response types (meetings, chat, etc.).
 *
 * Used by:
 *   src/api/client.ts, every viz/chat/upload component, mocks, tests.
 *
 * Owner: OMARSALMAN1510 (frozen contract)
 */

// ============================================================================
// Citation
// ============================================================================

export interface Citation {
  meeting_id: number;
  chunk_id: number;
}

// ============================================================================
// Payload types (six variants)
// ============================================================================

export type BlockType = 'chart' | 'table' | 'metric' | 'timeline' | 'hierarchy' | 'text';

export type ChartType = 'bar' | 'line' | 'pie' | 'scatter';

export interface ChartPoint {
  x: string | number;
  y: number;
}

export interface ChartSeries {
  name: string;
  points: ChartPoint[];
}

export interface ChartPayload {
  chart_type: ChartType;
  x_label: string;
  y_label: string;
  series: ChartSeries[];
}

export interface TablePayload {
  columns: string[];
  rows: (string | number | null)[][];
}

export type DeltaDirection = 'up' | 'down' | 'flat';

export interface MetricPayload {
  value: string | number;
  unit?: string | null;
  label: string;
  delta?: number | null;
  delta_direction?: DeltaDirection | null;
}

export interface TimelineEvent {
  time_hint: string;
  label: string;
  description: string;
}

export interface TimelinePayload {
  events: TimelineEvent[];
}

export interface HierarchyNode {
  label: string;
  children?: HierarchyNode[];
}

export interface HierarchyPayload {
  root: HierarchyNode;
}

export interface TextPayload {
  markdown: string;
}

export type Payload =
  ChartPayload | TablePayload | MetricPayload | TimelinePayload | HierarchyPayload | TextPayload;

// ============================================================================
// Block envelope (frozen contract)
// ============================================================================

export interface Block {
  type: BlockType;
  title: string;
  payload: Payload;
  narration: string;
  citations: Citation[];
}

// ============================================================================
// API Request/Response types
// ============================================================================

// Meetings endpoints

export interface MeetingSummary {
  meeting_id: number;
  title: string;
  uploaded_at: string;
  num_chunks: number;
}

export interface MeetingDetail {
  meeting_id: number;
  title: string;
  uploaded_at: string;
  source_filename: string;
  file_format: string;
  speaker_names: string[];
}

export interface UploadResponse {
  meeting_id: number;
  title: string;
  status: 'processing' | 'ready';
}

export interface DashboardResponse {
  meeting_id: number;
  blocks: Block[];
}

// Chat endpoints

export interface ChatRequest {
  session_id: number | null;
  message: string;
}

export interface CitationWithExcerpt extends Citation {
  excerpt: string;
}

export interface ChatResponse {
  session_id: number;
  answer: string;
  blocks: Block[];
  citations: CitationWithExcerpt[];
}
