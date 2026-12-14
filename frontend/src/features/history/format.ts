import type { VisitRow } from './api'

const ROLE_LABELS = { admin: 'admin', ta: 'TA member', interviewer: 'interviewer' } as const

/** "1h 42m" for whole seconds, "—" when there is no interview time. */
export function formatDuration(seconds: number | null) {
  if (seconds === null) return '—'
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return h > 0 ? `${h}h ${m}m` : `${m}m`
}

/** "Tess (TA member)", or "system" for the automatic checkout. */
export function checkedOutByLabel(row: Pick<VisitRow, 'checked_out_by' | 'checked_out_by_system'>) {
  if (row.checked_out_by_system) return 'system'
  const who = row.checked_out_by
  return who ? `${who.name} (${ROLE_LABELS[who.role]})` : '—'
}
