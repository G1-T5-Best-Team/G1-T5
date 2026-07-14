import { QueryClient } from '@tanstack/react-query'

/**
 * Shared QueryClient.
 *
 * Notes:
 *  - Mutations (upload, chat) opt out of retries — they're slow LLM calls and
 *    shouldn't auto-refire. Each hook sets its own retry policy.
 *  - Dashboard polling is driven by `refetchInterval` on the hook, not here.
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: 0,
    },
  },
})
