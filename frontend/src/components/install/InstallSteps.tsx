import { Check, Circle } from 'lucide-react'
import { Separator } from '@/components/ui/separator'

type Step = { label: string; done: boolean }

export function InstallSteps({ steps }: { steps: Step[] }) {
  return (
    <ol className="space-y-0">
      {steps.map((step, i) => (
        <li key={step.label}>
          <div className="flex items-center gap-3 py-3 text-sm">
            {step.done ? (
              <Check size={16} className="shrink-0 text-green-500" />
            ) : (
              <Circle size={16} className="shrink-0 text-muted-foreground" />
            )}
            <span className={step.done ? 'line-through text-muted-foreground' : ''}>
              {step.label}
            </span>
          </div>
          {i < steps.length - 1 && <Separator />}
        </li>
      ))}
    </ol>
  )
}
