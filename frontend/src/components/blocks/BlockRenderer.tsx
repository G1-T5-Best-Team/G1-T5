import { AlertTriangle } from 'lucide-react'

import { BlockShell } from './BlockShell'
import { ChartBlock } from './ChartBlock'
import { HierarchyBlock } from './HierarchyBlock'
import { MetricBlock } from './MetricBlock'
import { TableBlock } from './TableBlock'
import { TextBlock } from './TextBlock'
import { TimelineBlock } from './TimelineBlock'
import type { Block } from '@/api/types'

/**
 * BlockRenderer — exhaustive dispatch over block.type. Because Block is a
 * discriminated union keyed on `type`, this switch narrows payload correctly
 * for each card, and TypeScript will complain at build time if a new block
 * type is added to the contract without a handler here.
 *
 * The `default` arm is unreachable in theory but defends against a runtime
 * payload that violates the contract (Agent 1 is non-deterministic) — it
 * renders a tasteful "unsupported block" card instead of crashing.
 */
export function BlockRenderer({ block }: { block: Block }) {
  switch (block.type) {
    case 'chart':
      return <ChartBlock block={block} />
    case 'table':
      return <TableBlock block={block} />
    case 'metric':
      return <MetricBlock block={block} />
    case 'timeline':
      return <TimelineBlock block={block} />
    case 'hierarchy':
      return <HierarchyBlock block={block} />
    case 'text':
      return <TextBlock block={block} />
    default: {
      // exhaustiveness check — if Block grows a variant, this line errors.
      const _exhaustive: never = block
      void _exhaustive
      return <UnsupportedBlock block={block as unknown as Block} />
    }
  }
}

function UnsupportedBlock({ block }: { block: Block }) {
  return (
    <BlockShell
      title={block.title || 'Unsupported block'}
      icon={AlertTriangle}
      eyebrow="unknown type"
      narration={block.narration}
      citations={block.citations}
    >
      <p className="text-sm text-ink-muted">
        This block type isn't recognized by this version of the client. The
        raw payload is shown below.
      </p>
      <pre className="mt-3 max-h-48 overflow-auto rounded-md border border-hair bg-surface-3 p-3 font-mono text-xs text-ink-muted">
        {JSON.stringify(block, null, 2)}
      </pre>
    </BlockShell>
  )
}
