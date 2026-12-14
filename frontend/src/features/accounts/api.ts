import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError, apiFetch } from '@/lib/api'

export type Role = 'admin' | 'ta' | 'interviewer'

export interface Me {
  id: number
  name: string
  email: string
  role: Role
  office_time_zone: string
}

export function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: () => apiFetch<Me>('/auth/me'),
    retry: false,
    staleTime: 5 * 60 * 1000,
  })
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: { email: string; password: string }) =>
      apiFetch<Me>('/auth/login', { method: 'POST', body }),
    onSuccess: (me) => queryClient.setQueryData(['me'], me),
  })
}

export interface TaMember {
  id: number
  name: string
  email: string
  is_active: boolean
  has_password: boolean
  created_at: string
}

export function useTaMembers() {
  return useQuery({
    queryKey: ['ta-members'],
    queryFn: () => apiFetch<TaMember[]>('/ta-members'),
  })
}

export function useAddTaMember() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: { name: string; email: string }) =>
      apiFetch<TaMember>('/ta-members', { method: 'POST', body }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ta-members'] }),
  })
}

export function useSetTaMemberActive() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, active }: { id: number; active: boolean }) =>
      apiFetch<TaMember>(`/ta-members/${id}/${active ? 'reactivate' : 'deactivate'}`, {
        method: 'POST',
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ta-members'] }),
  })
}

export function usePasswordSet() {
  return useMutation({
    mutationFn: (body: { uid: string; token: string; new_password: string }) =>
      apiFetch<{ detail: string }>('/auth/password-set', { method: 'POST', body }),
  })
}

export function usePasswordReset() {
  return useMutation({
    mutationFn: (body: { email: string }) =>
      apiFetch<{ detail: string }>('/auth/password-reset', { method: 'POST', body }),
  })
}

/** Admin sends a reset link to an account (also used by the module 001 interviewer list). */
export function useSendReset() {
  return useMutation({
    mutationFn: (accountId: number) =>
      apiFetch(`/accounts/${accountId}/send-reset`, { method: 'POST' }),
  })
}

export function useResendInvite() {
  return useMutation({
    mutationFn: (accountId: number) =>
      apiFetch(`/accounts/${accountId}/resend-invite`, { method: 'POST' }),
  })
}

export function useLogout() {
  return useMutation({
    // A 401 means the session had already ended, which is the same as being logged out.
    mutationFn: () =>
      apiFetch('/auth/logout', { method: 'POST', redirectOn401: false }).catch((e) => {
        if (!(e instanceof ApiError && e.status === 401)) throw e
      }),
    // A full page load drops every cached query and fetches a fresh CSRF cookie.
    onSettled: () => location.assign('/login'),
  })
}
