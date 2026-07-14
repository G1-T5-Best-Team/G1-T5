/**
 * api/types.ts — the frozen backend contract, as a TypeScript discriminated
 * union. Kept in lockstep with backend/app/tools/schemas.py and the route
 * handlers in backend/app/api/routes_*.py.
 *
 * The discriminator is `block.type` (NOT a field inside payload), matching
 * how Agent 1 serializes blocks. This lets BlockRenderer exhaustively switch
 * on `block.type` and have its payload narrowed automatically — no casts.
 */

/* ---------- Citations ---------- */

/** Bare citation as returned by POST /api/chat. The API exposes NO excerpt. */
export interface Citation {
  meeting_id: number
  chunk_id: number
}

/* ---------- Block payloads (one per type) ---------- */

export type ChartType = 'bar' | 'line' | 'pie' | 'scatter'

export interface ChartPoint {
  x: string | number
  y: number
}
export interface ChartSeries {
  name: string
  points: ChartPoint[]
}
export interface ChartPayload {
  chart_type: ChartType
  x_label: string
  y_label: string
  series: ChartSeries[]
}

export interface TablePayload {
  columns: string[]
  rows: (string | number | null)[][]
}

export type DeltaDirection = 'up' | 'down' | 'flat'
export interface MetricPayload {
  value: string | number
  unit?: string | null
  label: string
  delta?: number | null
  delta_direction?: DeltaDirection | null
}

export interface TimelineEvent {
  time_hint: string
  label: string
  description: string
}
export interface TimelinePayload {
  events: TimelineEvent[]
}

export interface HierarchyNode {
  label: string
  children?: HierarchyNode[]
}
export interface HierarchyPayload {
  root: HierarchyNode
}

export interface TextPayload {
  markdown: string
}

/* ---------- The Block envelope, as a discriminated union ---------- */

export interface BaseBlock {
  title: string
  narration: string
  /** Defaults to [] on the backend — may be absent in JSON. */
  citations?: Citation[]
}

export interface ChartBlock extends BaseBlock {
  type: 'chart'
  payload: ChartPayload
}
export interface TableBlockT extends BaseBlock {
  type: 'table'
  payload: TablePayload
}
export interface MetricBlockT extends BaseBlock {
  type: 'metric'
  payload: MetricPayload
}
export interface TimelineBlockT extends BaseBlock {
  type: 'timeline'
  payload: TimelinePayload
}
export interface HierarchyBlockT extends BaseBlock {
  type: 'hierarchy'
  payload: HierarchyPayload
}
export interface TextBlockT extends BaseBlock {
  type: 'text'
  payload: TextPayload
}

export type Block =
  | ChartBlock
  | TableBlockT
  | MetricBlockT
  | TimelineBlockT
  | HierarchyBlockT
  | TextBlockT

/* ---------- Meeting + route shapes ---------- */

export interface MeetingSummary {
  meeting_id: number
  title: string
  uploaded_at: string
  num_chunks: number
}

export interface MeetingDetail {
  meeting_id: number
  title: string
  uploaded_at: string
  source_filename: string
  file_format: 'txt' | 'md' | 'xml' | 'json'
  speaker_names: string[]
}

export interface UploadResponse {
  meeting_id: number
  title: string
  status: 'processing' | 'ready'
}

export interface DashboardResponse {
  meeting_id: number
  blocks: Block[]
}

export interface ChatRequest {
  session_id: number | null
  message: string
}

export interface ChatResponse {
  session_id: number
  answer: string
  blocks: Block[]
  citations: Citation[]
}
