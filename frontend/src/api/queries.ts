/**
 * api/queries.ts — TanStack Query hooks over api/client.ts.
 *
 * Polling: useDashboard polls while blocks.length === 0, with a hard timeout
 * so a silently-failed analysis surfaces as "timed out" instead of looping
 * forever.
 */

import { useCallback, useEffect, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  getDashboard,
  getMeeting,
  listMeetings,
  refreshDashboard,
  sendChat,
  uploadMeeting,
} from './client';
import type { Block, ChatRequest } from './types';

/* ---------- Query keys ---------- */

export const qk = {
  meetings: ['meetings'] as const,
  meeting: (id: number) => ['meeting', id] as const,
  dashboard: (id: number) => ['dashboard', id] as const,
};

/* ---------- Meetings ---------- */

export function useMeetings() {
  return useQuery({
    queryKey: qk.meetings,
    queryFn: listMeetings,
  });
}

export function useMeeting(meetingId: number | null) {
  return useQuery({
    queryKey: meetingId !== null ? qk.meeting(meetingId) : ['meeting', 'none'],
    queryFn: () => getMeeting(meetingId!),
    enabled: meetingId !== null,
  });
}

/* ---------- Dashboard (polling) ---------- */

const POLL_INTERVAL_MS = 2500;
const MAX_POLL_MS = 120_000; // ~2 min cap → "timed out" state

export type DashboardStatus =
  | 'loading' // initial fetch, no data yet
  | 'analyzing' // blocks empty, still polling
  | 'ready' // blocks present
  | 'empty' // polled past the cap with no blocks (likely analysis failed)
  | 'error'; // request errored

/**
 * Fetch + poll a meeting's dashboard. While `blocks` is empty (analysis is a
 * backend BackgroundTask) it refetches every POLL_INTERVAL_MS. After MAX_POLL_MS
 * of empties it stops and reports status 'empty' so the UI can show a clear
 * "analysis didn't produce anything" state instead of spinning forever.
 */
export function useDashboard(meetingId: number | null) {
  const [timedOut, setTimedOut] = useState(false);
  const firstEmptyAt = useRef<number | null>(null);

  // reset timeout tracking when the target meeting changes
  useEffect(() => {
    setTimedOut(false);
    firstEmptyAt.current = null;
  }, [meetingId]);

  // let callers (e.g. the refresh button) re-arm polling after a re-analysis
  const restartPolling = useCallback(() => {
    setTimedOut(false);
    firstEmptyAt.current = null;
  }, []);

  const query = useQuery({
    queryKey: meetingId !== null ? qk.dashboard(meetingId) : ['dashboard', 'none'],
    queryFn: () => getDashboard(meetingId!),
    enabled: meetingId !== null,
    refetchInterval: (q) => {
      const data = q.state.data;
      if (!data || data.blocks.length > 0) return false; // got blocks → stop
      if (timedOut) return false; // passed the cap → stop
      // remember when we first saw an empty result
      if (firstEmptyAt.current === null) firstEmptyAt.current = Date.now();
      else if (Date.now() - firstEmptyAt.current > MAX_POLL_MS) {
        setTimedOut(true);
        return false;
      }
      return POLL_INTERVAL_MS;
    },
  });

  const data = query.data;
  const blocks: Block[] = data?.blocks ?? [];

  const status: DashboardStatus = query.isError
    ? 'error'
    : timedOut
      ? 'empty'
      : !data
        ? 'loading'
        : blocks.length > 0
          ? 'ready'
          : 'analyzing';

  return {
    ...query,
    blocks,
    status,
    timedOut,
    isAnalyzing: status === 'analyzing',
    restartPolling,
  };
}

/**
 * Re-run a meeting's dashboard analysis from scratch. On success the cached
 * dashboard is reset to empty blocks, which flips the UI to "analyzing" and
 * re-arms useDashboard's polling until the new blocks land.
 */
export function useRefreshDashboard() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (meetingId: number) => refreshDashboard(meetingId),
    onSuccess: (_data, meetingId) => {
      qc.setQueryData(qk.dashboard(meetingId), {
        meeting_id: meetingId,
        blocks: [],
      });
    },
  });
}

/* ---------- Upload ---------- */

export function useUploadMeeting() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ file, onProgress }: { file: File; onProgress?: (percent: number) => void }) =>
      uploadMeeting(file, onProgress),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: qk.meetings });
    },
  });
}

/* ---------- Chat ---------- */

export function useSendChat() {
  return useMutation({
    mutationFn: (req: ChatRequest) => sendChat(req),
  });
}
