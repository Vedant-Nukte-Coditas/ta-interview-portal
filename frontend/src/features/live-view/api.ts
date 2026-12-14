import { useQuery } from '@tanstack/react-query'
import type { PersonRef } from '@/features/checkin/api'
import { apiFetch } from '@/lib/api'

// TA and admin: everything about each open visit.
export interface WaitingEntry {
  id: number
  candidate_name: string
  candidate_email: string
  candidate_phone: string
  role: string
  interviewer: PersonRef | null
  checked_in_at: string
  checked_in_by: PersonRef
}

export interface InInterviewEntry extends WaitingEntry {
  interview_started_at: string
  limit_at: string
  extensions_used: number
  reminder_not_delivered: boolean
}

export interface LiveView {
  server_now: string
  waiting: WaitingEntry[]
  in_interview: InInterviewEntry[]
}

// Interviewer: own visits only, never the candidate's email or phone.
export interface MyWaitingEntry {
  id: number
  candidate_name: string
  role: string
  checked_in_at: string
}

export interface MyInInterviewEntry extends MyWaitingEntry {
  interview_started_at: string
  limit_at: string
  extensions_used: number
}

export interface MyLiveView {
  server_now: string
  waiting: MyWaitingEntry[]
  in_interview: MyInInterviewEntry[]
}

export const LIVE_VIEW_POLL_MS = 3000

/** Every request is a background poll, so an open screen never keeps a session alive. */
export function liveViewQueryOptions<T>() {
  return {
    queryKey: ['live-view'],
    queryFn: () => apiFetch<T>('/live-view', { background: true }),
    refetchInterval: LIVE_VIEW_POLL_MS,
  }
}

/** For TA members and admins. */
export const useLiveView = () => useQuery(liveViewQueryOptions<LiveView>())

/** For interviewers. */
export const useMyLiveView = () => useQuery(liveViewQueryOptions<MyLiveView>())
