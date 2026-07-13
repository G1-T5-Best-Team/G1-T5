/**
 * client.ts — typed fetch wrappers for the backend API (plan.md §2.5).
 *
 * Purpose: the ONLY file that calls fetch. One function per endpoint, typed
 * with src/api/types.ts. Throws typed errors; pages render error/loading
 * states. API base URL comes from import.meta.env — never hardcoded.
 *
 * Exports: uploadMeeting, listMeetings, getMeeting, getDashboard, sendChat.
 * Consumes: types.ts. Used by: pages and upload/chat components.
 * Owner: OMARSALMAN1510
 */

import type {
  MeetingSummary,
  MeetingDetail,
  UploadResponse,
  DashboardResponse,
  ChatRequest,
  ChatResponse,
} from "./types";

const BASE_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

/**
 * Thrown when the API returns a non-OK response. Carries the HTTP status
 * so callers can distinguish e.g. 404 from 500.
 */
export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // response wasn't JSON; keep statusText
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

/**
 * Upload a transcript file (.txt, .md, .xml, .json) and start ingestion.
 * Backend responds 201 with status "processing"; dashboard blocks are
 * generated asynchronously — poll getDashboard() until blocks is non-empty.
 */
export async function uploadMeeting(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${BASE_URL}/api/meetings`, {
    method: "POST",
    body: formData,
  });

  return handleResponse<UploadResponse>(res);
}

/** List all meetings with their chunk counts. */
export async function listMeetings(): Promise<MeetingSummary[]> {
  const res = await fetch(`${BASE_URL}/api/meetings`);
  return handleResponse<MeetingSummary[]>(res);
}

/** Fetch one meeting's details (including speaker_names). */
export async function getMeeting(meetingId: number): Promise<MeetingDetail> {
  const res = await fetch(`${BASE_URL}/api/meetings/${meetingId}`);
  return handleResponse<MeetingDetail>(res);
}

/**
 * Fetch the auto-generated dashboard blocks for a meeting.
 * NOTE: the backend always returns 200. An empty `blocks` array means the
 * dashboard is still being generated (auto-analysis runs as a background
 * task after upload) — callers should poll until `blocks.length > 0`.
 */
export async function getDashboard(meetingId: number): Promise<DashboardResponse> {
  const res = await fetch(`${BASE_URL}/api/meetings/${meetingId}/dashboard`);
  return handleResponse<DashboardResponse>(res);
}

/** Ask a question over all past meetings (full-history RAG). */
export async function sendChat(request: ChatRequest): Promise<ChatResponse> {
  const res = await fetch(`${BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  return handleResponse<ChatResponse>(res);
}