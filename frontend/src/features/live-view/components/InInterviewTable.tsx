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
import type { InInterviewEntry } from '../api'
import { TimeRemaining } from './TimeRemaining'

export function InInterviewTable({
  entries,
  serverNow,
  timeZone,
  renderActions,
}: {
  entries: InInterviewEntry[]
  serverNow: string
  timeZone: string
  renderActions: (entry: InInterviewEntry) => ReactNode
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Candidate</TableHead>
          <TableHead>Role</TableHead>
          <TableHead>Interviewer</TableHead>
          <TableHead>Started</TableHead>
          <TableHead>Time remaining</TableHead>
          <TableHead>Extensions</TableHead>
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
            <TableCell>{e.interviewer?.name}</TableCell>
            <TableCell>{formatOfficeTime(e.interview_started_at, timeZone)}</TableCell>
            <TableCell>
              <TimeRemaining limitAt={e.limit_at} serverNow={serverNow} />
            </TableCell>
            <TableCell className="space-x-1">
              <span className="rounded bg-neutral-100 px-2 py-0.5 text-xs">
                {e.extensions_used} of 2
              </span>
              {e.reminder_not_delivered && (
                <span className="rounded bg-red-100 px-2 py-0.5 text-xs text-red-700">
                  Reminder not delivered
                </span>
              )}
            </TableCell>
            <TableCell>{renderActions(e)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
