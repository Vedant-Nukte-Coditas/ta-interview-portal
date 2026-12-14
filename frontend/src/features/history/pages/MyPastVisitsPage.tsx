import { useSearchParams } from 'react-router-dom'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useMe } from '@/features/accounts/api'
import { formatOfficeDateTime } from '@/lib/time'
import { OUTCOME_LABELS, useMyPastVisits } from '../api'
import { formatDuration } from '../format'
import { HistoryFilters } from '../components/HistoryFilters'
import { Pager } from '../components/Pager'

/** An interviewer's own finished interviews. No email, phone or edit action. */
export default function MyPastVisitsPage() {
  const { data: me } = useMe()
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const { data, isPending, isError } = useMyPastVisits(
    params.get('from') ?? undefined,
    params.get('to') ?? undefined,
    page,
  )

  if (!me) return null
  const at = (iso: string | null) => (iso ? formatOfficeDateTime(iso, me.office_time_zone) : '—')

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      <h1 className="text-xl font-semibold">My past candidates</h1>
      <HistoryFilters fields={[]} />
      {isPending && <p className="text-sm text-neutral-500">Loading…</p>}
      {isError && <p className="text-sm">Could not load your past candidates.</p>}
      {data && data.items.length === 0 && (
        <p className="text-sm text-neutral-500">No past candidates in this period.</p>
      )}
      {data && data.items.length > 0 && (
        <>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Candidate</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Checked in</TableHead>
                <TableHead>Started</TableHead>
                <TableHead>Checked out</TableHead>
                <TableHead>Extensions</TableHead>
                <TableHead>Outcome</TableHead>
                <TableHead>Interview time</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.items.map((r) => (
                <TableRow key={r.id}>
                  <TableCell className="font-medium">{r.candidate_name}</TableCell>
                  <TableCell>{r.role}</TableCell>
                  <TableCell>{at(r.checked_in_at)}</TableCell>
                  <TableCell>{at(r.interview_started_at)}</TableCell>
                  <TableCell>{at(r.checked_out_at)}</TableCell>
                  <TableCell>{r.extensions_used} of 2</TableCell>
                  <TableCell>{OUTCOME_LABELS[r.outcome]}</TableCell>
                  <TableCell>{formatDuration(r.total_interview_time_seconds)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Pager
            page={data.page}
            total={data.total}
            pageSize={data.page_size}
            onPage={(next) => {
              const search = new URLSearchParams(params)
              search.set('page', String(next))
              setParams(search)
            }}
          />
        </>
      )}
    </div>
  )
}
