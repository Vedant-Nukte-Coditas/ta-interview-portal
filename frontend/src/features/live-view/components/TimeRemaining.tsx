import { formatRemaining, useCountdown } from '../useCountdown'

/** H:MM:SS until the limit, or "Over limit" at zero or below. */
export function TimeRemaining({ limitAt, serverNow }: { limitAt: string; serverNow: string }) {
  const seconds = useCountdown(limitAt, serverNow)
  return seconds <= 0 ? (
    <span className="font-medium text-red-600">Over limit</span>
  ) : (
    <span className="tabular-nums">{formatRemaining(seconds)}</span>
  )
}
