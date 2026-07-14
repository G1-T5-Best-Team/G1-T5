import { Upload } from 'lucide-react'
import { useCallback, useRef, useState } from 'react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useUploadMeeting } from '@/api/queries'

const ACCEPTED = '.txt,.md,.xml,.json'

interface UploadZoneProps {
  /** After successful upload, navigate to this meeting's dashboard. */
  onUploaded?: (meetingId: number) => void
  className?: string
  /** Compact mode for inline placement in the sidebar. */
  compact?: boolean
}

/**
 * UploadZone — drag-and-drop + click-to-browse file upload.
 * Uses XHR via the query hook so we get byte-level progress.
 * Only accepts .txt / .md / .xml / .json (matching backend parsers).
 */
export function UploadZone({
  onUploaded,
  className,
  compact = false,
}: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [progress, setProgress] = useState(0)
  const upload = useUploadMeeting()
  const isUploading = upload.isPending

  const handleFiles = useCallback(
    (files: FileList | null) => {
      if (!files || files.length === 0) return
      const file = files[0]!
      const ext = '.' + (file.name.split('.').pop() ?? '')
      const allowed = ['.txt', '.md', '.xml', '.json']
      if (!allowed.includes(ext.toLowerCase())) {
        toast.error('Unsupported format', {
          description: `Accepted: ${allowed.join(', ')}`,
        })
        return
      }
      setProgress(0)
      upload.mutate(
        { file, onProgress: setProgress },
        {
          onSuccess: (res) => {
            toast.success(`"${res.title}" uploaded`, {
              description: 'Synapse is analyzing the transcript…',
            })
            onUploaded?.(res.meeting_id)
          },
          onError: (err) => {
            toast.error('Upload failed', {
              description: err instanceof Error ? err.message : String(err),
            })
          },
        },
      )
    },
    [upload, onUploaded],
  )

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragging(true)
  }, [])

  const onDragLeave = useCallback(() => setDragging(false), [])

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setDragging(false)
      handleFiles(e.dataTransfer.files)
    },
    [handleFiles],
  )

  const clearInput = useCallback(() => {
    if (inputRef.current) inputRef.current.value = ''
  }, [])

  if (compact) {
    return (
      <>
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          className="hidden"
          onChange={(e) => {
            handleFiles(e.target.files)
            clearInput()
          }}
        />
        <Button
          variant="outline"
          size="sm"
          className="w-full gap-2"
          onClick={() => inputRef.current?.click()}
          disabled={isUploading}
        >
          <Upload className="h-3.5 w-3.5" />
          {isUploading ? `Uploading ${progress}%…` : 'Upload transcript'}
        </Button>
      </>
    )
  }

  return (
    <div
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      className={cn(
        'group relative flex flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed transition-all duration-200',
        dragging
          ? 'border-accent bg-accent-soft'
          : 'border-hair bg-surface hover:border-hair-strong hover:bg-surface-2',
        isUploading && 'pointer-events-none opacity-60',
        className,
      )}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED}
        className="hidden"
        onChange={(e) => {
          handleFiles(e.target.files)
          clearInput()
        }}
      />

      <div
        className={cn(
          'flex h-10 w-10 items-center justify-center rounded-full transition-colors',
          dragging ? 'bg-accent/20 text-accent' : 'bg-surface-2 text-ink-faint group-hover:text-ink-muted',
        )}
      >
        <Upload className="h-4.5 w-4.5" />
      </div>

      <div className="text-center">
        <p className="text-sm font-medium text-ink-muted">
          {isUploading
            ? `Uploading… ${progress}%`
            : dragging
              ? 'Drop your transcript'
              : 'Drop a transcript or click to browse'}
        </p>
        <p className="mt-0.5 text-[11px] text-ink-faint">
          .txt · .md · .xml · .json
        </p>
      </div>

      {/* Progress bar */}
      {isUploading && (
        <div className="absolute bottom-0 left-0 h-0.5 w-full overflow-hidden rounded-b-lg bg-surface-3">
          <div
            className="h-full bg-accent transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
    </div>
  )
}
