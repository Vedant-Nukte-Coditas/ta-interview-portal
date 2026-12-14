import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { formatOfficeDateTime } from '@/lib/time'
import { OUTCOME_LABELS, type VisitRow } from '../api'
import { checkedOutByLabel, formatDuration } from '../format'

function Line({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-3 gap-2 py-1 text-sm">
      <dt className="text-neutral-500">{label}</dt>
      <dd className="col-span-2">{children}</dd>
    </div>
  )
}

/** Every recorded field of a visit. Closed visits can be edited from here. */
export function VisitDetailDialog({
  row,
  timeZone,
  onClose,
  onEdit,
}: {
  row: VisitRow | null
  timeZone: string
  onClose: () => void
  onEdit: (row: VisitRow) => void
}) {
  const at = (iso: string | null) => (iso ? formatOfficeDateTime(iso, timeZone) : '—')
  return (
    <Dialog open={row !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[85vh] overflow-auto">
        {row && (
          <>
            <DialogHeader>
              <DialogTitle>{row.candidate_name}</DialogTitle>
            </DialogHeader>
            <dl className="divide-y">
              <Line label="Email">{row.candidate_email}</Line>
              <Line label="Phone">{row.candidate_phone}</Line>
              <Line label="Role">{row.role}</Line>
              <Line label="Checked in">
                {at(row.checked_in_at)} by {row.checked_in_by.name}
              </Line>
              <Line label="Interviewer">
                {row.interviewer
                  ? `${row.interviewer.name}${row.interviewer.is_active ? '' : ' (deactivated)'}`
                  : '—'}
              </Line>
              <Line label="Interview started">{at(row.interview_started_at)}</Line>
              <Line label="Extensions used">{row.extensions_used} of 2</Line>
              <Line label="Reminders">
                {row.reminders.length === 0
                  ? '—'
                  : row.reminders.map((r) => (
                      <div key={r.number}>
                        {r.number}: {at(r.attempted_at)},{' '}
                        {r.status === 'sent' ? 'sent' : 'not delivered'}
                      </div>
                    ))}
              </Line>
              <Line label="Checked out">
                {row.checked_out_at
                  ? `${at(row.checked_out_at)} by ${checkedOutByLabel(row)}`
                  : '—'}
              </Line>
              <Line label="Outcome">{row.outcome ? OUTCOME_LABELS[row.outcome] : '—'}</Line>
              <Line label="Interview time">{formatDuration(row.total_interview_time_seconds)}</Line>
            </dl>
            {row.status === 'checked_out' && (
              <Button variant="outline" onClick={() => onEdit(row)}>
                Edit
              </Button>
            )}
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}
