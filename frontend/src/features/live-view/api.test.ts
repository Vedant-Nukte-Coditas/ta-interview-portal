import { describe, expect, it, vi } from 'vitest'
import { apiFetch } from '@/lib/api'
import { LIVE_VIEW_POLL_MS, liveViewQueryOptions } from './api'

vi.mock('@/lib/api', () => ({ apiFetch: vi.fn().mockResolvedValue({}) }))

describe('live view query', () => {
  it('polls every 3 seconds under the live-view key', () => {
    const options = liveViewQueryOptions()
    expect(LIVE_VIEW_POLL_MS).toBe(3000)
    expect(options.refetchInterval).toBe(3000)
    expect(options.queryKey).toEqual(['live-view'])
  })

  it('asks for every fetch to be a background poll', async () => {
    await liveViewQueryOptions().queryFn()
    expect(apiFetch).toHaveBeenCalledWith('/live-view', { background: true })
  })
})
