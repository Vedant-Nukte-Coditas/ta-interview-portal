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
import { AddTaMemberDialog } from '../components/AddTaMemberDialog'
import { useResendInvite, useSendReset, useSetTaMemberActive, useTaMembers } from '../api'

export default function TaMembersPage() {
  const { data: members, isPending, isError } = useTaMembers()
  const setActive = useSetTaMemberActive()
  const resend = useResendInvite()
  const sendReset = useSendReset()

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">TA members</h1>
        <AddTaMemberDialog />
      </div>

      {isPending && <p className="text-sm text-neutral-500">Loading…</p>}
      {isError && <p className="text-sm">Could not load TA members.</p>}
      {members && members.length === 0 && (
        <p className="text-sm text-neutral-500">No TA members yet.</p>
      )}
      {members && members.length > 0 && (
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
            {members.map((m) => (
              <TableRow key={m.id}>
                <TableCell>{m.name}</TableCell>
                <TableCell>{m.email}</TableCell>
                <TableCell>
                  {!m.is_active ? 'Deactivated' : m.has_password ? 'Active' : 'Invite pending'}
                </TableCell>
                <TableCell>
                  <Switch
                    checked={m.is_active}
                    disabled={setActive.isPending}
                    aria-label={`${m.is_active ? 'Deactivate' : 'Reactivate'} ${m.name}`}
                    onCheckedChange={(active) => setActive.mutate({ id: m.id, active })}
                  />
                </TableCell>
                <TableCell>
                  {m.is_active && !m.has_password && (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={resend.isPending}
                      onClick={() => resend.mutate(m.id)}
                    >
                      {resend.isSuccess && resend.variables === m.id
                        ? 'Invite sent'
                        : 'Resend invite'}
                    </Button>
                  )}
                  {m.is_active && m.has_password && (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={sendReset.isPending}
                      onClick={() => sendReset.mutate(m.id)}
                    >
                      {sendReset.isSuccess && sendReset.variables === m.id
                        ? 'Reset link sent'
                        : 'Send reset link'}
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  )
}
