import { useState } from 'react'
import { useMe } from '@/features/accounts/api'
import { formatOfficeTime } from '@/lib/time'
import { AssignInterviewer } from '../components/AssignInterviewer'
import { CheckInForm } from '../components/CheckInForm'
import type { Visit } from '../api'

export default function CheckInPage() {
  const { data: me } = useMe()
  const [visit, setVisit] = useState<Visit | null>(null)

  return (
    <div className="mx-auto max-w-md space-y-6">
      <h1 className="text-xl font-semibold">Check in a candidate</h1>

      {visit && me && (
        <div className="rounded-md border p-4 text-sm" role="status">
          <p className="font-medium">{visit.candidate_name} is checked in and waiting.</p>
          <p>{visit.candidate_email}</p>
          <p>
            {visit.role} · {formatOfficeTime(visit.checked_in_at, me.office_time_zone)} · checked in
            by {visit.checked_in_by.name}
          </p>
          <div className="mt-3">
            <AssignInterviewer visit={visit} onChanged={setVisit} />
          </div>
        </div>
      )}

      <CheckInForm onCheckedIn={setVisit} />
    </div>
  )
}
