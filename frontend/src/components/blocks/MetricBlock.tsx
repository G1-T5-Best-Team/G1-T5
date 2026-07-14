import { ArrowDownRight, ArrowRight, ArrowUpRight, Gauge } from 'lucide-react'

import { BlockShell } from './BlockShell'
import { cn } from '@/lib/utils'
import type { MetricBlockT } from '@/api/types'

/**
 * MetricBlock — a hero number with label, optional unit, and a directional
 * delta chip (up/down/flat, colored green/red/muted).
 */
export function MetricBlock({ block }: { block: MetricBlockT }) {
  const { value, unit, label, delta, delta_direction } = block.payload

  const dir = delta_direction ?? null
  const deltaColor =
    dir === 'up'
      ? 'text-success bg-success-soft border-success/30'
      : dir === 'down'
        ? 'text-danger bg-danger-soft border-danger/30'
        : 'text-ink-muted bg-surface-2 border-hair'
  const DeltaIcon =
    dir === 'up' ? ArrowUpRight : dir === 'down' ? ArrowDownRight : ArrowRight

  return (
    <BlockShell
      title={block.title}
      icon={Gauge}
      narration={block.narration}
      citations={block.citations}
      bodyClassName="py-5"
    >
      <div className="flex flex-col gap-3">
        <div className="flex items-baseline gap-2">
          <span className="bg-gradient-to-br from-ink to-ink-muted bg-clip-text text-4xl font-bold tracking-tight text-transparent tabular">
            {String(value)}
          </span>
          {unit && (
            <span className="text-sm font-medium text-ink-faint">{unit}</span>
          )}
        </div>

        <div className="text-sm text-ink-muted">{label}</div>

        {delta !== null && delta !== undefined && (
          <div className="flex items-center gap-2">
            <span
              className={cn(
                'inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium tabular',
                deltaColor,
              )}
            >
              <DeltaIcon className="h-3 w-3" />
              {Math.abs(delta)}
            </span>
            <span className="text-xs text-ink-faint">vs. prior</span>
          </div>
        )}
      </div>
    </BlockShell>
  )
}
