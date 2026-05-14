import { useState } from 'react'
import { Check, ChevronDown, ChevronRight, Loader2, Terminal, X } from 'lucide-react'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
import { cn } from '@/lib/utils'
import type { ToolCallState } from '@/types'

function ArgsSummary(input: unknown): string {
  if (!input || typeof input !== 'object') return ''
  const entries = Object.entries(input as Record<string, unknown>)
  if (entries.length === 0) return ''
  const [key, val] = entries[0]
  const valStr = typeof val === 'string' ? val.slice(0, 40) : JSON.stringify(val).slice(0, 40)
  return `${key}=${valStr}${entries.length > 1 ? ' …' : ''}`
}

export function ToolCallCard({ toolCall }: { toolCall: ToolCallState }) {
  const [open, setOpen] = useState(false)
  const isRunning = toolCall.status === 'running'

  return (
    <div className="mx-auto max-w-3xl px-4 py-1">
      <Collapsible open={open} onOpenChange={setOpen}>
        <CollapsibleTrigger
          className={cn(
            'flex w-full items-center gap-2 rounded-xl border px-3 py-2 text-xs transition-colors',
            'border-zinc-200 bg-zinc-50 text-zinc-600 hover:bg-zinc-100 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800',
            isRunning && 'animate-pulse',
          )}
        >
          {open
            ? <ChevronDown size={11} className="shrink-0 text-zinc-400" />
            : <ChevronRight size={11} className="shrink-0 text-zinc-400" />}
          <Terminal size={11} className="shrink-0 text-zinc-400" />
          <span className="font-mono font-medium">{toolCall.name}</span>
          {!open && (
            <span className="truncate text-zinc-400">{ArgsSummary(toolCall.input)}</span>
          )}
          <span className="ml-auto shrink-0">
            {isRunning
              ? <Loader2 size={12} className="animate-spin text-amber-500" />
              : toolCall.status === 'done'
              ? <Check size={12} className="text-emerald-500" />
              : <X size={12} className="text-destructive" />}
          </span>
        </CollapsibleTrigger>

        <CollapsibleContent>
          <div className="mt-1 space-y-2 rounded-xl border border-zinc-200 bg-zinc-50 px-3 pb-3 dark:border-zinc-800 dark:bg-zinc-900">
            <div className="pt-3">
              <p className="mb-1.5 text-[11px] font-medium uppercase tracking-wider text-zinc-400">输入</p>
              <pre className="overflow-x-auto rounded-lg bg-zinc-950 px-3 py-2.5 text-[11px] leading-relaxed text-zinc-300">
                {JSON.stringify(toolCall.input, null, 2)}
              </pre>
            </div>
            {toolCall.output !== undefined && (
              <div>
                <p className="mb-1.5 text-[11px] font-medium uppercase tracking-wider text-zinc-400">输出</p>
                <pre className="max-h-48 overflow-y-auto overflow-x-auto whitespace-pre-wrap rounded-lg bg-zinc-950 px-3 py-2.5 text-[11px] leading-relaxed text-zinc-300">
                  {toolCall.output}
                </pre>
              </div>
            )}
          </div>
        </CollapsibleContent>
      </Collapsible>
    </div>
  )
}
