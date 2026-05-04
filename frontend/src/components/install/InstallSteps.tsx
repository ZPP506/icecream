import { Check, Circle } from 'lucide-react'

type Step = { label: string; done: boolean }

export function InstallSteps({ steps }: { steps: Step[] }) {
  return (
    <ol className="space-y-3">
      {steps.map((step) => (
        <li key={step.label} className="flex items-center gap-3 text-sm">
          {step.done ? (
            <Check size={16} className="shrink-0 text-green-500" />
          ) : (
            <Circle size={16} className="shrink-0 text-muted-foreground" />
          )}
          <span className={step.done ? 'line-through text-muted-foreground' : ''}>{step.label}</span>
        </li>
      ))}
    </ol>
  )
}
