import { useRef, type KeyboardEvent } from 'react'
import { Loader2, Send } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

interface Props {
  onSend: (text: string) => void
  disabled?: boolean
}

export function ChatInput({ onSend, disabled }: Props) {
  const ref = useRef<HTMLTextAreaElement>(null)

  const submit = () => {
    const text = ref.current?.value.trim() ?? ''
    if (!text || disabled) return
    onSend(text)
    if (ref.current) ref.current.value = ''
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="border-t px-4 py-3">
      <div className="mx-auto flex max-w-3xl items-end gap-2">
        <Textarea
          ref={ref}
          rows={1}
          placeholder="Message… (Enter to send, Shift+Enter for new line)"
          className="max-h-36 min-h-[44px] resize-none"
          onKeyDown={handleKeyDown}
          disabled={disabled}
        />
        <Button size="icon" onClick={submit} disabled={disabled} className="shrink-0">
          {disabled ? (
            <Loader2 size={16} className="animate-spin" />
          ) : (
            <Send size={16} />
          )}
        </Button>
      </div>
    </div>
  )
}
