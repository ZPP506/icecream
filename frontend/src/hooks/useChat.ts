import { useCallback, useState } from 'react'
import { postAgent } from '../api/client'
import { useChatStore } from '../stores/chatStore'
import { useSessionStore } from '../stores/sessionStore'
import type { Message } from '../types'
import { streamSSE } from './useSSE'
import { generateId } from '@/lib/utils'

export function useChat(sessionId: string) {
  const [sending, setSending] = useState(false)
  const { appendMessage, initStreaming, appendDelta, upsertToolCall, finalizeRun, errorRun } =
    useChatStore()
  const { setTitle } = useSessionStore()

  const send = useCallback(
    async (text: string) => {
      if (!text.trim() || sending) return
      setSending(true)

      // Set session title from first user message
      const existing = useChatStore.getState().messages[sessionId] ?? []
      if (existing.length === 0) {
        setTitle(sessionId, text)
      }

      const userMsg: Message = {
        id: generateId(),
        role: 'user',
        content: text,
        createdAt: Date.now(),
      }
      appendMessage(sessionId, userMsg)

      let runId = ''
      try {
        const { run_id } = await postAgent({ message: text, session_id: sessionId })
        runId = run_id
        initStreaming(runId, sessionId)

        let nextToolIndex = 0

        for await (const event of streamSSE(runId)) {
          if (event.type === 'tool_call') {
            upsertToolCall(runId, {
              id: String(nextToolIndex++),
              name: event.name ?? '',
              input: event.input ?? {},
              status: 'running',
            })
          } else if (event.type === 'tool_result') {
            // FIFO: match the first still-running tool call
            const block = useChatStore.getState().streaming[runId]
            const runningIdx = block?.toolCalls.findIndex((t) => t.status === 'running') ?? -1
            if (runningIdx >= 0 && block) {
              const tc = block.toolCalls[runningIdx]
              upsertToolCall(runId, { ...tc, output: event.output ?? '', status: 'done' })
            }
          } else if (event.type === 'assistant_delta') {
            appendDelta(runId, event.content ?? '')
          } else if (event.type === 'done') {
            finalizeRun(sessionId, runId)
            break
          } else if (event.type === 'error') {
            errorRun(runId, sessionId, event.message ?? 'Unknown error')
            break
          }
        }
      } catch (err) {
        if (runId) {
          errorRun(runId, sessionId, err instanceof Error ? err.message : 'Connection error')
        } else {
          appendMessage(sessionId, {
            id: generateId(),
            role: 'error',
            content: err instanceof Error ? err.message : 'Failed to send message',
            createdAt: Date.now(),
          })
        }
      } finally {
        setSending(false)
      }
    },
    [sessionId, sending, appendMessage, initStreaming, appendDelta, upsertToolCall, finalizeRun, errorRun, setTitle]
  )

  return { send, sending }
}
