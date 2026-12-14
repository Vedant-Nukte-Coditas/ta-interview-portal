import { queryClient } from './queryClient'

export class ApiError extends Error {
  status: number
  code: string
  errors?: Record<string, string[]>

  constructor(status: number, code: string, detail: string, errors?: Record<string, string[]>) {
    super(detail)
    this.status = status
    this.code = code
    this.errors = errors
  }
}

const PUBLIC_PATHS = ['/login', '/set-password', '/reset-password']

function csrfToken() {
  return (
    document.cookie
      .split('; ')
      .find((c) => c.startsWith('csrftoken='))
      ?.split('=')[1] ?? ''
  )
}

interface ApiOptions {
  method?: string
  body?: unknown
  /** Automatic request (e.g. live view poll): does not count as user activity. */
  background?: boolean
  /** Set false to handle a 401 yourself instead of going to the login page. */
  redirectOn401?: boolean
}

export async function apiFetch<T = void>(path: string, opts: ApiOptions = {}): Promise<T> {
  const method = opts.method ?? 'GET'
  const headers: Record<string, string> = {}
  if (opts.body !== undefined) headers['Content-Type'] = 'application/json'
  if (method !== 'GET' && method !== 'HEAD') headers['X-CSRFToken'] = csrfToken()
  if (opts.background) headers['X-Background-Poll'] = '1'

  const res = await fetch(`/api${path}`, {
    method,
    headers,
    credentials: 'same-origin',
    body: opts.body === undefined ? undefined : JSON.stringify(opts.body),
  })
  if (res.status === 204) return undefined as T

  const data = await res.json().catch(() => ({}))
  if (res.ok) return data as T

  if (
    res.status === 401 &&
    opts.redirectOn401 !== false &&
    !PUBLIC_PATHS.includes(location.pathname)
  ) {
    const wasSignedIn = queryClient.getQueryData(['me']) != null
    const next = encodeURIComponent(location.pathname + location.search)
    queryClient.clear()
    location.assign(`/login?${wasSignedIn ? 'expired=1&' : ''}next=${next}`)
  }
  throw new ApiError(
    res.status,
    data.code ?? 'error',
    data.detail ?? 'Something went wrong.',
    data.errors,
  )
}
