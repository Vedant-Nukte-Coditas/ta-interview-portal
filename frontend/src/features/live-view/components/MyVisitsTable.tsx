import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { CheckoutButton } from '@/features/checkout/components/CheckoutButton'
import { formatOfficeTime } from '@/lib/time'
import type { MyLiveView } from '../api'
import { TimeRemaining } from './TimeRemaining'

/** An interviewer's own candidates. No email or phone: the API never sends them. */
export function MyVisitsTable({ data, timeZone }: { data: MyLiveView; timeZone: string }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Candidate</TableHead>
          <TableHead>Role</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Checked in</TableHead>
          <TableHead>Started</TableHead>
          <TableHead>Time remaining</TableHead>
          <TableHead>Extensions</TableHead>
          <TableHead />
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.waiting.map((e) => (
          <TableRow key={e.id}>
            <TableCell className="font-medium">{e.candidate_name}</TableCell>
            <TableCell>{e.role}</TableCell>
            <TableCell>Waiting</TableCell>
            <TableCell>{formatOfficeTime(e.checked_in_at, timeZone)}</TableCell>
            <TableCell />
            <TableCell />
            <TableCell />
            <TableCell />
          </TableRow>
        ))}
        {data.in_interview.map((e) => (
          <TableRow key={e.id}>
            <TableCell className="font-medium">{e.candidate_name}</TableCell>
            <TableCell>{e.role}</TableCell>
            <TableCell>In interview</TableCell>
            <TableCell>{formatOfficeTime(e.checked_in_at, timeZone)}</TableCell>
            <TableCell>{formatOfficeTime(e.interview_started_at, timeZone)}</TableCell>
            <TableCell>
              <TimeRemaining limitAt={e.limit_at} serverNow={data.server_now} />
            </TableCell>
            <TableCell>{e.extensions_used} of 2</TableCell>
            <TableCell>
              <CheckoutButton
                mode="finish"
                visit={{ id: e.id, candidate_name: e.candidate_name, status: 'in_interview' }}
              />
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
