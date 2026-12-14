import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { useInterviewers, type Interviewer } from '../api'
import { InterviewerDialog } from '../components/InterviewerDialog'
import { InterviewerTable } from '../components/InterviewerTable'

const FILTERS = [
  { key: 'active', label: 'Active', value: true },
  { key: 'deactivated', label: 'Deactivated', value: false },
  { key: 'all', label: 'All', value: undefined },
] as const

export default function InterviewersPage() {
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>(FILTERS[0])
  const [target, setTarget] = useState<Interviewer | 'new' | null>(null)
  const { data: interviewers, isPending, isError } = useInterviewers(filter.value)

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Interviewers</h1>
        <Button onClick={() => setTarget('new')}>Add interviewer</Button>
      </div>

      <div className="flex gap-2">
        {FILTERS.map((f) => (
          <Button
            key={f.key}
            size="sm"
            variant={f.key === filter.key ? 'default' : 'outline'}
            onClick={() => setFilter(f)}
          >
            {f.label}
          </Button>
        ))}
      </div>

      {isPending && <p className="text-sm text-neutral-500">Loading…</p>}
      {isError && <p className="text-sm">Could not load interviewers.</p>}
      {interviewers && interviewers.length === 0 && (
        <p className="text-sm text-neutral-500">No interviewers here.</p>
      )}
      {interviewers && interviewers.length > 0 && (
        <InterviewerTable interviewers={interviewers} onEdit={setTarget} />
      )}

      <InterviewerDialog target={target} onClose={() => setTarget(null)} />
    </div>
  )
}
