import { BookMarked, ExternalLink } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { cn } from '@/lib/utils'
import type { Citation } from '@/api/types'

/**
 * Citations — the chip row shown on narrated blocks and chat answers.
 *
 * Honesty note: the backend exposes citations as {meeting_id, chunk_id} ONLY.
 * There is no excerpt, and no endpoint to fetch chunk text. So clicking a
 * chip opens a dialog that says exactly that, and offers to jump to the
 * source meeting's dashboard. We don't fabricate an excerpt.
 */
export function Citations({
  citations,
  className,
}: {
  citations: Citation[]
  className?: string
}) {
  const [open, setOpen] = useState<Citation | null>(null)
  const navigate = useNavigate()

  if (citations.length === 0) return null

  return (
    <>
      <div className={cn('flex flex-wrap items-center gap-1.5', className)}>
        <span className="text-[10px] font-medium uppercase tracking-wider text-ink-faint">
          <BookMarked className="mr-1 inline h-3 w-3" />
          Sources
        </span>
        {citations.map((c, i) => (
          <button
            key={`${c.meeting_id}-${c.chunk_id}-${i}`}
            onClick={() => setOpen(c)}
            className="inline-flex items-center gap-1 rounded-full border border-hair bg-surface-2 px-2 py-0.5 font-mono text-[11px] text-ink-muted transition-colors hover:border-accent/40 hover:text-accent"
          >
            <span className="text-accent">M{c.meeting_id}</span>
            <span className="text-ink-faint">·</span>
            <span>#{c.chunk_id}</span>
          </button>
        ))}
      </div>

      <Dialog open={open !== null} onOpenChange={(v) => !v && setOpen(null)}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <BookMarked className="h-4 w-4 text-accent" />
              Citation
            </DialogTitle>
            <DialogDescription>
              This answer is grounded in a specific segment of a past meeting.
            </DialogDescription>
          </DialogHeader>

          {open && (
            <div className="space-y-3">
              <dl className="grid grid-cols-2 gap-2 text-sm">
                <div>
                  <dt className="text-xs text-ink-faint">Meeting</dt>
                  <dd className="font-mono text-ink">#{open.meeting_id}</dd>
                </div>
                <div>
                  <dt className="text-xs text-ink-faint">Segment</dt>
                  <dd className="font-mono text-ink">#{open.chunk_id}</dd>
                </div>
              </dl>

              <p className="rounded-md border border-hair bg-surface-3 p-3 text-xs leading-relaxed text-ink-muted">
                The source excerpt isn't exposed by the API — citations
                identify the meeting segment, not its text. Open the meeting's
                dashboard to read the full transcript context.
              </p>

              <button
                onClick={() => {
                  navigate(`/meetings/${open.meeting_id}`)
                  setOpen(null)
                }}
                className="inline-flex items-center gap-1.5 text-sm font-medium text-accent hover:underline"
              >
                Open meeting #{open.meeting_id}
                <ExternalLink className="h-3.5 w-3.5" />
              </button>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </>
  )
}
