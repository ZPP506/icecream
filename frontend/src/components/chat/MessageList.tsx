import { useEffect, useRef } from 'react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useChatStore } from '@/stores/chatStore'
import type { Message, StreamingBlock } from '@/types'
import { AssistantMessage } from './AssistantMessage'
import { ToolCallCard } from './ToolCallCard'
import { UserMessage } from './UserMessage'

function ErrorMessage({ message }: { message: Message }) {
  return (
    <div className="flex justify-start">
      <div className="max-w-[75%] rounded-2xl border border-destructive/30 bg-destructive/10 px-4 py-2.5 text-sm text-destructive">
        {message.content}
      </div>
    </div>
  )
}

function HistoricAssistantMessage({ message }: { message: Message }) {
  return (
    <div className="space-y-1">
      {(message.toolCalls ?? []).map((tc) => (
        <ToolCallCard key={tc.id} toolCall={tc} />
      ))}
      <AssistantMessage content={message.content} />
    </div>
  )
}

function LiveStreamBlock({ block }: { block: StreamingBlock }) {
  return (
    <div className="space-y-1">
      {block.toolCalls.map((tc) => (
        <ToolCallCard key={tc.id} toolCall={tc} />
      ))}
      {block.deltaText && <AssistantMessage content={block.deltaText} streaming />}
    </div>
  )
}

const EMPTY_MESSAGES: Message[] = []

export function MessageList({ sessionId }: { sessionId: string }) {
  const messages = useChatStore((s) => s.messages[sessionId] ?? EMPTY_MESSAGES)
  const streaming = useChatStore((s) => s.streaming)
  const bottomRef = useRef<HTMLDivElement>(null)

  const activeBlock = Object.values(streaming).find((b) => b.sessionId === sessionId)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length, activeBlock?.deltaText, activeBlock?.toolCalls.length])

  if (messages.length === 0 && !activeBlock) {
    return (
      <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
        Send a message to start chatting
      </div>
    )
  }

  return (
    <ScrollArea className="flex-1">
      <div className="mx-auto max-w-3xl space-y-4 px-4 py-6">
        {messages.map((msg) => {
          if (msg.role === 'user') return <UserMessage key={msg.id} message={msg} />
          if (msg.role === 'error') return <ErrorMessage key={msg.id} message={msg} />
          return <HistoricAssistantMessage key={msg.id} message={msg} />
        })}
        {activeBlock && <LiveStreamBlock block={activeBlock} />}
        <div ref={bottomRef} />
      </div>
    </ScrollArea>
  )
}
