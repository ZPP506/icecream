import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'

export function SetupPage() {
  const navigate = useNavigate()
  const [anthropic, setAnthropic] = useState('')
  const [deepseek, setDeepseek] = useState('')
  const [tavily, setTavily] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const res = await fetch('/setup/save-keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          anthropic_api_key: anthropic,
          deepseek_api_key: deepseek,
          tavily_api_key: tavily,
        }),
      })
      if (!res.ok) throw new Error(await res.text())
      navigate('/')
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'An error occurred'
      setError(msg === 'Failed to fetch' ? '网络错误，请检查本地后端是否正在运行。' : msg)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <div className="w-full max-w-md space-y-6">
        <div>
          <h1 className="text-2xl font-bold">欢迎使用 ChatBot-Agent</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            请填写你的 API Key，保存后即可开始使用。
          </p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <label className="text-sm font-medium">Anthropic API Key</label>
            <input
              type="password"
              value={anthropic}
              onChange={e => setAnthropic(e.target.value)}
              placeholder="sk-ant-..."
              required
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">DeepSeek API Key（可选）</label>
            <input
              type="password"
              value={deepseek}
              onChange={e => setDeepseek(e.target.value)}
              placeholder="sk-..."
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Tavily API Key（可选）</label>
            <input
              type="password"
              value={tavily}
              onChange={e => setTavily(e.target.value)}
              placeholder="tvly-..."
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
            />
          </div>
          {error && <p className="text-sm text-destructive">{error}</p>}
          <Button type="submit" className="w-full" disabled={saving || !anthropic}>
            {saving ? '保存中...' : '保存并开始'}
          </Button>
        </form>
      </div>
    </div>
  )
}
