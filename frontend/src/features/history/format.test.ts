import { describe, expect, it } from 'vitest'
import { checkedOutByLabel, formatDuration } from './format'
import { queryString } from './api'

describe('history helpers', () => {
  it('formats interview time', () => {
    expect(formatDuration(null)).toBe('—')
    expect(formatDuration(59)).toBe('0m')
    expect(formatDuration(6130)).toBe('1h 42m')
    expect(formatDuration(1800)).toBe('30m')
  })

  it('names who checked out, or "system"', () => {
    const ta = { id: 1, name: 'Tess', role: 'ta' as const }
    expect(checkedOutByLabel({ checked_out_by: ta, checked_out_by_system: false })).toBe(
      'Tess (TA member)',
    )
    expect(checkedOutByLabel({ checked_out_by: null, checked_out_by_system: true })).toBe('system')
  })

  it('builds a query string from the filters that are set', () => {
    expect(queryString({ from: '2026-12-01', candidate: '', page: 2 })).toBe(
      '?from=2026-12-01&page=2',
    )
    expect(queryString({})).toBe('')
  })
})
