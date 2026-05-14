import type { Message } from '@/types'

export function UserMessage({ message }: { message: Message }) {
  return (
    <div className="px-4 py-3">
      <div className="mx-auto flex max-w-3xl justify-end">
        <div className="max-w-[72%] rounded-2xl bg-zinc-900 px-4 py-2.5 text-sm leading-relaxed text-zinc-50 dark:bg-zinc-100 dark:text-zinc-900">
          <p className="whitespace-pre-wrap break-words">{message.content}</p>
        </div>
      </div>
    </div>
  )
}
