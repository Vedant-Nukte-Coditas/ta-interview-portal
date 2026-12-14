import { ApiError } from '@/lib/api'
import { useAssignInterviewer, type Visit } from '../api'
import { InterviewerPicker } from './InterviewerPicker'

/** Record or replace the interviewer on a visit. Used by the check-in page and module 004. */
export function AssignInterviewer({
  visit,
  onChanged,
}: {
  visit: Pick<Visit, 'id' | 'status' | 'interviewer'>
  onChanged?: (visit: Visit) => void
}) {
  const assign = useAssignInterviewer(visit.id)
  const refused = assign.error instanceof ApiError && assign.error.status === 409
  const locked = visit.status !== 'waiting' || refused

  return (
    <div className="space-y-1.5">
      <p className="text-sm">Interviewer: {visit.interviewer?.name ?? 'not recorded yet'}</p>
      <InterviewerPicker
        value={visit.interviewer}
        disabled={locked || assign.isPending}
        onChange={(i) => assign.mutate(i.id, { onSuccess: onChanged })}
      />
      {assign.error && <p className="text-sm text-red-600">{assign.error.message}</p>}
      {visit.status !== 'waiting' && !assign.error && (
        <p className="text-sm text-neutral-500">
          The interviewer cannot be changed after the interview has started.
        </p>
      )}
    </div>
  )
}
