import { useEffect, useRef, useState } from 'react'

/** "H:MM:SS" for a number of seconds. */
export function formatRemaining(totalSeconds: number) {
  const h = Math.floor(totalSeconds / 3600)
  const m = Math.floor((totalSeconds % 3600) / 60)
  const s = totalSeconds % 60
  return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

/**
 * Seconds until limitAt, counting down every second.
 *
 * The offset between the server clock and this browser's clock is re-measured from each
 * response's server_now, so a wrong local clock does not skew the countdown.
 */
export function useCountdown(limitAt: string, serverNow: string) {
  const offset = useRef(0)
  const [seconds, setSeconds] = useState(() =>
    Math.floor((Date.parse(limitAt) - Date.parse(serverNow)) / 1000),
  )

  useEffect(() => {
    offset.current = Date.parse(serverNow) - Date.now()
  }, [serverNow])

  useEffect(() => {
    const id = setInterval(
      () => setSeconds(Math.floor((Date.parse(limitAt) - (Date.now() + offset.current)) / 1000)),
      1000,
    )
    return () => clearInterval(id)
  }, [limitAt])

  return seconds
}
