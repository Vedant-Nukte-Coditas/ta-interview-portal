import type { ReactNode } from 'react'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { formatOfficeTime } from '@/lib/time'
import type { WaitingEntry } from '../api'

export function WaitingTable({
  entries,
  timeZone,
  renderActions,
}: {
  entries: WaitingEntry[]
  timeZone: string
  renderActions: (entry: WaitingEntry) => ReactNode
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Candidate</TableHead>
          <TableHead>Role</TableHead>
          <TableHead>Interviewer</TableHead>
          <TableHead>Checked in</TableHead>
          <TableHead>Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {entries.map((e) => (
          <TableRow key={e.id}>
            <TableCell>
              <div className="font-medium">{e.candidate_name}</div>
              <div className="text-xs text-neutral-500">
                {e.candidate_email} · {e.candidate_phone}
              </div>
            </TableCell>
            <TableCell>{e.role}</TableCell>
            <TableCell>{e.interviewer ? e.interviewer.name : 'None recorded'}</TableCell>
            <TableCell>{formatOfficeTime(e.checked_in_at, timeZone)}</TableCell>
            <TableCell>{renderActions(e)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
