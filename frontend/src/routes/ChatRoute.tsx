import { useCallback, useEffect, useRef, useState } from 'react'
import { Sparkles, Send, Trash2 } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { BlockRenderer } from '@/components/blocks/BlockRenderer'
import { Citations } from '@/components/blocks/Citations'
import { cn } from '@/lib/utils'
import { useSendChat } from '@/api/queries'
import type { Block, ChatResponse, Citation } from '@/api/types'

/* ---------- Types ---------- */

interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  blocks?: Block[]
  citations?: Citation[]
  timestamp: number
}

/* ---------- Component ---------- */

export function ChatRoute() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [sessionId, setSessionId] = useState<number | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const [userScrolledUp, setUserScrolledUp] = useState(false)
  const sendChat = useSendChat()

  // Auto-scroll to bottom when a new message arrives
  useEffect(() => {
    if (!userScrolledUp) {
      scrollRef.current?.scrollTo({
        top: scrollRef.current.scrollHeight,
        behavior: 'smooth',
      })
    }
  }, [messages, userScrolledUp])

  // Track whether the user has scrolled up (so we don't steal their position)
  const handleScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    const el = e.currentTarget
    const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 60
    setUserScrolledUp(!atBottom)
  }, [])

  const scrollToBottom = useCallback(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: 'smooth',
    })
    setUserScrolledUp(false)
  }, [])

  // Send a message
  const handleSend = useCallback(() => {
    const trimmed = input.trim()
    if (!trimmed || sendChat.isPending) return

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: trimmed,
      timestamp: Date.now(),
    }
    setMessages((prev) => [...prev, userMsg])
    setInput('')

    sendChat.mutate(
      { session_id: sessionId, message: trimmed },
      {
        onSuccess: (res: ChatResponse) => {
          setSessionId(res.session_id)
          const assistantMsg: ChatMessage = {
            id: crypto.randomUUID(),
            role: 'assistant',
            content: res.answer,
            blocks: res.blocks.length > 0 ? res.blocks : undefined,
            citations: res.citations.length > 0 ? res.citations : undefined,
            timestamp: Date.now(),
          }
          setMessages((prev) => [...prev, assistantMsg])
        },
        onError: (err) => {
          toast.error('Chat failed', {
            description: err instanceof Error ? err.message : String(err),
          })
        },
      },
    )
  }, [input, sendChat, sessionId])

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault()
        handleSend()
      }
    },
    [handleSend],
  )

  const handleClear = useCallback(() => {
    setMessages([])
    setSessionId(null)
  }, [])

  const isEmpty = messages.length === 0

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <header className="shrink-0 border-b border-hair px-8 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-lg font-bold tracking-tight text-ink">Ask</h1>
            <p className="mt-0.5 text-xs text-ink-faint">
              Questions over all your meeting transcripts — with citations.
            </p>
          </div>
          {messages.length > 0 && (
            <Button
              variant="ghost"
              size="sm"
              className="gap-1.5 text-ink-faint"
              onClick={handleClear}
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear
            </Button>
          )}
        </div>
      </header>

      {/* Messages area */}
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="relative flex-1 overflow-y-auto"
      >
        {isEmpty ? (
          <EmptyChat onExample={(msg) => { setInput(msg) }} />
        ) : (
          <div className="mx-auto max-w-3xl space-y-6 px-8 py-6">
            {messages.map((msg) => (
              <Message key={msg.id} message={msg} />
            ))}
            {sendChat.isPending && <ThinkingIndicator />}
          </div>
        )}
      </div>

      {/* Jump to bottom */}
      {userScrolledUp && !isEmpty && (
        <button
          onClick={scrollToBottom}
          className="absolute bottom-24 left-1/2 z-10 -translate-x-1/2 rounded-full border border-hair-strong bg-surface-2 px-3 py-1.5 text-xs font-medium text-ink-muted shadow-pop transition-colors hover:bg-surface-3"
        >
          ↓ Latest
        </button>
      )}

      {/* Composer */}
      <div className="shrink-0 border-t border-hair px-8 py-4">
        <div className="mx-auto max-w-3xl">
          <div className="flex items-end gap-3 rounded-xl border border-hair bg-surface p-3 transition-colors focus-within:border-accent/50">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about any meeting…"
              rows={1}
              className="flex-1 resize-none bg-transparent text-sm text-ink placeholder:text-ink-faint focus:outline-none"
              style={{ minHeight: '24px', maxHeight: '120px' }}
              onInput={(e) => {
                const el = e.currentTarget
                el.style.height = 'auto'
                el.style.height = Math.min(el.scrollHeight, 120) + 'px'
              }}
              disabled={sendChat.isPending}
            />
            <Button
              size="icon-sm"
              onClick={handleSend}
              disabled={!input.trim() || sendChat.isPending}
              aria-label="Send message"
              className="shrink-0"
            >
              <Send className="h-3.5 w-3.5" />
            </Button>
          </div>
          <p className="mt-1.5 text-center text-[10px] text-ink-faint">
            Press Enter to send · Shift+Enter for a new line
          </p>
        </div>
      </div>
    </div>
  )
}

