import { useState } from 'react'
import { Power, PowerOff, RotateCcw } from 'lucide-react'
import { toast } from 'sonner'
import { postSkillDisable, postSkillEnable, postSkillReload } from '@/api/client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import type { Skill } from '@/types'

interface Props {
  skill: Skill
  onRefresh: () => void
}

export function SkillCard({ skill, onRefresh }: Props) {
  const [busy, setBusy] = useState<string | null>(null)

  const run = async (label: string, fn: () => Promise<void>) => {
    setBusy(label)
    try {
      await fn()
      onRefresh()
    } catch (err) {
      toast.error(`${label} failed: ${err instanceof Error ? err.message : 'unknown error'}`)
    } finally {
      setBusy(null)
    }
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-2">
          <div>
            <CardTitle className="font-mono text-base">{skill.name}</CardTitle>
            <CardDescription className="mt-0.5">{skill.description}</CardDescription>
          </div>
          <Badge variant={skill.enabled ? 'default' : 'secondary'}>
            {skill.enabled ? 'enabled' : 'disabled'}
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex items-center justify-between">
          <span className="text-xs text-muted-foreground">v{skill.version}</span>
          <div className="flex gap-1.5">
            {skill.enabled ? (
              <Button
                variant="outline"
                size="sm"
                disabled={!!busy}
                onClick={() => run('Disable', () => postSkillDisable(skill.name))}
              >
                <PowerOff size={12} className="mr-1" />
                {busy === 'Disable' ? 'Disabling…' : 'Disable'}
              </Button>
            ) : (
              <Button
                variant="outline"
                size="sm"
                disabled={!!busy}
                onClick={() => run('Enable', () => postSkillEnable(skill.name))}
              >
                <Power size={12} className="mr-1" />
                {busy === 'Enable' ? 'Enabling…' : 'Enable'}
              </Button>
            )}
            <Button
              variant="outline"
              size="sm"
              disabled={!!busy}
              onClick={() => run('Reload', () => postSkillReload(skill.name))}
            >
              <RotateCcw size={12} className="mr-1" />
              {busy === 'Reload' ? 'Reloading…' : 'Reload'}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
