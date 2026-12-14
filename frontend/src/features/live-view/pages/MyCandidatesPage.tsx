import { useMe } from '@/features/accounts/api'
import { useMyLiveView } from '../api'
import { MyVisitsTable } from '../components/MyVisitsTable'

export default function MyCandidatesPage() {
  const { data: me } = useMe()
  const { data, isPending, isError } = useMyLiveView()

  if (!me) return null
  if (isPending) return <p className="text-sm text-neutral-500">Loading…</p>
  if (isError) return <p className="text-sm">Could not load your candidates.</p>

  return (
    <div className="mx-auto max-w-5xl space-y-4">
      <h1 className="text-xl font-semibold">My candidates</h1>
      {data.waiting.length + data.in_interview.length === 0 ? (
        <p className="text-sm text-neutral-500">No candidates are assigned to you right now.</p>
      ) : (
        <MyVisitsTable data={data} timeZone={me.office_time_zone} />
      )}
    </div>
  )
}