/* ---------- Sub-components ---------- */

function Message({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user'

  return (
    <div className={cn('flex gap-3', isUser ? 'justify-end' : 'justify-start')}>
      {!isUser && (
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-soft text-[10px] font-bold text-accent">
          ◆
        </div>
      )}
      <div
        className={cn(
          'max-w-[80%] rounded-xl px-4 py-3',
          isUser
            ? 'bg-accent text-canvas'
            : 'border border-hair bg-surface',
        )}
      >
        {/* Text answer — markdown for assistant, plain for user */}
        <div className={cn('text-sm leading-relaxed', isUser ? '' : 'prose-syn')}>
          {isUser ? (
            <p>{message.content}</p>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          )}
        </div>

        {/* Visualization blocks */}
        {message.blocks && message.blocks.length > 0 && (
          <div className="mt-4 space-y-4">
            {message.blocks.map((block, i) => (
              <div key={`${block.type}-${block.title}-${i}`}>
                <BlockRenderer block={block} />
              </div>
            ))}
          </div>
        )}

        {/* Citations */}
        {message.citations && message.citations.length > 0 && (
          <div className="mt-3">
            <Citations citations={message.citations} />
          </div>
        )}
      </div>
    </div>
  )
}

function ThinkingIndicator() {
  return (
    <div className="flex gap-3">
      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-soft text-[10px] font-bold text-accent">
        ◆
      </div>
      <div className="flex items-center gap-2 rounded-xl border border-hair bg-surface px-4 py-3">
        <div className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-accent" style={{ animation: 'blink 1.4s infinite 0s' }} />
          <span className="h-2 w-2 rounded-full bg-accent" style={{ animation: 'blink 1.4s infinite 0.2s' }} />
          <span className="h-2 w-2 rounded-full bg-accent" style={{ animation: 'blink 1.4s infinite 0.4s' }} />
        </div>
        <span className="text-xs text-ink-faint">Synapse is thinking…</span>
      </div>
    </div>
  )
}

function EmptyChat({ onExample }: { onExample: (msg: string) => void }) {
  const examples = [
    'What decisions were made in the last meeting?',
    'Who spoke the most across all meetings?',
    'Summarize the key themes from the Q3 kickoff',
  ]

  return (
    <div className="flex h-full flex-col items-center justify-center gap-6 px-8">
      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-surface-2 text-ink-faint">
        <Sparkles className="h-7 w-7" />
      </div>
      <div className="text-center">
        <h2 className="text-lg font-semibold text-ink">
          Ask anything about your meetings
        </h2>
        <p className="mt-2 max-w-md text-sm text-ink-muted">
          Synapse searches across all uploaded transcripts and answers with
          grounded insights and citations.
        </p>
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        {examples.map((ex, i) => (
          <button
            key={i}
            onClick={() => onExample(ex)}
            className="rounded-lg border border-hair bg-surface px-3.5 py-2 text-xs text-ink-muted transition-colors hover:border-accent/40 hover:text-accent"
          >
            {ex}
          </button>
        ))}
      </div>
    </div>
  )
}
