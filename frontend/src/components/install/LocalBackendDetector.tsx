import { useEffect, useState } from 'react'

type Status = 'checking' | 'detected' | 'not-found'

export function useLocalBackend(): Status {
  const [status, setStatus] = useState<Status>('checking')

  useEffect(() => {
    let cancelled = false

    async function check() {
      try {
        const res = await fetch('http://localhost:8000/health', {
          signal: AbortSignal.timeout(2000),
        })
        if (res.ok && !cancelled) setStatus('detected')
      } catch {
        if (!cancelled) setStatus('not-found')
      }
    }

    check()
    const interval = setInterval(check, 3000)
    return () => {
      cancelled = true
      clearInterval(interval)
    }
  }, [])

  return status
}
