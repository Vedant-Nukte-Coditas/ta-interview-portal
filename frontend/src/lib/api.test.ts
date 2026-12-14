import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiFetch } from './api'

afterEach(() => vi.unstubAllGlobals())

function stubFetch() {
  const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response('{}')))
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

const headersOf = (fetchMock: ReturnType<typeof stubFetch>, call: number) =>
  fetchMock.mock.calls[call][1].headers as Record<string, string>

describe('apiFetch', () => {
  it('marks background requests so they do not count as user activity', async () => {
    const fetchMock = stubFetch()

    await apiFetch('/live-view', { background: true })
    await apiFetch('/auth/me')

    expect(headersOf(fetchMock, 0)['X-Background-Poll']).toBe('1')
    expect(headersOf(fetchMock, 1)).not.toHaveProperty('X-Background-Poll')
  })

  it('sends the CSRF token on unsafe methods only', async () => {
    document.cookie = 'csrftoken=token123'
    const fetchMock = stubFetch()

    await apiFetch('/visits', { method: 'POST', body: {} })
    await apiFetch('/live-view')

    expect(headersOf(fetchMock, 0)['X-CSRFToken']).toBe('token123')
    expect(headersOf(fetchMock, 1)).not.toHaveProperty('X-CSRFToken')
  })
})
