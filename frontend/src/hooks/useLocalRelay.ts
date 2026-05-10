import { useEffect, useRef } from 'react'

const CONNECTOR_PORT = 8787

async function callLocalConnector(
  tool: string,
  args: Record<string, unknown>
): Promise<{ ok: boolean; output?: string; error?: string }> {
  try {
    const res = await fetch(`http://127.0.0.1:${CONNECTOR_PORT}/invoke`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tool, arguments: args }),
      signal: AbortSignal.timeout(35_000),
    })
    return res.json()
  } catch (e) {
    return { ok: false, error: String(e) }
  }
}

export function useLocalRelay(sessionId: string | null): void {
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!sessionId) return

    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const url = `${proto}://${window.location.host}/ws/relay/${sessionId}`
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onmessage = async (ev) => {
      let payload: {
        type: string
        request_id: string
        tool: string
        arguments: Record<string, unknown>
      }
      try {
        payload = JSON.parse(ev.data as string)
      } catch {
        return
      }
      if (payload.type !== 'tool_invoke') return

      const result = await callLocalConnector(payload.tool, payload.arguments ?? {})
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(
          JSON.stringify({
            type: 'tool_result',
            request_id: payload.request_id,
            ok: result.ok,
            output: result.output ?? '',
            error: result.error ?? '',
          })
        )
      }
    }

    ws.onerror = () => { /* silent — relay is optional */ }

    return () => {
      ws.close()
      wsRef.current = null
    }
  }, [sessionId])
}
