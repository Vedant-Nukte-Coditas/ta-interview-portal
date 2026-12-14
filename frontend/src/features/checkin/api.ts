import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, apiFetch } from '@/lib/api'

export interface PersonRef {
  id: number
  name: string
}

export type VisitStatus = 'waiting' | 'in_interview' | 'checked_out'

export interface Visit {
  id: number
  candidate_email: string
  candidate_name: string
  candidate_phone: string
  role: string
  checked_in_at: string
  checked_in_by: PersonRef
  interviewer: PersonRef | null
  status: VisitStatus
}

export interface Interviewer {
  id: number
  name: string
  email: string
  is_active: boolean
  has_password: boolean
}

/** active = true / false filters; leave it out for all interviewers. */
export function useInterviewers(active?: boolean) {
  return useQuery({
    queryKey: ['interviewers', active ?? 'all'],
    queryFn: () =>
      apiFetch<Interviewer[]>(`/interviewers${active === undefined ? '' : `?active=${active}`}`),
  })
}

/** Name and phone from the candidate's latest visit, or null when the email is new. */
export async function fetchLastVisit(email: string) {
  try {
    return await apiFetch<{ name: string; phone: string }>(
      `/candidates/${encodeURIComponent(email.trim().toLowerCase())}/last-visit`,
    )
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) return null
    throw e
  }
}

export interface CheckInBody {
  email: string
  name: string
  phone: string
  role: string
  interviewer_id?: number | null
}

export function useCheckIn() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: CheckInBody) => apiFetch<Visit>('/visits', { method: 'POST', body }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['live-view'] }),
  })
}

export function useAddInterviewer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: { name: string; email: string }) =>
      apiFetch<Interviewer>('/interviewers', { method: 'POST', body }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['interviewers'] }),
  })
}

export function useUpdateInterviewer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, ...body }: { id: number; name?: string; email?: string }) =>
      apiFetch<Interviewer>(`/interviewers/${id}`, { method: 'PATCH', body }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['interviewers'] }),
  })
}

export function useSetInterviewerActive() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, active }: { id: number; active: boolean }) =>
      apiFetch<Interviewer>(`/interviewers/${id}/${active ? 'reactivate' : 'deactivate'}`, {
        method: 'POST',
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['interviewers'] }),
  })
}

export function useAssignInterviewer(visitId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (interviewerId: number) =>
      apiFetch<Visit>(`/visits/${visitId}/interviewer`, {
        method: 'PATCH',
        body: { interviewer_id: interviewerId },
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['visits'] })
      void queryClient.invalidateQueries({ queryKey: ['live-view'] })
    },
  })
}
