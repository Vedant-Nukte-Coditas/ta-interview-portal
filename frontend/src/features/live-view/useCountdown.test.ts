import { describe, expect, it } from 'vitest'
import { formatRemaining } from './useCountdown'

describe('formatRemaining', () => {
  it('shows hours, minutes and seconds', () => {
    expect(formatRemaining(7200)).toBe('2:00:00')
    expect(formatRemaining(3661)).toBe('1:01:01')
    expect(formatRemaining(59)).toBe('0:00:59')
  })
})
