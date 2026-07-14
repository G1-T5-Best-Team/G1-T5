import { useParams, useLocation } from 'react-router-dom';
import { Calendar, Clock, Hash, RotateCcw, Users } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { BlockRenderer } from '@/components/blocks/BlockRenderer';
import { formatAbsolute, formatRelative, initials } from '@/lib/utils';
import { useMeetings, useMeeting, useDashboard, useRefreshDashboard } from '@/api/queries';
import { Spinner } from '@/components/ui/spinner';

/**
 * DashboardRoute — the main view.
 *
 * If a :meetingId param exists, show that meeting's dashboard.
 * If at / (index), show the most recent meeting (if any) or an empty state.
 */
export function DashboardRoute() {
  const { meetingId: paramId } = useParams();
  const location = useLocation();

  const { data: meetings, isLoading: meetingsLoading } = useMeetings();

  // Determine which meeting to show
  const isIndex = location.pathname === '/';
  const meetingId = paramId ? Number(paramId) : null;
  const effectiveId = !isIndex && meetingId ? meetingId : (meetings?.[0]?.meeting_id ?? null);

  // Fetch dashboard + meeting detail in parallel
  const dashboard = useDashboard(effectiveId);
  const meeting = useMeeting(effectiveId);
  const refresh = useRefreshDashboard();

  // Find meeting summary to get chunk count
  const meetingSummary = meetings?.find((m) => m.meeting_id === effectiveId);
  const numChunks = meetingSummary?.num_chunks;

  // Re-run the whole analysis from scratch (same pipeline as a fresh upload),
  // then re-arm polling so the "analyzing" state shows until new blocks land.
  const handleRefresh = () => {
    if (effectiveId === null || refresh.isPending) return;
    refresh.mutate(effectiveId, { onSuccess: () => dashboard.restartPolling() });
  };

  // Loading state for initial page load (meetings + first meeting)
  if (meetingsLoading) {
    return <DashboardSkeleton />;
  }

  // Empty state: no meetings at all
  if (!meetings || meetings.length === 0) {
    return <EmptyState />;
  }

  return (
    <div className="flex flex-col h-full">
      {/* Meeting header */}
      <header className="shrink-0 border-b border-hair px-8 py-5">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-xl font-bold tracking-tight text-ink">
              {meeting.data?.title ?? 'Loading…'}
            </h1>
            <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-ink-muted">
              {meeting.data?.uploaded_at && (
                <Tooltip>
                  <TooltipTrigger className="inline-flex items-center gap-1.5 text-ink-muted">
                    <Calendar className="h-3.5 w-3.5" />
                    <span>{formatRelative(meeting.data.uploaded_at)}</span>
                  </TooltipTrigger>
                  <TooltipContent>{formatAbsolute(meeting.data.uploaded_at)}</TooltipContent>
                </Tooltip>
              )}
              {numChunks !== undefined && (
                <span className="inline-flex items-center gap-1.5">
                  <Hash className="h-3.5 w-3.5" />
                  {numChunks} segments
                </span>
              )}
              {meeting.data?.file_format && (
                <Badge variant="default">{meeting.data.file_format.toUpperCase()}</Badge>
              )}
            </div>

            {/* Speaker chips */}
            {meeting.data?.speaker_names && meeting.data.speaker_names.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <Users className="h-3.5 w-3.5 text-ink-faint" />
                {meeting.data.speaker_names.map((name, i) => (
                  <span
                    key={i}
                    className="inline-flex items-center gap-1.5 rounded-full border border-hair bg-surface-2 px-2 py-0.5 text-xs text-ink-muted"
                  >
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-accent-soft text-[10px] font-bold text-accent">
                      {initials(name)}
                    </span>
                    {name}
                  </span>
                ))}
              </div>
            )}
          </div>

          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon-sm"
                onClick={handleRefresh}
                disabled={refresh.isPending}
                aria-label="Re-run dashboard analysis"
              >
                <RotateCcw className={refresh.isPending ? 'h-4 w-4 animate-spin' : 'h-4 w-4'} />
              </Button>
            </TooltipTrigger>
            <TooltipContent>Re-run analysis</TooltipContent>
          </Tooltip>
        </div>
      </header>

      {/* Body */}
      <div className="flex-1 overflow-hidden">
        {dashboard.status === 'loading' && <DashboardSkeleton />}
        {dashboard.status === 'error' && (
          <div className="flex h-full items-center justify-center">
            <div className="text-center">
              <p className="text-sm text-danger">Failed to load dashboard</p>
              <Button variant="secondary" size="sm" className="mt-3 gap-2" onClick={handleRefresh}>
                <RotateCcw className="h-3.5 w-3.5" />
                Retry
              </Button>
            </div>
          </div>
        )}
        {dashboard.status === 'empty' && <AnalysisEmpty />}
        {dashboard.status === 'analyzing' && <AnalyzingState />}
        {dashboard.status === 'ready' && dashboard.blocks.length > 0 && (
          <ScrollArea className="h-full">
            <div className="grid auto-rows-min gap-4 p-8 sm:grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
              {dashboard.blocks.map((block, i) => (
                <div
                  key={`${block.type}-${block.title}-${i}`}
                  className="animate-rise"
                  style={{ animationDelay: `${i * 80}ms` }}
                >
                  <BlockRenderer block={block} />
                </div>
              ))}
            </div>
          </ScrollArea>
        )}
      </div>
    </div>
  );
}

/* ---------- Sub-components ---------- */

function AnalyzingState() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-4">
      <div className="relative">
        <Spinner className="h-8 w-8" />
        <span className="absolute inset-0 animate-ping rounded-full bg-accent/20" />
      </div>
      <div className="text-center">
        <p className="text-sm font-medium text-ink">Synapse is reading the room…</p>
        <p className="mt-1 text-xs text-ink-faint">
          Analyzing the transcript and generating insights.
          <br />
          This takes a moment — the local AI is hard at work.
        </p>
      </div>
    </div>
  );
}

function AnalysisEmpty() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-4">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-warning-soft text-warning">
        <Clock className="h-6 w-6" />
      </div>
      <div className="max-w-sm text-center">
        <p className="text-sm font-medium text-ink">Analysis didn't produce results</p>
        <p className="mt-1.5 text-xs text-ink-faint">
          The background analysis may have failed silently. Try refreshing, or upload a different
          transcript.
        </p>
      </div>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-6">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-surface-2 text-ink-faint">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className="h-8 w-8"
          stroke="currentColor"
          strokeWidth="1.5"
        >
          <path d="M12 2 L22 12 L12 22 L2 12 Z" strokeLinejoin="round" opacity="0.3" />
          <path d="M12 7 L17 12 L12 17 L7 12 Z" strokeLinejoin="round" opacity="0.15" />
        </svg>
      </div>
      <div className="text-center">
        <h2 className="text-lg font-semibold text-ink">Welcome to Synapse</h2>
        <p className="mt-2 max-w-md text-sm text-ink-muted">
          Upload a meeting transcript and the AI will automatically generate an interactive readout
          — key metrics, speaker dynamics, decisions, and more.
        </p>
      </div>
    </div>
  );
}

function DashboardSkeleton() {
  return (
    <div className="p-8">
      <div className="space-y-4">
        <Skeleton className="h-7 w-64" />
        <Skeleton className="h-4 w-40" />
      </div>
      <div className="mt-8 grid auto-rows-min gap-4 sm:grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton
            key={i}
            className="h-64 w-full rounded-lg"
            style={{ animationDelay: `${i * 60}ms` }}
          />
        ))}
      </div>
    </div>
  );
}
