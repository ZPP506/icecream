import { useEffect, useMemo, useState } from 'react'
import { Loader2, Search } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { getSkills } from '@/api/client'
import type { Skill } from '@/types'
import { SkillCard } from './SkillCard'

export function SkillsPage() {
  const [skills, setSkills] = useState<Skill[]>([])
  const [loading, setLoading] = useState(true)
  const [query, setQuery] = useState('')

  const fetchSkills = () => {
    setLoading(true)
    getSkills()
      .then(({ skills }) => setSkills(skills))
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => { fetchSkills() }, [])

  const filtered = useMemo(() => {
    if (!query.trim()) return skills
    const q = query.toLowerCase()
    return skills.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.description?.toLowerCase().includes(q),
    )
  }, [skills, query])

  const enabled = filtered.filter((s) => s.enabled)
  const disabled = filtered.filter((s) => !s.enabled)

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto overscroll-contain">
      <div className="mx-auto max-w-2xl px-6 py-8 pb-16">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold tracking-tight">Skills</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            查看与管理已加载的技能，可按需启用或停用。
          </p>
        </div>

        <div className="relative mb-6">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="搜索技能名称或描述…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="pl-9"
          />
        </div>

        {filtered.length === 0 && (
          <p className="py-12 text-center text-sm text-muted-foreground">
            没有找到匹配的技能
          </p>
        )}

        {enabled.length > 0 && (
          <section className="mb-6">
            <h2 className="mb-3 text-xs font-medium uppercase tracking-wider text-muted-foreground">
              已启用 · {enabled.length}
            </h2>
            <div className="space-y-2">
              {enabled.map((skill) => (
                <SkillCard key={skill.name} skill={skill} onRefresh={fetchSkills} />
              ))}
            </div>
          </section>
        )}

        {disabled.length > 0 && (
          <section>
            <h2 className="mb-3 text-xs font-medium uppercase tracking-wider text-muted-foreground">
              已停用 · {disabled.length}
            </h2>
            <div className="space-y-2">
              {disabled.map((skill) => (
                <SkillCard key={skill.name} skill={skill} onRefresh={fetchSkills} />
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  )
}
