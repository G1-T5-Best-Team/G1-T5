import { cn } from '@/lib/utils'

/**
 * The Synapse diamond — an SVG glyph with a soft cyan glow.
 * Purely decorative; the wordmark is rendered next to it in the consumer.
 */
export function BrandMark({
  className,
  glow = true,
}: {
  className?: string
  glow?: boolean
}) {
  return (
    <span
      className={cn('relative inline-flex', className)}
      aria-hidden="true"
    >
      {glow && (
        <span
          className="absolute inset-0 rounded-full blur-md"
          style={{ background: 'var(--color-accent)', opacity: 0.25 }}
        />
      )}
      <svg
        viewBox="0 0 24 24"
        fill="none"
        className="relative h-full w-full"
        style={{ filter: glow ? 'drop-shadow(0 0 6px var(--color-accent-ring))' : undefined }}
      >
        <path
          d="M12 2 L22 12 L12 22 L2 12 Z"
          stroke="url(#syn-grad)"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
        <path
          d="M12 7 L17 12 L12 17 L7 12 Z"
          fill="url(#syn-grad)"
          opacity="0.9"
        />
        <defs>
          <linearGradient id="syn-grad" x1="2" y1="2" x2="22" y2="22">
            <stop stopColor="var(--color-accent)" />
            <stop offset="1" stopColor="var(--color-accent-strong)" />
          </linearGradient>
        </defs>
      </svg>
    </span>
  )
}
