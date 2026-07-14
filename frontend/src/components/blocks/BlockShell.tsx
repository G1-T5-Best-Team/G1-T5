import type { LucideIcon } from 'lucide-react';
import * as React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

import { cn } from '@/lib/utils';
import { Citations } from './Citations';
import type { Citation } from '@/api/types';

/**
 * BlockShell — the shared chrome for every visualization block.
 * Replaces the 6× copy-pasted card markup in the old viz cards.
 *
 * Layout: header (icon + title) → body (the visual) → optional narration
 * (italic, muted) → optional citations row.
 */
export interface BlockShellProps {
  title: string;
  icon?: LucideIcon;
  /** Optional small label like "bar chart" shown next to the title. */
  eyebrow?: string;
  narration?: string;
  citations?: Citation[];
  /** The visualization itself. */
  children: React.ReactNode;
  className?: string;
  bodyClassName?: string;
  /** Pass false to skip the rise-in entrance animation. */
  animate?: boolean;
}

export function BlockShell({
  title,
  icon: Icon,
  eyebrow,
  narration,
  citations,
  children,
  className,
  bodyClassName,
  animate = true,
}: BlockShellProps) {
  return (
    <article
      className={cn(
        'group relative flex flex-col rounded-lg border border-hair bg-surface shadow-card transition-colors duration-200 hover:border-hair-strong',
        animate && 'animate-rise',
        className,
      )}
    >
      <header className="flex items-start gap-2.5 px-5 pt-4">
        {Icon && (
          <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-accent-soft text-accent">
            <Icon className="h-3.5 w-3.5" />
          </span>
        )}
        <div className="min-w-0 flex-1">
          {eyebrow && (
            <div className="text-[10px] font-medium uppercase tracking-wider text-ink-faint">
              {eyebrow}
            </div>
          )}
          <h3 className="truncate text-sm font-semibold tracking-tight text-ink">{title}</h3>
        </div>
      </header>

      <div className={cn('px-5 py-4', bodyClassName)}>{children}</div>

      {narration && <Narration text={narration} />}

      {citations && citations.length > 0 && (
        <div className="mt-auto px-5 pb-4">
          <Citations citations={citations} />
        </div>
      )}
    </article>
  );
}

/**
 * Narration — the LLM writes markdown here, so render it (the old plain
 * <p> showed literal ** and *). Long narrations collapse behind "Show more"
 * so the visual stays the hero.
 */
const NARRATION_CLAMP_CHARS = 280;

function Narration({ text }: { text: string }) {
  const [expanded, setExpanded] = React.useState(false);
  const clampable = text.length > NARRATION_CLAMP_CHARS;

  return (
    <div className="mx-5 mb-4 border-t border-hair pt-3">
      <div
        className={cn(
          'prose-syn text-[13px] leading-relaxed text-ink-muted',
          clampable &&
            !expanded &&
            'max-h-[6.5rem] overflow-hidden [mask-image:linear-gradient(to_bottom,black_60%,transparent)]',
        )}
      >
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
      </div>
      {clampable && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="mt-1 text-xs font-medium text-accent hover:underline"
        >
          {expanded ? 'Show less' : 'Show more'}
        </button>
      )}
    </div>
  );
}
