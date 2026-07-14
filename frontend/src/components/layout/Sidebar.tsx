import { MessageSquareText, Search } from 'lucide-react'
import { useNavigate, useParams, useLocation } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'

import { BrandMark } from './BrandMark'
import { UploadZone } from '@/components/upload/UploadZone'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Skeleton } from '@/components/ui/skeleton'
import { cn, formatRelative } from '@/lib/utils'
import { useMeetings } from '@/api/queries'

/**
 * Sidebar — the left rail that's always visible.
 * Contains: brand mark, upload zone, scrollable meetings list, nav to Ask.
 * On narrow viewports it collapses to icons-only via CSS.
 */
export function Sidebar() {
  const navigate = useNavigate()
  const { meetingId: paramId } = useParams()
  const location = useLocation()
  const activeId = paramId ? Number(paramId) : null
  const { data: meetings, isLoading, isError } = useMeetings()
  const qc = useQueryClient()

  const onUploaded = (id: number) => {
    qc.invalidateQueries({ queryKey: ['dashboard', id] })
    navigate(`/meetings/${id}`)
  }

  return (
    <aside className="flex h-full w-[272px] shrink-0 flex-col border-r border-hair bg-surface/60">
      {/* Brand */}
      <div className="flex items-center gap-2.5 px-4 py-4">
        <BrandMark className="h-6 w-6" />
        <span className="text-sm font-semibold tracking-tight text-ink">
          Synapse
        </span>
      </div>

      {/* Upload — compact mode */}
      <div className="px-3 pb-3">
        <UploadZone onUploaded={onUploaded} compact />
      </div>

      {/* Divider */}
      <div className="mx-3 border-t border-hair" />

      {/* Meetings list */}
      <div className="mt-1 flex-1 overflow-hidden">
        <div className="px-4 pb-1.5 pt-2.5">
          <span className="text-[10px] font-semibold uppercase tracking-widest text-ink-faint">
            Meetings
          </span>
        </div>
        <ScrollArea className="h-full">
          <nav className="px-2 pb-2">
            {isLoading && (
              <div className="space-y-1 px-2">
                {Array.from({ length: 4 }).map((_, i) => (
                  <Skeleton key={i} className="h-12 w-full rounded-md" />
                ))}
              </div>
            )}
            {isError && (
              <p className="px-3 py-2 text-xs text-danger">
                Failed to load meetings
              </p>
            )}
            {!isLoading && !isError && meetings && meetings.length === 0 && (
              <div className="px-3 py-6 text-center">
                <Search className="mx-auto mb-2 h-5 w-5 text-ink-faint" />
                <p className="text-xs text-ink-faint">
                  No meetings yet.
                  <br />
                  Upload a transcript to get started.
                </p>
              </div>
            )}
            {meetings?.map((m) => (
              <button
                key={m.meeting_id}
                onClick={() => navigate(`/meetings/${m.meeting_id}`)}
                className={cn(
                  'mb-1 flex w-full flex-col gap-0.5 rounded-md px-3 py-2 text-left transition-colors duration-150',
                  activeId === m.meeting_id
                    ? 'bg-accent-soft text-accent'
                    : 'text-ink-muted hover:bg-surface-2 hover:text-ink',
                )}
              >
                <span className="truncate text-[13px] font-medium leading-tight">
                  {m.title}
                </span>
                <span className="text-[11px] leading-tight text-ink-faint">
                  {formatRelative(m.uploaded_at)}
                  <span className="ml-1.5 opacity-50">
                    {m.num_chunks} {m.num_chunks === 1 ? 'seg' : 'segs'}
                  </span>
                </span>
              </button>
            ))}
          </nav>
        </ScrollArea>
      </div>

      {/* Bottom nav — Ask */}
      <div className="border-t border-hair p-2">
        <button
          onClick={() => navigate('/chat')}
          className={cn(
            'flex w-full items-center gap-2.5 rounded-md px-3 py-2.5 text-sm font-medium transition-colors duration-150',
            location.pathname === '/chat'
              ? 'bg-accent-soft text-accent'
              : 'text-ink-muted hover:bg-surface-2 hover:text-ink',
          )}
        >
          <MessageSquareText className="h-4 w-4" />
          Ask
          <span className="ml-auto text-[10px] uppercase tracking-wider text-ink-faint">
            ⌘K
          </span>
        </button>
      </div>
    </aside>
  )
}
