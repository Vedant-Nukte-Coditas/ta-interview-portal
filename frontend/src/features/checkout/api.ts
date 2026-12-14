import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { apiFetch } from '@/lib/api'

export type Outcome =
  | 'finished_within_limit'
  | 'finished_during_extension'
  | 'auto_checkout_after_second_extension'
  | 'left_before_interview'

// Never carries the candidate's email or phone, so interviewers receive it too.
export interface CheckoutResult {
  id: number
  checked_out_at: string
  checked_out_by: { id: number; name: string } | null
  checked_out_by_system: boolean
  outcome: Outcome
  /** ISO 8601 duration such as "P0DT01H42M10S", or null when they left before the interview. */
  total_interview_time: string | null
}

function useCloseVisit(action: 'checkout' | 'finish') {
  const queryClient = useQueryClient()
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ['live-view'] })
    void queryClient.invalidateQueries({ queryKey: ['visits'] })
  }
  return useMutation({
    mutationFn: (visitId: number) =>
      apiFetch<CheckoutResult>(`/visits/${visitId}/${action}`, { method: 'POST' }),
    onSuccess: refresh,
    onError: (error) => {
      toast.error(error.message) // e.g. 409 "This visit is already checked out."
      refresh() // the list is out of date: someone else closed it
    },
  })
}

/** TA members and admins check a candidate out (waiting or in interview). */
export const useCheckoutVisit = () => useCloseVisit('checkout')

/** An interviewer marks their own in-interview visit finished. */
export const useFinishVisit = () => useCloseVisit('finish')
