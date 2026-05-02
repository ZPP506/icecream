import { create } from 'zustand'
import type { Message, StreamingBlock, ToolCallState } from '../types'

interface ChatStore {
  messages: Record<string, Message[]>
  streaming: Record<string, StreamingBlock>
  setMessages: (sessionId: string, msgs: Message[]) => void
  appendMessage: (sessionId: string, msg: Message) => void
  initStreaming: (runId: string, sessionId: string) => void
  appendDelta: (runId: string, content: string) => void
  upsertToolCall: (runId: string, tc: ToolCallState) => void
  finalizeRun: (sessionId: string, runId: string) => void
  errorRun: (runId: string, sessionId: string, errorMsg: string) => void
}

export const useChatStore = create<ChatStore>()((set) => ({
  messages: {},
  streaming: {},

  setMessages: (sessionId, msgs) =>
    set((s) => ({ messages: { ...s.messages, [sessionId]: msgs } })),

  appendMessage: (sessionId, msg) =>
    set((s) => ({
      messages: {
        ...s.messages,
        [sessionId]: [...(s.messages[sessionId] ?? []), msg],
      },
    })),

  initStreaming: (runId, sessionId) =>
    set((s) => ({
      streaming: {
        ...s.streaming,
        [runId]: { sessionId, deltaText: '', toolCalls: [] },
      },
    })),

  appendDelta: (runId, content) =>
    set((s) => {
      const block = s.streaming[runId]
      if (!block) return s
      return {
        streaming: {
          ...s.streaming,
          [runId]: { ...block, deltaText: block.deltaText + content },
        },
      }
    }),

  upsertToolCall: (runId, tc) =>
    set((s) => {
      const block = s.streaming[runId]
      if (!block) return s
      const idx = block.toolCalls.findIndex((t) => t.id === tc.id)
      const toolCalls =
        idx >= 0
          ? block.toolCalls.map((t, i) => (i === idx ? { ...t, ...tc } : t))
          : [...block.toolCalls, tc]
      return { streaming: { ...s.streaming, [runId]: { ...block, toolCalls } } }
    }),

  finalizeRun: (sessionId, runId) =>
    set((s) => {
      const block = s.streaming[runId]
      if (!block) return s
      const msg: Message = {
        id: runId,
        role: 'assistant',
        content: block.deltaText,
        toolCalls: block.toolCalls,
        createdAt: Date.now(),
      }
      const { [runId]: _removed, ...restStreaming } = s.streaming
      return {
        streaming: restStreaming,
        messages: {
          ...s.messages,
          [sessionId]: [...(s.messages[sessionId] ?? []), msg],
        },
      }
    }),

  errorRun: (runId, sessionId, errorMsg) =>
    set((s) => {
      const { [runId]: _removed, ...restStreaming } = s.streaming
      const msg: Message = {
        id: `${runId}-error`,
        role: 'error',
        content: errorMsg,
        createdAt: Date.now(),
      }
      return {
        streaming: restStreaming,
        messages: {
          ...s.messages,
          [sessionId]: [...(s.messages[sessionId] ?? []), msg],
        },
      }
    }),
}))
