import { useState } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import type { VisitStatus } from '@/features/checkin/api'
import { useCheckoutVisit, useFinishVisit } from '../api'

/**
 * Check out a candidate (mode "checkout", TA members and admins) or mark an interview finished
 * (mode "finish", the visit's own interviewer). Module 004 renders it on its live-view rows.
 */
export function CheckoutButton({
  visit,
  mode = 'checkout',
}: {
  visit: { id: number; candidate_name: string; status: VisitStatus }
  mode?: 'checkout' | 'finish'
}) {
  const [open, setOpen] = useState(false)
  const checkout = useCheckoutVisit()
  const finish = useFinishVisit()
  const mutation = mode === 'finish' ? finish : checkout

  const label = mode === 'finish' ? 'Mark finished' : 'Check out'
  const description =
    mode === 'finish'
      ? 'They will be checked out.'
      : visit.status === 'waiting'
        ? 'They will be recorded as having left before the interview.'
        : 'This ends their visit.'
  const title =
    mode === 'finish'
      ? `Mark ${visit.candidate_name}'s interview finished?`
      : `Check out ${visit.candidate_name}?`

  return (
    <>
      <Button size="sm" variant="outline" onClick={() => setOpen(true)}>
        {label}
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{title}</DialogTitle>
            <DialogDescription>{description}</DialogDescription>
          </DialogHeader>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              disabled={mutation.isPending}
              onClick={() => mutation.mutate(visit.id, { onSettled: () => setOpen(false) })}
            >
              {label}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </>
  )
}
