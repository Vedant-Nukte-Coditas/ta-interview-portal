import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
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
import { useAddTaMember } from '../api'

const schema = z.object({
  name: z.string().trim().min(1, 'Enter a name.').max(150, 'At most 150 characters.'),
  email: z.email('Enter a valid email address.'),
})
type FormValues = z.infer<typeof schema>

export function AddTaMemberDialog() {
  const [open, setOpen] = useState(false)
  const add = useAddTaMember()
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) })

  function onOpenChange(next: boolean) {
    setOpen(next)
    if (!next) {
      reset()
      add.reset()
    }
  }

  return (
    <>
      <Button onClick={() => onOpenChange(true)}>Add TA member</Button>
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Add TA member</DialogTitle>
            <DialogDescription>
              They get an email with a link to set their password.
            </DialogDescription>
          </DialogHeader>
          {add.error && (
            <Alert variant="destructive">
              <AlertDescription>{add.error.message}</AlertDescription>
            </Alert>
          )}
          <form
            className="space-y-4"
            onSubmit={handleSubmit((values) =>
              add.mutate(values, { onSuccess: () => onOpenChange(false) }),
            )}
          >
            <div className="space-y-1.5">
              <Label htmlFor="ta-name">Name</Label>
              <Input id="ta-name" {...register('name')} />
              {errors.name && <p className="text-sm text-red-600">{errors.name.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="ta-email">Email</Label>
              <Input id="ta-email" type="email" {...register('email')} />
              {errors.email && <p className="text-sm text-red-600">{errors.email.message}</p>}
            </div>
            <Button type="submit" disabled={add.isPending}>
              Add and send invite
            </Button>
          </form>
        </DialogContent>
      </Dialog>
    </>
  )
}
