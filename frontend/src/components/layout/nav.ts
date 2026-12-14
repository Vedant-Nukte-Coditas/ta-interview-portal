import type { Role } from '@/features/accounts/api'

export interface NavItem {
  to: string
  label: string
  roles: Role[]
}

// Other modules add their entries here. Interviewers see the live view too (own visits only).
export const navItems: NavItem[] = [
  { to: '/check-in', label: 'Check in', roles: ['admin', 'ta'] },
  { to: '/interviewers', label: 'Interviewers', roles: ['admin', 'ta'] },
  { to: '/live-view', label: 'Live view', roles: ['admin', 'ta'] },
  { to: '/my-candidates', label: 'My candidates', roles: ['interviewer'] },
  { to: '/history', label: 'History', roles: ['admin', 'ta'] },
  { to: '/history/interviewers', label: 'Interviewer history', roles: ['admin', 'ta'] },
  { to: '/my/past-visits', label: 'My past candidates', roles: ['interviewer'] },
  { to: '/ta-members', label: 'TA members', roles: ['admin'] },
]
