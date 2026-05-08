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

export async function getConnectorStatus(): Promise<{ connector_id: string; connected: boolean }> {
  const res = await fetch('/connector/status')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export async function getHealth(): Promise<{ status: string; mode: string }> {
  const res = await fetch('/health')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export type ConnectorInstallInfo = {
  backend_mode: string
  connector_id: string
  connector_ws_url: string
  connector_token: string
  downloads: Record<string, string> | null
  install_scripts: { mac: string; linux: string }
  shell_quick_start: string
  curl_install: { mac: string; linux: string }
}

export async function getConnectorInstallInfo(): Promise<ConnectorInstallInfo> {
  const res = await fetch('/connector/install-info')
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}
