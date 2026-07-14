import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  Scatter,
  ScatterChart,
  XAxis,
  YAxis,
  ZAxis,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'

import { BlockShell } from './BlockShell'
import { CHART_COLORS } from './chartTheme'
import type { ChartBlock as ChartBlockT } from '@/api/types'

/**
 * ChartBlock — renders ALL series (the old card silently dropped every
 * series but the first). Handles bar / line / pie / scatter from one
 * payload, themed for the dark canvas.
 *
 * The contract: each series has independent points keyed by `x`. For
 * bar/line we pivot to a common x-axis (union of all series' x values) so
 * multiple series align. For pie we treat each series as a slice set; the
 * common case is a single series of categories, which we flatten.
 */
export function ChartBlock({ block }: { block: ChartBlockT }) {
  const { chart_type, x_label, y_label, series } = block.payload
  const eyebrow = `${chart_type} chart`

  return (
    <BlockShell
      title={block.title}
      eyebrow={eyebrow}
      narration={block.narration}
      citations={block.citations}
      bodyClassName="h-[280px] pt-2"
    >
      <ResponsiveContainer width="100%" height="100%">
        {chart_type === 'bar' ? (
          <BarChart
            data={pivotSeries(series)}
            margin={{ top: 8, right: 12, left: -8, bottom: 0 }}
          >
            <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
            <XAxis
              dataKey="x"
              tick={{ fill: 'var(--color-ink-faint)', fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--color-hair-strong)' }}
              label={
                x_label
                  ? {
                      value: x_label,
                      position: 'insideBottom',
                      offset: -2,
                      fill: 'var(--color-ink-faint)',
                      fontSize: 11,
                    }
                  : undefined
              }
            />
            <YAxis
              tick={{ fill: 'var(--color-ink-faint)', fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              width={40}
              label={
                y_label
                  ? {
                      value: y_label,
                      angle: -90,
                      position: 'insideLeft',
                      fill: 'var(--color-ink-faint)',
                      fontSize: 11,
                    }
                  : undefined
              }
            />
            <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
            <Legend content={<ChartLegend />} />
            {series.map((s, i) => (
              <Bar
                key={s.name}
                dataKey={s.name}
                fill={CHART_COLORS[i % CHART_COLORS.length]}
                radius={[3, 3, 0, 0]}
                maxBarSize={48}
              />
            ))}
          </BarChart>
        ) : chart_type === 'line' ? (
          <LineChart
            data={pivotSeries(series)}
            margin={{ top: 8, right: 12, left: -8, bottom: 0 }}
          >
            <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
            <XAxis
              dataKey="x"
              tick={{ fill: 'var(--color-ink-faint)', fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--color-hair-strong)' }}
            />
            <YAxis
              tick={{ fill: 'var(--color-ink-faint)', fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              width={40}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ stroke: 'var(--color-accent-ring)' }} />
            <Legend content={<ChartLegend />} />
            {series.map((s, i) => (
              <Line
                key={s.name}
                type="monotone"
                dataKey={s.name}
                stroke={CHART_COLORS[i % CHART_COLORS.length]}
                strokeWidth={2}
                dot={{ r: 3, fill: CHART_COLORS[i % CHART_COLORS.length] }}
                activeDot={{ r: 5 }}
              />
            ))}
          </LineChart>
        ) : chart_type === 'scatter' ? (
          <ScatterChart margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
            <CartesianGrid stroke="rgba(255,255,255,0.05)" />
            <XAxis
              dataKey="x"
              type="number"
              name={x_label}
              tick={{ fill: 'var(--color-ink-faint)', fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--color-hair-strong)' }}
            />
            <YAxis
              dataKey="y"
              type="number"
              name={y_label}
              tick={{ fill: 'var(--color-ink-faint)', fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              width={40}
            />
            <ZAxis range={[80, 80]} />
            <Tooltip content={<ChartTooltip />} cursor={{ strokeDasharray: '3 3' }} />
            <Legend content={<ChartLegend />} />
            {series.map((s, i) => (
              <Scatter
                key={s.name}
                name={s.name}
                data={s.points}
                fill={CHART_COLORS[i % CHART_COLORS.length]}
              />
            ))}
          </ScatterChart>
        ) : (
          // pie — flatten all series' points into slices
          <PieChart>
            <Tooltip content={<ChartTooltip />} />
            <Legend content={<ChartLegend />} />
            <Pie
              data={flattenForPie(series)}
              dataKey="y"
              nameKey="x"
              cx="50%"
              cy="50%"
              innerRadius={50}
              outerRadius={90}
              paddingAngle={2}
              stroke="var(--color-surface)"
            >
              {flattenForPie(series).map((_, i) => (
                <Cell
                  key={i}
                  fill={CHART_COLORS[i % CHART_COLORS.length]}
                  stroke="var(--color-surface)"
                  strokeWidth={2}
                />
              ))}
            </Pie>
          </PieChart>
        )}
      </ResponsiveContainer>
    </BlockShell>
  )
}

/* ---------- helpers ---------- */

/**
 * Pivot multiple series (each {name, points:[{x,y}]}) into a flat table
 * keyed by x, one column per series — the shape Recharts bar/line expect.
 */
function pivotSeries(
  series: ChartBlockT['payload']['series'],
): Array<Record<string, string | number>> {
  const xOrder: (string | number)[] = []
  const seen = new Set<string>()
  for (const s of series) {
    for (const p of s.points) {
      const key = String(p.x)
      if (!seen.has(key)) {
        seen.add(key)
        xOrder.push(p.x)
      }
    }
  }
  return xOrder.map((x) => {
    const row: Record<string, string | number> = { x: String(x) }
    for (const s of series) {
      const match = s.points.find((p) => String(p.x) === String(x))
      row[s.name] = match ? match.y : 0
    }
    return row
  })
}

/** Flatten all series into one list of {x,y} for pie slices. */
function flattenForPie(
  series: ChartBlockT['payload']['series'],
): Array<{ x: string; y: number }> {
  const out: Array<{ x: string; y: number }> = []
  for (const s of series) {
    for (const p of s.points) {
      out.push({ x: String(p.x), y: p.y })
    }
  }
  return out
}

/* ---------- themed tooltip + legend ---------- */

function ChartTooltip(props: {
  active?: boolean
  payload?: Array<{ name?: string; value?: number | string; color?: string; dataKey?: string }>
  label?: string | number
}) {
  const { active, payload, label } = props
  if (!active || !payload || payload.length === 0) return null
  return (
    <div className="rounded-md border border-hair-strong bg-surface-3 px-3 py-2 text-xs shadow-pop">
      {label !== undefined && label !== '' && (
        <div className="mb-1 font-medium text-ink">{String(label)}</div>
      )}
      <div className="space-y-0.5">
        {payload.map((p, i) => (
          <div key={i} className="flex items-center gap-2">
            <span
              className="h-2 w-2 rounded-full"
              style={{ background: p.color }}
            />
            <span className="text-ink-muted">{p.name ?? p.dataKey}</span>
            <span className="ml-auto font-mono font-medium text-ink tabular">
              {p.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function ChartLegend(props: {
  payload?: Array<{ value?: string; color?: string }>
}) {
  const { payload } = props
  if (!payload || payload.length === 0) return null
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 pb-1 text-[11px] text-ink-muted">
      {payload.map((p, i) => (
        <div key={i} className="flex items-center gap-1.5">
          <span
            className="h-2 w-2 rounded-full"
            style={{ background: p.color }}
          />
          {p.value}
        </div>
      ))}
    </div>
  )
}
