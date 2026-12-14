import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { formatOfficeDateTime } from '@/lib/time'
import { OUTCOME_LABELS, type VisitRow } from '../api'
import { checkedOutByLabel, formatDuration } from '../format'

export function VisitTable({
  rows,
  timeZone,
  onOpen,
}: {
  rows: VisitRow[]
  timeZone: string
  onOpen: (row: VisitRow) => void
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Candidate</TableHead>
          <TableHead>Role</TableHead>
          <TableHead>Interviewer</TableHead>
          <TableHead>Checked in</TableHead>
          <TableHead>Outcome</TableHead>
          <TableHead>Interview time</TableHead>
          <TableHead>Checked out by</TableHead>
          <TableHead />
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((r) => (
          <TableRow key={r.id}>
            <TableCell>
              <Link
                className="font-medium underline"
                to={`/history/candidates/${encodeURIComponent(r.candidate_email)}`}
              >
                {r.candidate_name}
              </Link>
              <div className="text-xs text-neutral-500">{r.candidate_email}</div>
            </TableCell>
            <TableCell>{r.role}</TableCell>
            <TableCell>{r.interviewer?.name ?? '—'}</TableCell>
            <TableCell>{formatOfficeDateTime(r.checked_in_at, timeZone)}</TableCell>
            <TableCell>
              {r.outcome
                ? OUTCOME_LABELS[r.outcome]
                : r.status === 'waiting'
                  ? 'Waiting'
                  : 'In interview'}
            </TableCell>
            <TableCell>{formatDuration(r.total_interview_time_seconds)}</TableCell>
            <TableCell>{r.checked_out_at ? checkedOutByLabel(r) : '—'}</TableCell>
            <TableCell>
              <Button variant="outline" size="sm" onClick={() => onOpen(r)}>
                Details
              </Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
