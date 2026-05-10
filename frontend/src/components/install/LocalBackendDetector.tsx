import { useEffect, useState } from 'react'
import { probeLocalConnector } from '@/api/client'

type Status = 'checking' | 'detected' | 'not-found'

export function useLocalConnector(): Status {
  const [status, setStatus] = useState<Status>('checking')

  useEffect(() => {
    let cancelled = false

    async function check() {
      const ok = await probeLocalConnector()
      if (!cancelled) setStatus(ok ? 'detected' : 'not-found')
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
