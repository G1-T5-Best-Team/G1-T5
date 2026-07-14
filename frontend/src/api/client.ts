/**
 * api/client.ts — the ONLY place that talks to the network.
 *
 * Routing rule: every URL is relative ("/api/..."). In dev, the Vite proxy
 * (vite.config.ts) forwards /api → http://localhost:8000. In prod, nginx.conf
 * forwards /api → backend:8000. One code path, identical in both, and no CORS
 * or hardcoded-host footguns.
 *
 * Exports: ApiError, fetchJSON, listMeetings, getMeeting, getDashboard,
 * refreshDashboard, sendChat, uploadMeeting (XHR for progress events).
 */

import type {
  ChatRequest,
  ChatResponse,
  DashboardResponse,
  MeetingDetail,
  MeetingSummary,
  UploadResponse,
} from './types';

/** Typed error carrying the HTTP status, so callers can branch on it. */
export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/** Parse a non-OK response into an ApiError, surfacing backend `detail`. */
async function handleError(res: Response): Promise<never> {
  let detail = res.statusText || 'Request failed';
  try {
    const body = await res.json();
    if (body && typeof body === 'object' && 'detail' in body) {
      detail = String((body as { detail: unknown }).detail);
    }
  } catch {
    // body wasn't JSON — keep the statusText
  }
  throw new ApiError(res.status, detail);
}

/** JSON GET/POST helper used by every non-upload endpoint. */
async function fetchJSON<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init?.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...init?.headers,
    },
  });
  if (!res.ok) await handleError(res);
  return (await res.json()) as T;
}

/* ---------- Endpoints (relative URLs) ---------- */

/** GET /api/meetings — list all meetings, newest first. */
export function listMeetings(): Promise<MeetingSummary[]> {
  return fetchJSON<MeetingSummary[]>('/api/meetings');
}

/** GET /api/meetings/:id — detail incl. speaker_names. */
export function getMeeting(meetingId: number): Promise<MeetingDetail> {
  return fetchJSON<MeetingDetail>(`/api/meetings/${meetingId}`);
}

/**
 * GET /api/meetings/:id/dashboard — auto-generated blocks.
 * Always returns 200; an EMPTY blocks array means analysis is still running
 * (or, rarely, that nothing was generated). Callers poll until non-empty.
 */
export function getDashboard(meetingId: number): Promise<DashboardResponse> {
  return fetchJSON<DashboardResponse>(`/api/meetings/${meetingId}/dashboard`);
}

/**
 * POST /api/meetings/:id/dashboard/refresh — wipe the stored blocks and
 * re-run auto-analysis from scratch (same pipeline as a fresh upload).
 */
export function refreshDashboard(
  meetingId: number,
): Promise<{ meeting_id: number; status: string }> {
  return fetchJSON(`/api/meetings/${meetingId}/dashboard/refresh`, {
    method: 'POST',
  });
}

/** POST /api/chat — ask over full meeting history; carries session_id. */
export function sendChat(request: ChatRequest): Promise<ChatResponse> {
  return fetchJSON<ChatResponse>('/api/chat', {
    method: 'POST',
    body: JSON.stringify(request),
  });
}

/**
 * POST /api/meetings — multipart upload. Uses XHR (not fetch) so we can
 * report byte-level upload progress to the UI. onProgress receives 0–100.
 * Returns the same UploadResponse the JSON path would.
 */
export function uploadMeeting(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<UploadResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append('file', file);

    xhr.open('POST', '/api/meetings');

    xhr.upload.onprogress = (e: ProgressEvent) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    };

    xhr.onload = () => {
      let body: unknown = null;
      try {
        body = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        // not JSON
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(body as UploadResponse);
      } else {
        const detail =
          body && typeof body === 'object' && 'detail' in body
            ? String((body as { detail: unknown }).detail)
            : xhr.statusText || 'Upload failed';
        reject(new ApiError(xhr.status, detail));
      }
    };

    xhr.onerror = () => reject(new ApiError(0, 'Network error — is the backend reachable?'));
    xhr.onabort = () => reject(new ApiError(0, 'Upload aborted'));

    xhr.send(formData);
  });
}
