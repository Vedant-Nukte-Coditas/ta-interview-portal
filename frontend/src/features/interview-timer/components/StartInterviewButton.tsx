import { Button } from '@/components/ui/button'
import { useStartInterview } from '../api'

/** Start the 2-hour timer on a waiting visit. Module 004 shows this on its waiting rows. */
export function StartInterviewButton({
  visit,
}: {
  visit: { id: number; interviewer: { id: number } | null }
}) {
  const start = useStartInterview()
  const hasInterviewer = visit.interviewer !== null

  return (
    <div className="space-y-1">
      <Button
        size="sm"
        disabled={!hasInterviewer || start.isPending}
        onClick={() => start.mutate(visit.id)}
      >
        Start interview
      </Button>
      {!hasInterviewer && (
        <p className="text-xs text-neutral-500">Record an interviewer before starting.</p>
      )}
      {start.error && <p className="text-sm text-red-600">{start.error.message}</p>}
    </div>
  )
}
