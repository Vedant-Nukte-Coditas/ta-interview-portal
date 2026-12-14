import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router-dom'
import { z } from 'zod'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { usePasswordReset } from '../api'

const schema = z.object({ email: z.email('Enter a valid email address.') })
type FormValues = z.infer<typeof schema>

export default function ResetPasswordPage() {
  const reset = usePasswordReset()
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) })

  return (
    <div className="mx-auto mt-24 w-full max-w-sm space-y-4 px-4">
      <h1 className="text-xl font-semibold">Reset your password</h1>

      {reset.isSuccess ? (
        // The server gives the same answer for every email, so we never reveal which have accounts.
        <Alert>
          <AlertDescription>{reset.data.detail}</AlertDescription>
        </Alert>
      ) : (
        <form className="space-y-4" onSubmit={handleSubmit((values) => reset.mutate(values))}>
          {reset.error && (
            <Alert variant="destructive">
              <AlertDescription>{reset.error.message}</AlertDescription>
            </Alert>
          )}
          <div className="space-y-1.5">
            <Label htmlFor="email">Email</Label>
            <Input id="email" type="email" autoComplete="username" {...register('email')} />
            {errors.email && <p className="text-sm text-red-600">{errors.email.message}</p>}
          </div>
          <Button type="submit" className="w-full" disabled={reset.isPending}>
            Send reset link
          </Button>
        </form>
      )}

      <Link to="/login" className="text-sm underline">
        Back to sign in
      </Link>
    </div>
  )
}
