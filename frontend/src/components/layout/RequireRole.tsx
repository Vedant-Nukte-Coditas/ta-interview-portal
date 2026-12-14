import type { ReactNode } from 'react'
import { useMe, type Role } from '@/features/accounts/api'

/** Hides screens from the wrong role. The API enforces every permission. */
export function RequireRole({ roles, children }: { roles?: Role[]; children: ReactNode }) {
  const { data: me, isPending, isError } = useMe()

  // A 401 is handled by apiFetch, which sends the user to /login?next=...
  if (isPending) return <p className="p-6 text-sm text-neutral-500">Loading…</p>
  if (isError || !me) return <p className="p-6 text-sm">Could not load your account. Try again.</p>
  if (roles && !roles.includes(me.role)) {
    return <p className="p-6 text-sm">You are not allowed to see this page.</p>
  }
  return <>{children}</>
}
