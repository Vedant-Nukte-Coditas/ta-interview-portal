import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Input } from '@/components/ui/input'
import { useMe } from '@/features/accounts/api'
import { useLiveView } from '../api'
import { InInterviewTable } from '../components/InInterviewTable'
import { VisitActions } from '../components/VisitActions'
import { WaitingTable } from '../components/WaitingTable'

/** Interviewers have their own page; this one is for TA members and admins. */
export default function LiveViewPage() {
  const { data: me } = useMe()
  if (me?.role === 'interviewer') return <Navigate to="/my-candidates" replace />
  return <TaLiveView />
}

function TaLiveView() {
  const { data: me } = useMe()
  const { data, isPending, isError } = useLiveView()
  const [query, setQuery] = useState('')

  if (!me) return null
  if (isPending) return <p className="text-sm text-neutral-500">Loading…</p>
  if (isError) return <p className="text-sm">Could not load the live view.</p>

  const needle = query.trim().toLowerCase()
  const matches = (e: {
    candidate_name: string
    candidate_email: string
    candidate_phone: string
    role: string
  }) =>
    !needle ||
    [e.candidate_name, e.candidate_email, e.candidate_phone, e.role].some((v) =>
      v.toLowerCase().includes(needle),
    )
  const waiting = data.waiting.filter(matches)
  const inInterview = data.in_interview.filter(matches)

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-xl font-semibold">Live view</h1>
        <Input
          className="max-w-xs"
          placeholder="Search name, email, phone or role"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <section className="space-y-2 rounded-md border p-4">
        <h2 className="font-medium">Waiting ({waiting.length})</h2>
        {waiting.length === 0 ? (
          <p className="text-sm text-neutral-500">Nobody is waiting.</p>
        ) : (
          <WaitingTable
            entries={waiting}
            timeZone={me.office_time_zone}
            renderActions={(entry) => <VisitActions status="waiting" entry={entry} />}
          />
        )}
      </section>

      <section className="space-y-2 rounded-md border p-4">
        <h2 className="font-medium">In interview ({inInterview.length})</h2>
        {inInterview.length === 0 ? (
          <p className="text-sm text-neutral-500">No interviews in progress.</p>
        ) : (
          <InInterviewTable
            entries={inInterview}
            serverNow={data.server_now}
            timeZone={me.office_time_zone}
            renderActions={(entry) => <VisitActions status="in_interview" entry={entry} />}
          />
        )}
      </section>
    </div>
  )
}
