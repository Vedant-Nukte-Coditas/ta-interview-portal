import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/lib/api'
import { fetchLastVisit, useCheckIn, type Interviewer, type Visit } from '../api'
import { InterviewerPicker } from './InterviewerPicker'

const schema = z.object({
  email: z.email('Enter a valid email address.'),
  name: z.string().trim().min(1, 'Enter the name.').max(200, 'At most 200 characters.'),
  phone: z.string().trim().min(1, 'Enter the phone number.').max(32, 'At most 32 characters.'),
  role: z.string().trim().min(1, 'Enter the role.').max(200, 'At most 200 characters.'),
})
type FormValues = z.infer<typeof schema>
const FIELDS = ['email', 'name', 'phone', 'role'] as const

export function CheckInForm({ onCheckedIn }: { onCheckedIn: (visit: Visit) => void }) {
  const checkIn = useCheckIn()
  // The interviewer is optional here; it can also be recorded after check-in.
  const [interviewer, setInterviewer] = useState<Interviewer | null>(null)
  const [interviewerError, setInterviewerError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    getValues,
    reset,
    formState: { errors, dirtyFields },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: '', name: '', phone: '', role: '' },
  })

  // A returning candidate: fill name and phone from the last visit, unless already typed.
  async function prefill() {
    const email = getValues('email')
    if (!z.email().safeParse(email).success) return
    const last = await fetchLastVisit(email).catch(() => null)
    if (!last) return
    if (!dirtyFields.name) setValue('name', last.name)
    if (!dirtyFields.phone) setValue('phone', last.phone)
  }

  async function onSubmit(values: FormValues) {
    setInterviewerError(null)
    try {
      onCheckedIn(await checkIn.mutateAsync({ ...values, interviewer_id: interviewer?.id ?? null }))
      reset()
      setInterviewer(null)
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      if (e.status === 409) return setError('email', { message: e.message })
      let placed = false
      const interviewerMessage = e.errors?.interviewer_id?.[0]
      if (interviewerMessage) {
        setInterviewerError(interviewerMessage)
        placed = true
      }
      for (const field of FIELDS) {
        const message = e.errors?.[field]?.[0]
        if (message) {
          setError(field, { message })
          placed = true
        }
      }
      if (!placed) setError('root', { message: e.message })
    }
  }

  const email = register('email')

  return (
    <form className="space-y-4" onSubmit={handleSubmit(onSubmit)}>
      {errors.root && (
        <Alert variant="destructive">
          <AlertDescription>{errors.root.message}</AlertDescription>
        </Alert>
      )}
      <div className="space-y-1.5">
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          autoComplete="off"
          {...email}
          onBlur={(e) => {
            void email.onBlur(e)
            void prefill()
          }}
        />
        {errors.email && <p className="text-sm text-red-600">{errors.email.message}</p>}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="name">Name</Label>
        <Input id="name" autoComplete="off" {...register('name')} />
        {errors.name && <p className="text-sm text-red-600">{errors.name.message}</p>}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="phone">Phone</Label>
        <Input id="phone" type="tel" autoComplete="off" {...register('phone')} />
        {errors.phone && <p className="text-sm text-red-600">{errors.phone.message}</p>}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="role">Role interviewed for</Label>
        <Input id="role" autoComplete="off" {...register('role')} />
        {errors.role && <p className="text-sm text-red-600">{errors.role.message}</p>}
      </div>
      <div className="space-y-1.5">
        <Label>Interviewer (optional)</Label>
        <InterviewerPicker value={interviewer} onChange={setInterviewer} />
        {interviewerError && <p className="text-sm text-red-600">{interviewerError}</p>}
      </div>
      <Button type="submit" disabled={checkIn.isPending}>
        Check in
      </Button>
    </form>
  )
}
