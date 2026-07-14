import { AlignLeft } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import { BlockShell } from './BlockShell'
import type { TextBlockT } from '@/api/types'

/**
 * TextBlock — styled markdown prose, for AI-written insights/summaries.
 */
export function TextBlock({ block }: { block: TextBlockT }) {
  return (
    <BlockShell
      title={block.title}
      icon={AlignLeft}
      eyebrow="insight"
      narration={block.narration}
      citations={block.citations}
      bodyClassName="pt-2"
    >
      <div className="prose-syn">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {block.payload.markdown}
        </ReactMarkdown>
      </div>
    </BlockShell>
  )
}
