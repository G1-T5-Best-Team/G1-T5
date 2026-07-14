import { Outlet } from 'react-router-dom'

import { Sidebar } from './Sidebar'

/**
 * AppShell — the root layout: fixed sidebar on the left, scrollable main
 * content area (where route pages render via <Outlet />).
 *
 * The sidebar is always visible on desktop; on narrow viewports the
 * meeting list collapses and the upload zone moves into the header (handled
 * via CSS media queries + a responsive toggle — for now, the layout stays
 * desktop-first since this is an executive tool).
 */
export function AppShell() {
  return (
    <div className="flex h-full overflow-hidden bg-canvas">
      <Sidebar />
      <main className="relative flex-1 overflow-y-auto overflow-x-hidden">
        <Outlet />
      </main>
    </div>
  )
}
