import { useEffect, useState } from 'react'
import { Loader2 } from 'lucide-react'
import { getSkills } from '@/api/client'
import type { Skill } from '@/types'
import { SkillCard } from './SkillCard'

export function SkillsPage() {
  const [skills, setSkills] = useState<Skill[]>([])
  const [loading, setLoading] = useState(true)

  const fetchSkills = () => {
    setLoading(true)
    getSkills()
      .then(({ skills }) => setSkills(skills))
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    fetchSkills()
  }, [])

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="animate-spin text-muted-foreground" />
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-2xl px-6 py-8">
      <h1 className="mb-6 text-2xl font-semibold">Skills</h1>
      <div className="space-y-3">
        {skills.map((skill) => (
          <SkillCard key={skill.name} skill={skill} onRefresh={fetchSkills} />
        ))}
      </div>
    </div>
  )
}
