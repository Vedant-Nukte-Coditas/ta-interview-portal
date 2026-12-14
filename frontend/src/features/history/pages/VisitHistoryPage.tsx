import { useSearchParams } from 'react-router-dom'
import { useVisitHistory } from '../api'
import { HistoryFilters } from '../components/HistoryFilters'
import { Pager } from '../components/Pager'
import { VisitList } from '../components/VisitList'

export default function VisitHistoryPage() {
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const { data, isPending, isError } = useVisitHistory({
    from: params.get('from') ?? undefined,
    to: params.get('to') ?? undefined,
    candidate: params.get('candidate') ?? undefined,
    interviewer: params.get('interviewer') ?? undefined,
    role: params.get('role') ?? undefined,
    outcome: params.get('outcome') ?? undefined,
    page,
  })

  function goTo(next: number) {
    const search = new URLSearchParams(params)
    search.set('page', String(next))
    setParams(search)
  }

  return (
    <div className="mx-auto max-w-6xl space-y-4">
      <h1 className="text-xl font-semibold">Visit history</h1>
      <HistoryFilters />
      {isPending && <p className="text-sm text-neutral-500">Loading…</p>}
      {isError && <p className="text-sm">Could not load the history. Check the filters.</p>}
      {data && (
        <>
          <p className="text-sm text-neutral-600">
            {data.total} {data.total === 1 ? 'visit' : 'visits'}
          </p>
          <VisitList rows={data.items} emptyText="No visits found." />
          <Pager page={data.page} total={data.total} pageSize={data.page_size} onPage={goTo} />
        </>
      )}
    </div>
  )
}
