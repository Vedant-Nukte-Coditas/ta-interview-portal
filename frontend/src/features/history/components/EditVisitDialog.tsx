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
import { useInterviewers } from '@/features/checkin/api'
import { ApiError } from '@/lib/api'
import { useEditVisit, type VisitEdit, type VisitRow } from '../api'

const schema = z.object({
  candidate_name: z.string().trim().min(1, 'Enter the name.').max(200),
  candidate_phone: z.string().trim().min(1, 'Enter the phone number.').max(32),
  role: z.string().trim().min(1, 'Enter the role.').max(200),
  interviewer_id: z.string().min(1, 'Choose an interviewer.'),
})
type FormValues = z.infer<typeof schema>

/** Only these four fields can change after checkout. Nothing about the edit is logged. */
export function EditVisitDialog({ row, onClose }: { row: VisitRow | null; onClose: () => void }) {
  return (
    <Dialog open={row !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>{row && <EditForm key={row.id} row={row} onDone={onClose} />}</DialogContent>
    </Dialog>
  )
}

function EditForm({ row, onDone }: { row: VisitRow; onDone: () => void }) {
  const edit = useEditVisit()
  const { data: active } = useInterviewers(true)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      candidate_name: row.candidate_name,
      candidate_phone: row.candidate_phone,
      role: row.role,
      interviewer_id: String(row.interviewer?.id ?? ''),
    },
  })

  async function onSubmit(values: FormValues) {
    const changes: VisitEdit = {}
    if (values.candidate_name.trim() !== row.candidate_name)
      changes.candidate_name = values.candidate_name
    if (values.candidate_phone.trim() !== row.candidate_phone)
      changes.candidate_phone = values.candidate_phone
    if (values.role.trim() !== row.role) changes.role = values.role
    if (Number(values.interviewer_id) !== row.interviewer?.id)
      changes.interviewer_id = Number(values.interviewer_id)
    try {
      if (Object.keys(changes).length) await edit.mutateAsync({ id: row.id, ...changes })
      onDone()
    } catch (e) {
      if (!(e instanceof ApiError)) throw e
      setError('root', { message: e.errors?.interviewer_id?.[0] ?? e.message })
    }
  }

  // The current interviewer stays selectable even if they have since been deactivated.
  const options = [...(active ?? [])]
  if (row.interviewer && !options.some((i) => i.id === row.interviewer!.id))
    options.unshift({ ...row.interviewer, email: '', has_password: true })

  return (
    <>
      <DialogHeader>
        <DialogTitle>Edit visit</DialogTitle>
        <DialogDescription>
          Name, phone, role and interviewer can be corrected. Everything else is fixed.
        </DialogDescription>
      </DialogHeader>
      {errors.root && (
        <Alert variant="destructive">
          <AlertDescription>{errors.root.message}</AlertDescription>
        </Alert>
      )}
      <form className="space-y-3" onSubmit={handleSubmit(onSubmit)}>
        <div className="space-y-1">
          <Label htmlFor="e-name">Name</Label>
          <Input id="e-name" {...register('candidate_name')} />
          {errors.candidate_name && (
            <p className="text-sm text-red-600">{errors.candidate_name.message}</p>
          )}
        </div>
        <div className="space-y-1">
          <Label htmlFor="e-phone">Phone</Label>
          <Input id="e-phone" {...register('candidate_phone')} />
          {errors.candidate_phone && (
            <p className="text-sm text-red-600">{errors.candidate_phone.message}</p>
          )}
        </div>
        <div className="space-y-1">
          <Label htmlFor="e-role">Role</Label>
          <Input id="e-role" {...register('role')} />
          {errors.role && <p className="text-sm text-red-600">{errors.role.message}</p>}
        </div>
        <div className="space-y-1">
          <Label htmlFor="e-interviewer">Interviewer</Label>
          <select
            id="e-interviewer"
            className="h-9 w-full rounded-md border bg-transparent px-2 text-sm"
            {...register('interviewer_id')}
          >
            {options.map((i) => (
              <option key={i.id} value={i.id}>
                {i.name}
                {i.is_active ? '' : ' (deactivated)'}
              </option>
            ))}
          </select>
          {errors.interviewer_id && (
            <p className="text-sm text-red-600">{errors.interviewer_id.message}</p>
          )}
        </div>
        <Button type="submit" disabled={edit.isPending}>
          Save
        </Button>
      </form>
    </>
  )
}
