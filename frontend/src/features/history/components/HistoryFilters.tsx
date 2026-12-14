import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useInterviewers } from '@/features/checkin/api'
import { OUTCOME_LABELS, type Outcome } from '../api'

type Field = 'candidate' | 'role' | 'outcome' | 'interviewer'
const KEYS = ['from', 'to', 'candidate', 'role', 'outcome', 'interviewer'] as const

const selectClass = 'h-9 w-full rounded-md border bg-transparent px-2 text-sm'

/**
 * Filters kept in the URL's search params, so a filtered list can be shared and survives a
 * reload. Dates are office-time calendar dates, inclusive at both ends.
 */
export function HistoryFilters({
  fields = ['candidate', 'role', 'outcome', 'interviewer'],
}: {
  fields?: Field[]
}) {
  const [params, setParams] = useSearchParams()
  const [draft, setDraft] = useState<Record<string, string>>(() =>
    Object.fromEntries(KEYS.map((k) => [k, params.get(k) ?? ''])),
  )
  const { data: interviewers } = useInterviewers() // active and deactivated
  const set = (key: string, value: string) => setDraft((d) => ({ ...d, [key]: value }))

  function apply(event: FormEvent) {
    event.preventDefault()
    const next = new URLSearchParams()
    for (const key of KEYS) if (draft[key]) next.set(key, draft[key])
    setParams(next) // page is not kept: a new filter starts at page 1
  }

  function clear() {
    setDraft(Object.fromEntries(KEYS.map((k) => [k, ''])))
    setParams(new URLSearchParams())
  }

  return (
    <form onSubmit={apply} className="grid grid-cols-2 items-end gap-3 md:grid-cols-4">
      <div className="space-y-1">
        <Label htmlFor="f-from">From (check-in date)</Label>
        <Input
          id="f-from"
          type="date"
          value={draft.from}
          onChange={(e) => set('from', e.target.value)}
        />
      </div>
      <div className="space-y-1">
        <Label htmlFor="f-to">To</Label>
        <Input id="f-to" type="date" value={draft.to} onChange={(e) => set('to', e.target.value)} />
      </div>
      {fields.includes('candidate') && (
        <div className="space-y-1">
          <Label htmlFor="f-candidate">Candidate</Label>
          <Input
            id="f-candidate"
            placeholder="Name or email"
            value={draft.candidate}
            onChange={(e) => set('candidate', e.target.value)}
          />
        </div>
      )}
      {fields.includes('role') && (
        <div className="space-y-1">
          <Label htmlFor="f-role">Role</Label>
          <Input id="f-role" value={draft.role} onChange={(e) => set('role', e.target.value)} />
        </div>
      )}
      {fields.includes('interviewer') && (
        <div className="space-y-1">
          <Label htmlFor="f-interviewer">Interviewer</Label>
          <select
            id="f-interviewer"
            className={selectClass}
            value={draft.interviewer}
            onChange={(e) => set('interviewer', e.target.value)}
          >
            <option value="">All interviewers</option>
            {interviewers?.map((i) => (
              <option key={i.id} value={i.id}>
                {i.name}
                {i.is_active ? '' : ' (deactivated)'}
              </option>
            ))}
          </select>
        </div>
      )}
      {fields.includes('outcome') && (
        <div className="space-y-1">
          <Label htmlFor="f-outcome">Outcome</Label>
          <select
            id="f-outcome"
            className={selectClass}
            value={draft.outcome}
            onChange={(e) => set('outcome', e.target.value)}
          >
            <option value="">Any outcome</option>
            {(Object.keys(OUTCOME_LABELS) as Outcome[]).map((o) => (
              <option key={o} value={o}>
                {OUTCOME_LABELS[o]}
              </option>
            ))}
          </select>
        </div>
      )}
      <div className="flex gap-2">
        <Button type="submit">Apply</Button>
        <Button type="button" variant="outline" onClick={clear}>
          Clear
        </Button>
      </div>
    </form>
  )
}
