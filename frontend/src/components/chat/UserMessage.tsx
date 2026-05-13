import type { Message } from '@/types'

export function UserMessage({ message }: { message: Message }) {
  return (
    <div className="group px-4 py-5">
      <div className="mx-auto max-w-3xl">
        <p className="mb-1.5 text-xs font-medium text-muted-foreground">你</p>
        <div className="rounded-2xl bg-zinc-100 px-4 py-3 text-sm leading-relaxed dark:bg-zinc-800">
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>
      </div>
    </div>
  )
}
