import { createBrowserRouter } from 'react-router-dom'

import { AppShell } from '@/components/layout/AppShell'
import { DashboardRoute } from '@/routes/DashboardRoute'
import { ChatRoute } from '@/routes/ChatRoute'
import { NotFoundRoute } from '@/routes/NotFoundRoute'

/**
 * Route tree:
 *   /                  → DashboardRoute (latest meeting or empty state)
 *   /meetings/:id      → DashboardRoute (specific meeting)
 *   /chat              → ChatRoute
 *   *                  → NotFoundRoute (404)
 */
export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      { index: true, element: <DashboardRoute /> },
      { path: 'meetings/:meetingId', element: <DashboardRoute /> },
      { path: 'chat', element: <ChatRoute /> },
      { path: '*', element: <NotFoundRoute /> },
    ],
  },
])
