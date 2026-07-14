import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

/** Tailwind-aware className combiner. */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

/**
 * Format an ISO timestamp (from the backend — `datetime.utcnow().isoformat()`,
 * no timezone) as a short relative string: "just now", "3m ago", "2h ago",
 * "5d ago", or a locale date for older.
 */
export function formatRelative(iso: string): string {
  const then = new Date(iso + (iso.endsWith('Z') ? '' : 'Z')).getTime()
  if (Number.isNaN(then)) return '—'
  const diff = Date.now() - then
  const sec = Math.round(diff / 1000)
  if (sec < 45) return 'just now'
  const min = Math.round(sec / 60)
  if (min < 60) return `${min}m ago`
  const hr = Math.round(min / 60)
  if (hr < 24) return `${hr}h ago`
  const day = Math.round(hr / 24)
  if (day < 7) return `${day}d ago`
  return new Date(then).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
  })
}

/** Full timestamp for tooltips: "Jul 13, 2026, 6:52 PM". */
export function formatAbsolute(iso: string): string {
  const then = new Date(iso + (iso.endsWith('Z') ? '' : 'Z')).getTime()
  if (Number.isNaN(then)) return '—'
  return new Date(then).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

/** Compact number formatting: 1200 → "1.2k", 1250000 → "1.25M". */
export function formatCompact(n: number): string {
  return new Intl.NumberFormat(undefined, {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

/** Turn a filename into a human-ish title (strip extension, swap separators). */
export function titleFromFilename(name: string): string {
  const base = name.replace(/\.[^.]+$/, '')
  return base
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

/** Initials from a speaker label, tolerating "Speaker 1" / "Jane Doe". */
export function initials(label: string): string {
  const cleaned = label.replace(/^speaker\s+/i, '').trim()
  if (/^\d+$/.test(cleaned)) return `S${cleaned}`
  const parts = cleaned.split(/\s+/).filter(Boolean)
  if (parts.length === 0) return '??'
  if (parts.length === 1) return parts[0]!.slice(0, 2).toUpperCase()
  return (parts[0]![0]! + parts[parts.length - 1]![0]!).toUpperCase()
}
