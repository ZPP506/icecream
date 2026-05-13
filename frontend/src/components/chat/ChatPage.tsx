import { useEffect, useState } from 'react'
import { getSessionHistory } from '@/api/client'
import { useChat } from '@/hooks/useChat'
import { useChatStore } from '@/stores/chatStore'
import { useSessionStore } from '@/stores/sessionStore'
import type { Message } from '@/types'
import { ChatInput } from './ChatInput'
import { MessageList } from './MessageList'

export function ChatPage() {
  const { currentSessionId, sessions, createSession } = useSessionStore()
  const { setMessages } = useChatStore()
  const [suggestion, setSuggestion] = useState<string | undefined>()

  useEffect(() => {
    if (!currentSessionId) {
      if (sessions.length > 0) {
        useSessionStore.getState().selectSession(sessions[0].id)
      } else {
        createSession()
      }
    }
  }, [currentSessionId, sessions, createSession])

  useEffect(() => {
    if (!currentSessionId) return
    getSessionHistory(currentSessionId)
      .then(({ messages }) => {
        const mapped: Message[] = messages
          .filter((m) => m.role === 'user' || m.role === 'assistant')
          .map((m) => ({
            id: String(m.id),
            role: m.role as 'user' | 'assistant',
            content: m.content,
            createdAt: m.created_at,
          }))
        setMessages(currentSessionId, mapped)
      })
      .catch(() => {})
  }, [currentSessionId, setMessages])

  const { send, sending } = useChat(currentSessionId ?? '')

  if (!currentSessionId) return null

  return (
    <div className="flex h-full flex-col">
      <MessageList
        sessionId={currentSessionId}
        onSuggest={(text) => setSuggestion(text)}
      />
      <ChatInput
        onSend={send}
        disabled={sending}
        defaultValue={suggestion}
        onDefaultValueConsumed={() => setSuggestion(undefined)}
      />
    </div>
  )
}
