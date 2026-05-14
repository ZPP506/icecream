import { useEffect, useRef, type DragEvent, type KeyboardEvent } from 'react'
import { ArrowUp, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { cn } from '@/lib/utils'
import { pathsFromDataTransfer } from '@/lib/dragLocalPaths'

interface Props {
  onSend: (text: string) => void
  disabled?: boolean
  defaultValue?: string
  onDefaultValueConsumed?: () => void
}

function insertAtCursor(el: HTMLTextAreaElement, text: string) {
  const start = el.selectionStart ?? 0
  const end = el.selectionEnd ?? 0
  const before = el.value.slice(0, start)
  const after = el.value.slice(end)
  const gap =
    before.length > 0 && !/\n$/.test(before) && text.length > 0 && !text.startsWith('\n')
      ? '\n'
      : ''
  const inserted = gap + text
  el.value = before + inserted + after
  const pos = start + inserted.length
  el.setSelectionRange(pos, pos)
  el.focus()
  autoResize(el)
}

function autoResize(el: HTMLTextAreaElement) {
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 200)}px`
}

export function ChatInput({ onSend, disabled, defaultValue, onDefaultValueConsumed }: Props) {
  const ref = useRef<HTMLTextAreaElement>(null)
  const imeComposingRef = useRef(false)
  const prevDisabled = useRef(disabled)

  // Auto-focus when AI finishes replying (disabled: true → false)
  useEffect(() => {
    if (prevDisabled.current && !disabled) {
      ref.current?.focus()
    }
    prevDisabled.current = disabled
  }, [disabled])

  // Fill textarea with suggestion text
  if (defaultValue && ref.current && ref.current.value !== defaultValue) {
    ref.current.value = defaultValue
    autoResize(ref.current)
    ref.current.focus()
    onDefaultValueConsumed?.()
  }

  const submit = () => {
    const text = ref.current?.value.trim() ?? ''
    if (!text || disabled) return
    onSend(text)
    if (ref.current) {
      ref.current.value = ''
      ref.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key !== 'Enter' || e.shiftKey) return
    const ne = e.nativeEvent as globalThis.KeyboardEvent
    const inIme = imeComposingRef.current || ne.isComposing || ne.keyCode === 229
    if (inIme) return
    e.preventDefault()
    submit()
  }

  const handleDragOver = (e: DragEvent) => {
    if (disabled) return
    e.preventDefault()
  }

  const handleDrop = async (e: DragEvent) => {
    if (disabled || !ref.current) return
    e.preventDefault()
    const paths = await pathsFromDataTransfer(e.dataTransfer)
    if (paths.length === 0) return
    insertAtCursor(ref.current, paths.join('\n'))
  }

  return (
    <div className="shrink-0 px-4 pb-4 pt-2">
      <div className="mx-auto max-w-3xl">
        <div
          className={cn(
            'relative rounded-2xl border bg-card shadow-sm transition-shadow',
            'border-zinc-200 dark:border-zinc-700',
            'focus-within:border-zinc-300 focus-within:shadow-md dark:focus-within:border-zinc-600',
          )}
          onDragOver={handleDragOver}
          onDrop={handleDrop}
        >
          <Textarea
            ref={ref}
            rows={1}
            placeholder="发消息给雪糕…"
            disabled={disabled}
            className={cn(
              'min-h-[52px] resize-none border-0 bg-transparent pb-10 pt-3.5 shadow-none',
              'placeholder:text-muted-foreground/60',
              'focus-visible:ring-0 focus-visible:ring-offset-0',
            )}
            onCompositionStart={() => { imeComposingRef.current = true }}
            onCompositionEnd={() => { imeComposingRef.current = false }}
            onKeyDown={handleKeyDown}
            onInput={(e) => autoResize(e.currentTarget)}
          />
          <div className="absolute bottom-2 right-2 flex items-center gap-2">
            <span className="select-none text-xs text-muted-foreground/50">
              ⏎ 发送 · ⇧⏎ 换行
            </span>
            <Button
              size="icon"
              onClick={submit}
              disabled={disabled}
              className={cn(
                'h-8 w-8 rounded-xl',
                'bg-zinc-900 hover:bg-zinc-700 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300',
              )}
            >
              {disabled
                ? <Loader2 size={14} className="animate-spin" />
                : <ArrowUp size={14} strokeWidth={2.5} />}
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}
