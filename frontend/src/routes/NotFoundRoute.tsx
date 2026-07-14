import { Link } from 'react-router-dom'
import { FileQuestion, Home } from 'lucide-react'

import { Button } from '@/components/ui/button'

export function NotFoundRoute() {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-4 p-8">
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-surface-2 text-ink-faint">
        <FileQuestion className="h-7 w-7" />
      </div>
      <div className="text-center">
        <h1 className="text-xl font-semibold text-ink">404 — Not found</h1>
        <p className="mt-2 text-sm text-ink-muted">
          This page doesn't exist. Head back to the dashboard.
        </p>
      </div>
      <Link to="/">
        <Button variant="default" className="gap-2">
          <Home className="h-3.5 w-3.5" />
          Dashboard
        </Button>
      </Link>
    </div>
  )
}
