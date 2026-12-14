import { useMutation, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'

export interface StartResult {
  id: number
  interview_started_at: string
  limit_at: string
  extensions_used: number
}

export function useStartInterview() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (visitId: number) =>
      apiFetch<StartResult>(`/visits/${visitId}/start`, { method: 'POST' }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['live-view'] })
      void queryClient.invalidateQueries({ queryKey: ['visits'] })
    },
  })
}
