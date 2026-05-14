import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { Session } from '../types'
import { generateId } from '@/lib/utils'
import { useChatStore } from '@/stores/chatStore'

interface SessionStore {
  sessions: Session[]
  currentSessionId: string | null
  createSession: () => string
  selectSession: (id: string) => void
  setTitle: (id: string, title: string) => void
  deleteSession: (id: string) => void
}

export const useSessionStore = create<SessionStore>()(
  persist(
    (set) => ({
      sessions: [],
      currentSessionId: null,

      createSession: () => {
        const id = generateId()
        const session: Session = { id, title: 'New Chat', createdAt: Date.now() }
        set((s) => ({ sessions: [session, ...s.sessions], currentSessionId: id }))
        useChatStore.getState().setMessages(id, [])
        return id
      },

      selectSession: (id) => set({ currentSessionId: id }),

      setTitle: (id, title) =>
        set((s) => ({
          sessions: s.sessions.map((sess) =>
            sess.id === id ? { ...sess, title: title.slice(0, 30) } : sess
          ),
        })),

      deleteSession: (id) =>
        set((s) => {
          const remaining = s.sessions.filter((sess) => sess.id !== id)
          const currentSessionId =
            s.currentSessionId === id ? (remaining[0]?.id ?? null) : s.currentSessionId
          return { sessions: remaining, currentSessionId }
        }),
    }),
    { name: 'chatbot-sessions' }
  )
)
