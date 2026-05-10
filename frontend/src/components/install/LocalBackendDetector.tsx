import { useEffect, useState } from 'react'
import { getConnectorStatus } from '@/api/client'
import { useSessionStore } from '@/stores/sessionStore'

type Status = 'checking' | 'detected' | 'not-found'

export function useLocalConnector(): Status {
  const [status, setStatus] = useState<Status>('checking')
  const sessionId = useSessionStore((s) => s.currentSessionId)

  useEffect(() => {
    let cancelled = false

    async function check() {
      try {
        const data = await getConnectorStatus(sessionId ?? undefined)
        if (!cancelled) {
          setStatus(data.connected ? 'detected' : 'not-found')
        }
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
  }, [sessionId])

  return status
}
