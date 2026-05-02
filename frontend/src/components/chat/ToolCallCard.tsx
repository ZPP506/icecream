import { useState } from 'react'
import { Check, ChevronDown, ChevronRight, Loader2, Wrench, X } from 'lucide-react'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
import type { ToolCallState } from '@/types'

const statusIcon: Record<ToolCallState['status'], React.ReactNode> = {
  running: <Loader2 size={13} className="animate-spin text-amber-500" />,
  done: <Check size={13} className="text-green-500" />,
  error: <X size={13} className="text-destructive" />,
}

export function ToolCallCard({ toolCall }: { toolCall: ToolCallState }) {
  const [open, setOpen] = useState(false)

  return (
    <Collapsible
      open={open}
      onOpenChange={setOpen}
      className="my-1 rounded-lg border bg-muted/50 text-xs"
    >
      <CollapsibleTrigger className="flex w-full items-center gap-2 rounded-lg px-3 py-2 transition-colors hover:bg-muted/80">
        {open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
        <Wrench size={12} className="text-muted-foreground" />
        <span className="font-mono font-medium">{toolCall.name}</span>
        <span className="ml-auto">{statusIcon[toolCall.status]}</span>
      </CollapsibleTrigger>

      <CollapsibleContent>
        <div className="space-y-2 border-t px-3 pb-3">
          <div>
            <p className="mb-1 mt-2 text-muted-foreground">Input</p>
            <pre className="overflow-x-auto rounded bg-muted p-2 text-xs">
              {JSON.stringify(toolCall.input, null, 2)}
            </pre>
          </div>
          {toolCall.output !== undefined && (
            <div>
              <p className="mb-1 text-muted-foreground">Output</p>
              <pre className="max-h-48 overflow-y-auto overflow-x-auto rounded bg-muted p-2 text-xs whitespace-pre-wrap">
                {toolCall.output}
              </pre>
            </div>
          )}
        </div>
      </CollapsibleContent>
    </Collapsible>
  )
}
