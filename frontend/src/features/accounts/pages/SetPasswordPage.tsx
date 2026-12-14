import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useSearchParams } from 'react-router-dom'
import { z } from 'zod'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ApiError } from '@/lib/api'
import { usePasswordSet } from '../api'

// Same rule as the server (accounts/validators.py); the server decides.
const schema = z
  .object({
    password: z
      .string()
      .min(8, 'At least 8 characters.')
      .regex(/\p{L}/u, 'At least one letter.')
      .regex(/\d/, 'At least one number.'),
    confirm: z.string(),
  })
  .refine((v) => v.password === v.confirm, {
    path: ['confirm'],
    message: 'Passwords do not match.',
  })
type FormValues = z.infer<typeof schema>

const EXPIRED = 'This link has expired. Ask for a new one.'

export default function SetPasswordPage() {
  const [params] = useSearchParams()
  const uid = params.get('uid')
  const token = params.get('token')
  const setPassword = usePasswordSet()
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) })

  const failure = setPassword.error
  const ruleErrors = failure instanceof ApiError ? failure.errors?.new_password : undefined

  return (
    <div className="mx-auto mt-24 w-full max-w-sm space-y-4 px-4">
      <h1 className="text-xl font-semibold">Set your password</h1>

      {setPassword.isSuccess ? (
        <>
          <Alert>
            <AlertDescription>{setPassword.data.detail}</AlertDescription>
          </Alert>
          <Link to="/login" className="text-sm underline">
            Go to sign in
          </Link>
        </>
      ) : !uid || !token ? (
        <Alert variant="destructive">
          <AlertDescription>{EXPIRED}</AlertDescription>
        </Alert>
      ) : (
        <>
          {failure && (
            <Alert variant="destructive">
              <AlertDescription>
                {ruleErrors ? (
                  <ul className="list-disc pl-4">
                    {ruleErrors.map((m) => (
                      <li key={m}>{m}</li>
                    ))}
                  </ul>
                ) : (
                  failure.message
                )}
              </AlertDescription>
            </Alert>
          )}
          <form
            className="space-y-4"
            onSubmit={handleSubmit((v) =>
              setPassword.mutate({ uid, token, new_password: v.password }),
            )}
          >
            <div className="space-y-1.5">
              <Label htmlFor="password">New password</Label>
              <Input
                id="password"
                type="password"
                autoComplete="new-password"
                {...register('password')}
              />
              <p className="text-xs text-neutral-500">
                At least 8 characters, a letter and a number.
              </p>
              {errors.password && <p className="text-sm text-red-600">{errors.password.message}</p>}
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="confirm">Confirm password</Label>
              <Input
                id="confirm"
                type="password"
                autoComplete="new-password"
                {...register('confirm')}
              />
              {errors.confirm && <p className="text-sm text-red-600">{errors.confirm.message}</p>}
            </div>
            <Button type="submit" className="w-full" disabled={setPassword.isPending}>
              Set password
            </Button>
          </form>
        </>
      )}
    </div>
  )
}
