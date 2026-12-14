import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { z } from 'zod'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useLogin } from '../api'

const schema = z.object({
  email: z.email('Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
})
type FormValues = z.infer<typeof schema>

export default function LoginPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const login = useLogin()
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) })

  // Only follow same-site paths, never "//host" or full URLs.
  const next = params.get('next')
  const target = next && next.startsWith('/') && !next.startsWith('//') ? next : '/'

  return (
    <div className="mx-auto mt-24 w-full max-w-sm space-y-4 px-4">
      <h1 className="text-xl font-semibold">Sign in</h1>

      {params.get('expired') === '1' && (
        <Alert>
          <AlertDescription>Your session has ended. Please sign in again.</AlertDescription>
        </Alert>
      )}
      {login.error && (
        <Alert variant="destructive">
          <AlertDescription>{login.error.message}</AlertDescription>
        </Alert>
      )}

      <form
        className="space-y-4"
        onSubmit={handleSubmit((values) =>
          login.mutate(values, { onSuccess: () => navigate(target, { replace: true }) }),
        )}
      >
        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" autoComplete="username" {...register('email')} />
          {errors.email && <p className="text-sm text-red-600">{errors.email.message}</p>}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="password">Password</Label>
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            {...register('password')}
          />
          {errors.password && <p className="text-sm text-red-600">{errors.password.message}</p>}
        </div>
        <Button type="submit" className="w-full" disabled={login.isPending}>
          Sign in
        </Button>
      </form>

      <p className="text-sm">
        <Link to="/reset-password" className="underline">
          Forgot your password?
        </Link>
      </p>
    </div>
  )
}
