import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Outcome } from '@/features/checkout/api'
import { apiFetch } from '@/lib/api'

export type { Outcome }

export const OUTCOME_LABELS: Record<Outcome, string> = {
  finished_within_limit: 'Finished within the 2 hours',
  finished_during_extension: 'Finished during an extension',
  auto_checkout_after_second_extension: 'Checked out automatically after the second extension',
  left_before_interview: 'Left before the interview started',
}

export interface VisitRow {
  id: number
  status: 'waiting' | 'in_interview' | 'checked_out'
  candidate_email: string
  candidate_name: string
  candidate_phone: string
  role: string
  checked_in_at: string
  checked_in_by: { id: number; name: string }
  interviewer: { id: number; name: string; is_active: boolean } | null
  interview_started_at: string | null
  limit_at: string | null
  extensions_used: number
  reminders: { number: number; attempted_at: string; status: 'sent' | 'failed' }[]
  checked_out_at: string | null
  checked_out_by: { id: number; name: string; role: 'admin' | 'ta' | 'interviewer' } | null
  checked_out_by_system: boolean
  outcome: Outcome | null
  total_interview_time_seconds: number | null
}

/** An interviewer's own row: never the candidate's email or phone. */
export interface MyPastVisitRow {
  id: number
  candidate_name: string
  role: string
  checked_in_at: string
  interview_started_at: string | null
  checked_out_at: string
  extensions_used: number
  outcome: Outcome
  total_interview_time_seconds: number | null
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface HistoryFilters {
  from?: string
  to?: string
  candidate?: string
  interviewer?: string
  role?: string
  outcome?: string
  page?: number
}

/** "?a=1&b=2" from the filters that are set, "" when none are. */
export function queryString(params: Record<string, string | number | undefined>) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') search.set(key, String(value))
  }
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function useVisitHistory(filters: HistoryFilters) {
  return useQuery({
    queryKey: ['history', 'visits', filters],
    queryFn: () => apiFetch<Page<VisitRow>>(`/visits/history${queryString({ ...filters })}`),
    placeholderData: (previous) => previous,
  })
}

export function useCandidateVisits(email: string) {
  return useQuery({
    queryKey: ['history', 'candidate', email],
    queryFn: () =>
      apiFetch<{ candidate_email: string; items: VisitRow[] }>(
        `/candidates/${encodeURIComponent(email)}/visits`,
      ),
  })
}

export function useInterviewerVisits(id: string | undefined, from?: string, to?: string) {
  return useQuery({
    queryKey: ['history', 'interviewer', id, from, to],
    enabled: Boolean(id),
    queryFn: () =>
      apiFetch<{
        interviewer: { id: number; name: string; is_active: boolean }
        items: VisitRow[]
      }>(`/interviewers/${id}/visits${queryString({ from, to })}`),
  })
}

export function useMyPastVisits(from?: string, to?: string, page = 1) {
  return useQuery({
    queryKey: ['history', 'mine', from, to, page],
    queryFn: () =>
      apiFetch<Page<MyPastVisitRow>>(`/me/past-visits${queryString({ from, to, page })}`),
    placeholderData: (previous) => previous,
  })
}

export interface VisitEdit {
  candidate_name?: string
  candidate_phone?: string
  role?: string
  interviewer_id?: number
}

export function useEditVisit() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, ...body }: VisitEdit & { id: number }) =>
      apiFetch<VisitRow>(`/visits/${id}`, { method: 'PATCH', body }),
    // An edit shows everywhere: every history list and the live view.
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['history'] })
      void queryClient.invalidateQueries({ queryKey: ['live-view'] })
    },
  })
}
