import { useState } from 'react'
import { Loader2, Power, PowerOff, RotateCcw } from 'lucide-react'
import { toast } from 'sonner'
import { postSkillDisable, postSkillEnable, postSkillReload } from '@/api/client'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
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
      toast.error(`操作失败：${err instanceof Error ? err.message : '未知错误'}`)
    } finally {
      setBusy(null)
    }
  }

  return (
    <div
      className={cn(
        'rounded-xl border p-4 transition-colors',
        skill.enabled
          ? 'border-border bg-card'
          : 'border-border/60 bg-muted/30',
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="font-mono text-sm font-medium">{skill.name}</span>
            <Badge
              variant={skill.enabled ? 'default' : 'secondary'}
              className="shrink-0 text-[10px]"
            >
              {skill.enabled ? '已启用' : '已停用'}
            </Badge>
          </div>
          {skill.description && (
            <p className="mt-1 text-sm text-muted-foreground">{skill.description}</p>
          )}
          <p className="mt-1 text-[11px] text-muted-foreground/60">v{skill.version}</p>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {skill.enabled ? (
            <Button
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 text-xs"
              disabled={!!busy}
              onClick={() => run('disable', () => postSkillDisable(skill.name))}
            >
              {busy === 'disable' ? (
                <Loader2 size={12} className="animate-spin" />
              ) : (
                <PowerOff size={12} />
              )}
              {busy === 'disable' ? '停用中…' : '停用'}
            </Button>
          ) : (
            <Button
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 text-xs"
              disabled={!!busy}
              onClick={() => run('enable', () => postSkillEnable(skill.name))}
            >
              {busy === 'enable' ? (
                <Loader2 size={12} className="animate-spin" />
              ) : (
                <Power size={12} />
              )}
              {busy === 'enable' ? '启用中…' : '启用'}
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            className="h-8 gap-1.5 text-xs"
            disabled={!!busy}
            onClick={() => run('reload', () => postSkillReload(skill.name))}
          >
            {busy === 'reload' ? (
              <Loader2 size={12} className="animate-spin" />
            ) : (
              <RotateCcw size={12} />
            )}
            {busy === 'reload' ? '重载中…' : '重载'}
          </Button>
        </div>
      </div>
    </div>
  )
}
