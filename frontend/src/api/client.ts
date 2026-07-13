/**
 * client.ts — typed fetch wrappers for the backend API (plan.md §2.5).
 *
 * Owner: OMARSALMAN1510
 */

import type {
  UploadResponse,
  MeetingSummary,
  MeetingDetail,
  DashboardResponse,
  ChatRequest,
  ChatResponse,
} from "./types";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(
  url: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(`${API_BASE}${url}`, options);

  if (!response.ok) {
    throw new Error(
      `Request failed (${response.status})`
    );
  }

  return response.json();
}

export async function uploadMeeting(
  file: File
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return request("/api/meetings", {
    method: "POST",
    body: formData,
  });
}

export async function listMeetings(): Promise<
  MeetingSummary[]
> {
  return request("/api/meetings");
}

export async function getMeeting(
  meetingId: number
): Promise<MeetingDetail> {
  return request(`/api/meetings/${meetingId}`);
}

export async function getDashboard(
  meetingId: number
): Promise<DashboardResponse> {
  return request(`/api/meetings/${meetingId}/dashboard`);
}

export async function sendChat(
  body: ChatRequest
): Promise<ChatResponse> {
  return request("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
}