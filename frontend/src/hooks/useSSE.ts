import type { AgentEvent } from '../types'

export async function* streamSSE(runId: string): AsyncGenerator<AgentEvent> {
  const res = await fetch(`/stream/${runId}`)
  if (!res.ok || !res.body) {
    throw new Error(`SSE connect failed: ${res.status}`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() ?? ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const json = line.slice(6).trim()
          if (json) {
            try {
              yield JSON.parse(json) as AgentEvent
            } catch {
              // skip malformed lines
            }
          }
        }
      }
    }
  } finally {
    reader.cancel()
  }
}
