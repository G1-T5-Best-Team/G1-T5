import { ListTree } from 'lucide-react'

import { BlockShell } from './BlockShell'
import type { TimelineBlockT } from '@/api/types'

/**
 * TimelineBlock — a vertical rail with nodes. Each event shows its time hint
 * (small, accent), a bold label, and an optional description.
 */
export function TimelineBlock({ block }: { block: TimelineBlockT }) {
  const { events } = block.payload

  return (
    <BlockShell
      title={block.title}
      icon={ListTree}
      eyebrow={`${events.length} ${events.length === 1 ? 'event' : 'events'}`}
      narration={block.narration}
      citations={block.citations}
      bodyClassName="pt-3"
    >
      <ol className="relative">
        {/* the rail */}
        <span
          className="absolute bottom-2 left-[5px] top-2 w-px bg-hair"
          aria-hidden="true"
        />
        {events.map((ev, i) => (
          <li key={i} className="relative mb-4 pl-6 last:mb-0">
            <span
              className="absolute left-0 top-1.5 h-[11px] w-[11px] rounded-full border-2 border-canvas bg-accent"
              style={{ boxShadow: '0 0 8px var(--color-accent-ring)' }}
              aria-hidden="true"
            />
            <div className="text-[11px] font-medium uppercase tracking-wide text-accent">
              {ev.time_hint}
            </div>
            <div className="mt-0.5 text-sm font-semibold text-ink">
              {ev.label}
            </div>
            {ev.description && (
              <p className="mt-1 text-[13px] leading-relaxed text-ink-muted">
                {ev.description}
              </p>
            )}
          </li>
        ))}
      </ol>
    </BlockShell>
  )
}
