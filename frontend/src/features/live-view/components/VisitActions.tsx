import { AssignInterviewer } from '@/features/checkin/components/AssignInterviewer'
import { CheckoutButton } from '@/features/checkout/components/CheckoutButton'
import { StartInterviewButton } from '@/features/interview-timer/components/StartInterviewButton'
import type { InInterviewEntry, WaitingEntry } from '../api'

/** What a TA member or admin can do to a visit. Each action refreshes the live view on success. */
export function VisitActions(
  props:
    | { status: 'waiting'; entry: WaitingEntry }
    | { status: 'in_interview'; entry: InInterviewEntry },
) {
  const { entry } = props
  const visit = { id: entry.id, candidate_name: entry.candidate_name, status: props.status }

  if (props.status === 'in_interview') return <CheckoutButton visit={visit} />

  return (
    <div className="flex flex-wrap items-start gap-2">
      <div className="w-52">
        <AssignInterviewer visit={{ ...visit, interviewer: entry.interviewer }} />
      </div>
      <StartInterviewButton visit={{ id: entry.id, interviewer: entry.interviewer }} />
      <CheckoutButton visit={visit} />
    </div>
  )
}
