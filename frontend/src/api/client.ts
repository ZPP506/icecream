interface BackendMessage {
  id: number
  session_id: string
  run_id: string
  role: string
  content: string
  created_at: number
}

export async function postAgent(params: {
  message: string
  session_id: string
}): Promise<{ run_id: string; status: string; accepted_at: number }> {
  const res = await fetch('/agent', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getSessionHistory(
  sessionId: string
): Promise<{ messages: BackendMessage[] }> {
  const res = await fetch(`/sessions/${sessionId}/history`)
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getSkills(): Promise<{ skills: Array<{ name: string; description: string; version: string; enabled: boolean }> }> {
  const res = await fetch('/skills')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function postSkillEnable(name: string): Promise<void> {
  const res = await fetch(`/skills/${name}/enable`, { method: 'POST' })
  if (!res.ok) throw new Error(await res.text())
}

export async function postSkillDisable(name: string): Promise<void> {
  const res = await fetch(`/skills/${name}/disable`, { method: 'POST' })
  if (!res.ok) throw new Error(await res.text())
}

export async function postSkillReload(name: string): Promise<void> {
  const res = await fetch(`/skills/${name}/reload`, { method: 'POST' })
  if (!res.ok) throw new Error(await res.text())
}

export async function uploadFile(file: File): Promise<{ path: string; size: number }> {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch('/api/upload', { method: 'POST', body: form })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}
