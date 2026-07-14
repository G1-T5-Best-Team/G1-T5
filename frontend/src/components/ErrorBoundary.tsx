import { Component, type ErrorInfo, type ReactNode } from 'react'
import { AlertTriangle, RotateCcw } from 'lucide-react'

import { Button } from '@/components/ui/button'

interface Props {
  children: ReactNode
}

interface State {
  error: Error | null
}

/**
 * Root-level error boundary. Catches any unhandled render crash so the user
 * sees a tasteful recovery screen instead of a white page.
 */
export class ErrorBoundary extends Component<Props, State> {
  override state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  override componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('[ErrorBoundary]', error, info.componentStack)
  }

  override render() {
    if (this.state.error) {
      return (
        <div className="flex h-full flex-col items-center justify-center gap-4 bg-canvas p-8">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-danger-soft text-danger">
            <AlertTriangle className="h-6 w-6" />
          </div>
          <div className="max-w-md text-center">
            <h1 className="text-lg font-semibold text-ink">
              Something went wrong
            </h1>
            <p className="mt-2 text-sm text-ink-muted">
              {this.state.error.message}
            </p>
          </div>
          <Button
            variant="default"
            className="gap-2"
            onClick={() => {
              this.setState({ error: null })
              window.location.reload()
            }}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reload
          </Button>
        </div>
      )
    }
    return this.props.children
  }
}
