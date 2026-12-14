import { Link, useParams } from 'react-router-dom'
import { ApiError } from '@/lib/api'
import { useCandidateVisits } from '../api'
import { VisitList } from '../components/VisitList'

export default function CandidateHistoryPage() {
  const { email = '' } = useParams()
  const { data, isPending, error } = useCandidateVisits(email)

  return (
    <div className="mx-auto max-w-6xl space-y-4">
      <Link to="/history" className="text-sm underline">
        Back to visit history
      </Link>
      <h1 className="text-xl font-semibold">Candidate history</h1>
      <p className="text-sm text-neutral-600">{email}</p>
      {isPending && <p className="text-sm text-neutral-500">Loading…</p>}
      {error instanceof ApiError && error.status === 404 && (
        <p className="text-sm">No candidate has this email.</p>
      )}
      {data && <VisitList rows={data.items} emptyText="No visits." />}
    </div>
  )
}
