import { useState } from 'react'
import { buttonVariants } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'
import { useInterviewers, type Interviewer, type PersonRef } from '../api'

/** Pick one active interviewer. A filter box narrows the list by name or email. */
export function InterviewerPicker({
  value,
  onChange,
  disabled,
}: {
  value: PersonRef | null
  onChange: (interviewer: Interviewer) => void
  disabled?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const { data, isPending, isError } = useInterviewers(true)

  const needle = query.trim().toLowerCase()
  const shown = (data ?? []).filter(
    (i) => i.name.toLowerCase().includes(needle) || i.email.includes(needle),
  )

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        setOpen(next)
        if (!next) setQuery('')
      }}
    >
      <PopoverTrigger
        disabled={disabled}
        className={`${buttonVariants({ variant: 'outline' })} w-full justify-between`}
      >
        {value ? value.name : 'Choose an interviewer'}
      </PopoverTrigger>
      <PopoverContent className="w-72 space-y-2 p-2">
        <Input
          autoFocus
          placeholder="Search interviewers"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        {isPending && <p className="p-2 text-sm text-neutral-500">Loading…</p>}
        {isError && <p className="p-2 text-sm">Could not load interviewers.</p>}
        {data && shown.length === 0 && (
          <p className="p-2 text-sm text-neutral-500">No active interviewers found.</p>
        )}
        <ul className="max-h-60 overflow-auto">
          {shown.map((i) => (
            <li key={i.id}>
              <button
                type="button"
                className="flex w-full items-center justify-between rounded px-2 py-1.5 text-left text-sm hover:bg-neutral-100"
                onClick={() => {
                  onChange(i)
                  setOpen(false)
                }}
              >
                <span>{i.name}</span>
                {value?.id === i.id && <span aria-label="selected">✓</span>}
              </button>
            </li>
          ))}
        </ul>
      </PopoverContent>
    </Popover>
  )
}
