import { Button } from '@/components/ui/button'
import { Switch } from '@/components/ui/switch'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useResendInvite } from '@/features/accounts/api'
import { useSetInterviewerActive, type Interviewer } from '../api'

export function InterviewerTable({
  interviewers,
  onEdit,
}: {
  interviewers: Interviewer[]
  onEdit: (interviewer: Interviewer) => void
}) {
  const setActive = useSetInterviewerActive()
  const resend = useResendInvite()

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Name</TableHead>
          <TableHead>Email</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Active</TableHead>
          <TableHead />
        </TableRow>
      </TableHeader>
      <TableBody>
        {interviewers.map((i) => (
          <TableRow key={i.id}>
            <TableCell>{i.name}</TableCell>
            <TableCell>{i.email}</TableCell>
            <TableCell>
              {!i.is_active ? 'Deactivated' : i.has_password ? 'Active' : 'Invite pending'}
            </TableCell>
            <TableCell>
              <Switch
                checked={i.is_active}
                disabled={setActive.isPending}
                aria-label={`${i.is_active ? 'Deactivate' : 'Reactivate'} ${i.name}`}
                onCheckedChange={(active) => setActive.mutate({ id: i.id, active })}
              />
            </TableCell>
            <TableCell className="space-x-2">
              <Button variant="outline" size="sm" onClick={() => onEdit(i)}>
                Edit
              </Button>
              {i.is_active && !i.has_password && (
                <Button
                  variant="outline"
                  size="sm"
                  disabled={resend.isPending}
                  onClick={() => resend.mutate(i.id)}
                >
                  {resend.isSuccess && resend.variables === i.id ? 'Invite sent' : 'Resend invite'}
                </Button>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
