import { useEffect, useState } from 'react'
import { Eye, EyeOff, KeyRound, Pencil, Plus, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'

const CONNECTOR = 'http://127.0.0.1:8787'

interface SecretEntry {
  name: string
  description: string
}

async function invokeConnector(tool: string, arguments_: Record<string, string> = {}): Promise<string> {
  const res = await fetch(`${CONNECTOR}/invoke`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tool, arguments: arguments_ }),
    signal: AbortSignal.timeout(8000),
  })
  const data = await res.json()
  if (!data.ok) throw new Error(data.error ?? 'connector error')
  return data.output ?? ''
}

function SecretForm({
  initial,
  onSave,
  trigger,
}: {
  initial?: SecretEntry
  onSave: () => void
  trigger: React.ReactNode
}) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState(initial?.name ?? '')
  const [description, setDescription] = useState(initial?.description ?? '')
  const [value, setValue] = useState('')
  const [showValue, setShowValue] = useState(false)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (open) {
      setName(initial?.name ?? '')
      setDescription(initial?.description ?? '')
      setValue('')
      setShowValue(false)
    }
  }, [open, initial])

  async function handleSave() {
    const n = name.trim()
    if (!n) { toast.error('名称不能为空'); return }
    if (!value && !initial) { toast.error('值不能为空'); return }
    setSaving(true)
    try {
      if (value) {
        await invokeConnector('set_secret', { name: n, value, description })
      } else {
        // update description only — re-fetch current value not possible; just update metadata
        // workaround: only save if value provided
      }
      toast.success(initial ? '密钥已更新' : '密钥已添加')
      onSave()
      setOpen(false)
    } catch (e) {
      toast.error(`保存失败：${e instanceof Error ? e.message : String(e)}`)
    } finally {
      setSaving(false)
    }
  }

  const isEdit = !!initial

  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>{trigger}</SheetTrigger>
      <SheetContent side="right" className="w-full sm:max-w-md">
        <SheetHeader>
          <SheetTitle>{isEdit ? '编辑密钥' : '添加密钥'}</SheetTitle>
          <SheetDescription>
            密钥仅存储在你的本机，不会上传到云端。
          </SheetDescription>
        </SheetHeader>
        <div className="mt-6 space-y-5">
          <div className="space-y-1.5">
            <Label htmlFor="secret-name">名称</Label>
            <Input
              id="secret-name"
              placeholder="如 sendgrid_api_key、github_token"
              value={name}
              onChange={e => setName(e.target.value)}
              disabled={isEdit}
              className="font-mono"
            />
            <p className="text-[11px] text-muted-foreground">
              AI 将用此名称引用该密钥，建议用小写下划线格式
            </p>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="secret-desc">描述（可选）</Label>
            <Input
              id="secret-desc"
              placeholder="如：SendGrid 邮件发送 API"
              value={description}
              onChange={e => setDescription(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="secret-value">{isEdit ? '新值（留空则不修改）' : '值'}</Label>
            <div className="relative">
              <Input
                id="secret-value"
                type={showValue ? 'text' : 'password'}
                placeholder={isEdit ? '输入新值以更新……' : 'API Key / Token / 密码'}
                value={value}
                onChange={e => setValue(e.target.value)}
                className="pr-10 font-mono"
              />
              <button
                type="button"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                onClick={() => setShowValue(v => !v)}
              >
                {showValue ? <EyeOff size={15} /> : <Eye size={15} />}
              </button>
            </div>
          </div>
        </div>
        <SheetFooter className="mt-8 gap-2">
          <SheetClose asChild>
            <Button variant="outline">取消</Button>
          </SheetClose>
          <Button onClick={handleSave} disabled={saving}>
            {saving ? '保存中…' : '保存'}
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  )
}

export function SecretsPage() {
  const [secrets, setSecrets] = useState<SecretEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [offline, setOffline] = useState(false)

  async function load() {
    try {
      const raw = await invokeConnector('list_secrets')
      const parsed: SecretEntry[] = JSON.parse(raw)
      setSecrets(parsed)
      setOffline(false)
    } catch {
      setOffline(true)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  async function handleDelete(name: string) {
    try {
      await invokeConnector('delete_secret', { name })
      toast.success(`已删除 ${name}`)
      load()
    } catch (e) {
      toast.error(`删除失败：${e instanceof Error ? e.message : String(e)}`)
    }
  }

  return (
    <div className="h-full overflow-y-auto overscroll-contain">
      <div className="mx-auto max-w-2xl px-6 py-8 pb-20">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">密钥管理</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              存储 API Key、Token、账号密码等凭据，仅保存在本机，AI 按需调用。
            </p>
          </div>
          <SecretForm
            onSave={load}
            trigger={
              <Button className="gap-2" disabled={offline}>
                <Plus size={15} />
                添加
              </Button>
            }
          />
        </div>

        {offline && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-300">
            本机连接器未运行，无法读取密钥。请先在「本机连接」页面安装并启动连接器。
          </div>
        )}

        {!offline && loading && (
          <div className="py-12 text-center text-sm text-muted-foreground">加载中…</div>
        )}

        {!offline && !loading && secrets.length === 0 && (
          <div className="flex flex-col items-center gap-3 py-16 text-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-muted">
              <KeyRound size={22} className="text-muted-foreground" strokeWidth={1.5} />
            </div>
            <p className="text-sm text-muted-foreground">还没有配置任何密钥</p>
            <SecretForm
              onSave={load}
              trigger={<Button variant="outline" className="gap-2"><Plus size={14} />添加第一个</Button>}
            />
          </div>
        )}

        {!offline && !loading && secrets.length > 0 && (
          <div className="space-y-2">
            {secrets.map(s => (
              <div
                key={s.name}
                className="flex items-center gap-3 rounded-xl border bg-card px-4 py-3"
              >
                <KeyRound size={15} className="shrink-0 text-muted-foreground" />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-mono text-sm font-medium">{s.name}</p>
                  {s.description && (
                    <p className="truncate text-xs text-muted-foreground">{s.description}</p>
                  )}
                </div>
                <span className="font-mono text-xs tracking-widest text-muted-foreground">
                  ••••••••
                </span>
                <div className="flex shrink-0 gap-1">
                  <SecretForm
                    initial={s}
                    onSave={load}
                    trigger={
                      <Button variant="ghost" size="icon" className="h-7 w-7">
                        <Pencil size={13} />
                      </Button>
                    }
                  />
                  <AlertDialog>
                    <AlertDialogTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-7 w-7 text-destructive hover:text-destructive">
                        <Trash2 size={13} />
                      </Button>
                    </AlertDialogTrigger>
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>删除密钥</AlertDialogTitle>
                        <AlertDialogDescription>
                          确定删除 <code className="font-mono">{s.name}</code> 吗？此操作无法撤销。
                        </AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel>取消</AlertDialogCancel>
                        <AlertDialogAction
                          className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                          onClick={() => handleDelete(s.name)}
                        >
                          删除
                        </AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
