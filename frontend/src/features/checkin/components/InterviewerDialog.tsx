import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/lib/api'
import { useAddInterviewer, useUpdateInterviewer, type Interviewer } from '../api'

const schema = z.object({
  name: z.string().trim().min(1, 'Enter a name.').max(200, 'At most 200 characters.'),
  email: z.email('Enter a valid email address.'),
})
type FormValues = z.infer<typeof schema>

/** target: an interviewer to edit, 'new' to add one, null when closed. */
export function InterviewerDialog({
  target,
  onClose,
}: {
  target: Interviewer | 'new' | null
  onClose: () => void
}) {
  return (
    <Dialog open={target !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {target && (
          <InterviewerForm
            key={target === 'new' ? 'new' : target.id}
            target={target}
            onDone={onClose}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function InterviewerForm({ target, onDone }: { target: Interviewer | 'new'; onDone: () => void }) {
  const add = useAddInterviewer()
  const update = useUpdateInterviewer()
  const existing = target === 'new' ? null : target
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { name: existing?.name ?? '', email: existing?.email ?? '' },
  })

  async function onSubmit(values: FormValues) {
    try {
      if (!existing) {
        await add.mutateAsync(values)
      } else {
        const changes: { name?: string; email?: string } = {}
        if (values.name.trim() !== existing.name) changes.name = values.name
        if (values.email.toLowerCase() !== existing.email) changes.email = values.email
        if (Object.keys(changes).length) await update.mutateAsync({ id: existing.id, ...changes })
      }
      onDone()
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      if (e.status === 409) return setError('email', { message: e.message })
      const name = e.errors?.name?.[0]
      const email = e.errors?.email?.[0]
      if (name) setError('name', { message: name })
      if (email) setError('email', { message: email })
      if (!name && !email) setError('root', { message: e.message })
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>{existing ? 'Edit interviewer' : 'Add interviewer'}</DialogTitle>
        <DialogDescription>
          {existing
            ? 'A changed email becomes their login. Unused invite links to the old email stop working.'
            : 'They get an email with a link to set their password.'}
        </DialogDescription>
      </DialogHeader>
      {errors.root && (
        <Alert variant="destructive">
          <AlertDescription>{errors.root.message}</AlertDescription>
        </Alert>
      )}
      <form className="space-y-4" onSubmit={handleSubmit(onSubmit)}>
        <div className="space-y-1.5">
          <Label htmlFor="iv-name">Name</Label>
          <Input id="iv-name" {...register('name')} />
          {errors.name && <p className="text-sm text-red-600">{errors.name.message}</p>}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="iv-email">Email</Label>
          <Input id="iv-email" type="email" {...register('email')} />
          {errors.email && <p className="text-sm text-red-600">{errors.email.message}</p>}
        </div>
        <Button type="submit" disabled={add.isPending || update.isPending}>
          {existing ? 'Save' : 'Add and send invite'}
        </Button>
      </form>
    </>
  )
}
