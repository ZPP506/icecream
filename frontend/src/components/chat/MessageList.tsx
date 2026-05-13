import { useEffect, useRef } from 'react'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useChatStore } from '@/stores/chatStore'
import type { Message, StreamingBlock } from '@/types'
import { AssistantMessage } from './AssistantMessage'
import { ToolCallCard } from './ToolCallCard'
import { UserMessage } from './UserMessage'

const logoSrc = `${import.meta.env.BASE_URL}logo.png`

const SUGGESTIONS = [
  '帮我写一封邮件',
  '解释这段代码',
  '查找并整理文件',
]

interface EmptyStateProps {
  onSuggest: (text: string) => void
}

function EmptyState({ onSuggest }: EmptyStateProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center gap-6 px-4 py-16 text-center">
      <div className="flex flex-col items-center gap-3">
        <img
          src={logoSrc}
          alt="雪糕"
          className="h-16 w-16 rounded-2xl object-cover shadow-lg"
        />
        <div>
          <h2 className="text-xl font-semibold tracking-tight">有什么我能帮你的？</h2>
          <p className="mt-1 text-sm text-muted-foreground">雪糕随时待命</p>
        </div>
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        {SUGGESTIONS.map((s) => (
          <Button
            key={s}
            variant="outline"
            size="sm"
            onClick={() => onSuggest(s)}
            className="rounded-full text-muted-foreground hover:text-foreground"
          >
            {s}
          </Button>
        ))}
      </div>
    </div>
  )
}

function ErrorMessage({ message }: { message: Message }) {
  return (
    <div className="px-4 py-3">
      <div className="mx-auto max-w-3xl">
        <div className="rounded-xl border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {message.content}
        </div>
      </div>
    </div>
  )
}

function HistoricAssistantMessage({ message }: { message: Message }) {
  return (
    <div>
      {(message.toolCalls ?? []).map((tc) => (
        <div key={tc.id} className="py-1">
          <ToolCallCard toolCall={tc} />
        </div>
      ))}
      <AssistantMessage content={message.content} />
    </div>
  )
}

function LiveStreamBlock({ block }: { block: StreamingBlock }) {
  return (
    <div>
      {block.toolCalls.map((tc) => (
        <div key={tc.id} className="py-1">
          <ToolCallCard toolCall={tc} />
        </div>
      ))}
      {block.deltaText && <AssistantMessage content={block.deltaText} streaming />}
    </div>
  )
}

const EMPTY_MESSAGES: Message[] = []

interface Props {
  sessionId: string
  onSuggest?: (text: string) => void
}

export function MessageList({ sessionId, onSuggest }: Props) {
  const messages = useChatStore((s) => s.messages[sessionId] ?? EMPTY_MESSAGES)
  const streaming = useChatStore((s) => s.streaming)
  const bottomRef = useRef<HTMLDivElement>(null)

  const activeBlock = Object.values(streaming).find((b) => b.sessionId === sessionId)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length, activeBlock?.deltaText, activeBlock?.toolCalls.length])

  if (messages.length === 0 && !activeBlock) {
    return (
      <div className="flex-1">
        <EmptyState onSuggest={onSuggest ?? (() => {})} />
      </div>
    )
  }

  return (
    <ScrollArea className="flex-1">
      <div className="divide-y divide-border/50">
        {messages.map((msg) => {
          if (msg.role === 'user') return <UserMessage key={msg.id} message={msg} />
          if (msg.role === 'error') return <ErrorMessage key={msg.id} message={msg} />
          return <HistoricAssistantMessage key={msg.id} message={msg} />
        })}
        {activeBlock && <LiveStreamBlock block={activeBlock} />}
      </div>
      <div ref={bottomRef} className="h-4" />
    </ScrollArea>
  )
}
