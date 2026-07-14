import { Table as TableIcon } from 'lucide-react'

import { BlockShell } from './BlockShell'
import { cn } from '@/lib/utils'
import type { TableBlockT } from '@/api/types'

/**
 * TableBlock — sticky header, zebra rows, horizontal scroll for wide tables,
 * right-aligned numeric columns detected by content.
 */
export function TableBlock({ block }: { block: TableBlockT }) {
  const { columns, rows } = block.payload

  // A column is "numeric" if every non-null cell in it is a number.
  const numericCols = new Set<number>(
    columns
      .map((_, ci) => ci)
      .filter((ci) =>
        rows.every((r) => r[ci] === null || r[ci] === undefined || typeof r[ci] === 'number'),
      ),
  )

  return (
    <BlockShell
      title={block.title}
      icon={TableIcon}
      eyebrow={`${rows.length} ${rows.length === 1 ? 'row' : 'rows'}`}
      narration={block.narration}
      citations={block.citations}
      bodyClassName="px-0 pt-0"
    >
      <div className="max-h-[320px] overflow-auto">
        <table className="w-full border-collapse text-sm">
          <thead className="sticky top-0 z-10">
            <tr className="bg-surface-3">
              {columns.map((c, i) => (
                <th
                  key={i}
                  className={cn(
                    'border-b border-hair-strong px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-ink-muted',
                    numericCols.has(i) && 'text-right',
                  )}
                >
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, ri) => (
              <tr
                key={ri}
                className="border-b border-hair transition-colors last:border-0 hover:bg-surface-2"
              >
                {row.map((cell, ci) => (
                  <td
                    key={ci}
                    className={cn(
                      'px-4 py-2.5 text-ink',
                      numericCols.has(ci) && 'text-right font-mono tabular',
                      cell === null && 'text-ink-faint',
                    )}
                  >
                    {cell === null || cell === undefined ? '—' : String(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </BlockShell>
  )
}
