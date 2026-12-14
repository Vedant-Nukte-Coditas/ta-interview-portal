import { useSearchParams } from 'react-router-dom'
import { useInterviewerVisits } from '../api'
import { HistoryFilters } from '../components/HistoryFilters'
import { VisitList } from '../components/VisitList'

export default function InterviewerHistoryPage() {
  const [params] = useSearchParams()
  const id = params.get('interviewer') ?? undefined
  const { data, isPending, isError } = useInterviewerVisits(
    id,
    params.get('from') ?? undefined,
    params.get('to') ?? undefined,
  )

  return (
    <div className="mx-auto max-w-6xl space-y-4">
      <h1 className="text-xl font-semibold">Interviewer history</h1>
      <HistoryFilters fields={['interviewer']} />
      {!id && <p className="text-sm text-neutral-500">Choose an interviewer and a day or range.</p>}
      {id && isPending && <p className="text-sm text-neutral-500">Loading…</p>}
      {id && isError && <p className="text-sm">Could not load this interviewer's visits.</p>}
      {data && (
        <>
          <p className="text-sm text-neutral-600">
            {data.interviewer.name}
            {data.interviewer.is_active ? '' : ' (deactivated)'}: {data.items.length}{' '}
            {data.items.length === 1 ? 'interview' : 'interviews'}
          </p>
          <VisitList
            rows={data.items}
            emptyText="This interviewer took no interviews in this period."
          />
        </>
      )}
    </div>
  )
}
