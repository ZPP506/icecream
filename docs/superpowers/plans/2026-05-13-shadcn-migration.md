# shadcn 全面迁移 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将前端所有原生 HTML 元素替换为 shadcn 组件，补齐缺失的 shadcn 原语，添加 Form 校验、HoverCard、Tabs、AlertDialog、Sheet 等新交互能力。

**Architecture:** 在现有 Vite + React + Tailwind + shadcn 基础上逐文件迁移，不动 hooks/stores/API，保持现有路由结构。新增 shadcn 组件通过 `shadcn add` 安装到 `src/components/ui/`，新增 npm 依赖仅限 `react-hook-form`、`@hookform/resolvers`、`zod`。

**Tech Stack:** React 18, Vite, Tailwind CSS 3, shadcn/ui (slate base), react-hook-form, zod, lucide-react

---

## File Map

| 文件 | 动作 |
|------|------|
| `frontend/src/components/ui/input.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/label.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/alert.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/alert-dialog.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/tooltip.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/separator.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/sheet.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/navigation-menu.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/form.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/hover-card.tsx` | 新增（shadcn add） |
| `frontend/src/components/ui/tabs.tsx` | 新增（shadcn add） |
| `frontend/src/components/setup/SetupPage.tsx` | 修改 |
| `frontend/src/components/layout/ConnectorBanner.tsx` | 修改 |
| `frontend/src/components/chat/AssistantMessage.tsx` | 修改 |
| `frontend/src/components/skills/SkillCard.tsx` | 修改 |
| `frontend/src/components/install/InstallPage.tsx` | 修改 |
| `frontend/src/components/install/InstallSteps.tsx` | 修改 |
| `frontend/src/components/layout/Sidebar.tsx` | 修改 |
| `frontend/src/components/layout/AppLayout.tsx` | 修改 |

---

## Task 1: 安装 shadcn 组件

**Files:**
- Create: `frontend/src/components/ui/input.tsx`、`label.tsx`、`alert.tsx`、`alert-dialog.tsx`、`tooltip.tsx`、`separator.tsx`、`sheet.tsx`、`navigation-menu.tsx`、`form.tsx`、`hover-card.tsx`、`tabs.tsx`

- [ ] **Step 1: 进入 frontend 目录并安装所有新 shadcn 组件**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx shadcn@latest add input label alert alert-dialog tooltip separator sheet navigation-menu form hover-card tabs --yes
```

预期输出：每个组件依次显示 `✓ Done` 或 `Installing ...`，最终 `src/components/ui/` 下出现 11 个新文件。

- [ ] **Step 2: 确认新文件存在**

```bash
ls src/components/ui/
```

预期输出包含：`alert-dialog.tsx`、`alert.tsx`、`form.tsx`、`hover-card.tsx`、`input.tsx`、`label.tsx`、`navigation-menu.tsx`、`separator.tsx`、`sheet.tsx`、`tabs.tsx`、`tooltip.tsx`

- [ ] **Step 3: Commit**

```bash
git add src/components/ui/
git commit -m "feat: add shadcn input label alert alert-dialog tooltip separator sheet navigation-menu form hover-card tabs"
```

---

## Task 2: 安装 npm 依赖

**Files:**
- Modify: `frontend/package.json`、`frontend/package-lock.json`

- [ ] **Step 1: 安装 react-hook-form、zod 及 resolver**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npm install react-hook-form @hookform/resolvers zod
```

预期输出：`added N packages` 且无 peer dependency error。

- [ ] **Step 2: 确认 package.json 中有这三个依赖**

```bash
grep -E "react-hook-form|@hookform|zod" package.json
```

预期输出：三行，各含版本号。

- [ ] **Step 3: Commit**

```bash
git add package.json package-lock.json
git commit -m "feat: add react-hook-form @hookform/resolvers zod"
```

---

## Task 3: 迁移 SetupPage

**Files:**
- Modify: `frontend/src/components/setup/SetupPage.tsx`

- [ ] **Step 1: 全量替换 SetupPage.tsx**

将文件内容替换为：

```tsx
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'

const schema = z.object({
  deepseek: z
    .string()
    .min(1, 'DeepSeek API Key 不能为空')
    .startsWith('sk-', 'Key 应以 sk- 开头'),
  tavily: z
    .string()
    .refine((v) => v === '' || v.startsWith('tvly-'), { message: 'Key 应以 tvly- 开头' })
    .default(''),
})

type FormValues = z.infer<typeof schema>

export function SetupPage() {
  const navigate = useNavigate()
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { deepseek: '', tavily: '' },
  })

  async function onSubmit(values: FormValues) {
    try {
      const res = await fetch('/setup/save-keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          anthropic_api_key: '',
          deepseek_api_key: values.deepseek,
          tavily_api_key: values.tavily ?? '',
        }),
      })
      if (!res.ok) throw new Error(await res.text())
      navigate('/')
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'An error occurred'
      form.setError('root', {
        message:
          msg === 'Failed to fetch' ? '网络错误，请检查本地后端是否正在运行。' : msg,
      })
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
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <FormField
              control={form.control}
              name="deepseek"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>DeepSeek API Key</FormLabel>
                  <FormControl>
                    <Input type="password" placeholder="sk-..." {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name="tavily"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Tavily API Key（可选）</FormLabel>
                  <FormControl>
                    <Input type="password" placeholder="tvly-..." {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            {form.formState.errors.root && (
              <p className="text-sm text-destructive">
                {form.formState.errors.root.message}
              </p>
            )}
            <Button
              type="submit"
              className="w-full"
              disabled={form.formState.isSubmitting || !form.watch('deepseek')}
            >
              {form.formState.isSubmitting ? '保存中...' : '保存并开始'}
            </Button>
          </form>
        </Form>
      </div>
    </div>
  )
}
```

- [ ] **Step 2: 类型检查**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx tsc --noEmit 2>&1 | head -30
```

预期：无输出（无 TypeScript 错误）。

- [ ] **Step 3: Commit**

```bash
git add src/components/setup/SetupPage.tsx
git commit -m "feat: migrate SetupPage to shadcn Form + Input + Label with zod validation"
```

---

## Task 4: 迁移 ConnectorBanner

**Files:**
- Modify: `frontend/src/components/layout/ConnectorBanner.tsx`

- [ ] **Step 1: 全量替换 ConnectorBanner.tsx**

```tsx
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { getHealth, probeLocalConnector } from '@/api/client'

export function ConnectorBanner() {
  const [show, setShow] = useState(false)

  useEffect(() => {
    let cancelled = false

    async function tick() {
      try {
        const [health, localOk] = await Promise.all([getHealth(), probeLocalConnector()])
        if (!cancelled) setShow(health.mode === 'cloud' && !localOk)
      } catch {
        if (!cancelled) setShow(false)
      }
    }

    tick()
    const id = setInterval(tick, 4000)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [])

  if (!show) return null

  return (
    <Alert className="rounded-none border-x-0 border-t-0 border-amber-200 bg-amber-50 text-amber-950 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
      <AlertTriangle className="h-4 w-4 !text-amber-600 dark:!text-amber-400" />
      <AlertDescription className="flex flex-wrap items-center justify-center gap-2">
        <span>
          本机文件、Shell、系统提醒尚未连接。完成一次下载/安装并运行 Local Connector 后即可使用。
        </span>
        <Button size="sm" asChild>
          <Link to="/install">一键下载并连接</Link>
        </Button>
      </AlertDescription>
    </Alert>
  )
}
```

- [ ] **Step 2: 类型检查**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx tsc --noEmit 2>&1 | head -30
```

预期：无输出。

- [ ] **Step 3: Commit**

```bash
git add src/components/layout/ConnectorBanner.tsx
git commit -m "feat: migrate ConnectorBanner to shadcn Alert"
```

---

## Task 5: 迁移 AssistantMessage

**Files:**
- Modify: `frontend/src/components/chat/AssistantMessage.tsx`

- [ ] **Step 1: 全量替换 AssistantMessage.tsx**

```tsx
import { useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { Check, Copy } from 'lucide-react'
import { Button } from '@/components/ui/button'

function CopyablePreBlock({ children, ...props }: React.HTMLAttributes<HTMLPreElement>) {
  const ref = useRef<HTMLPreElement>(null)
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    const code = ref.current?.textContent ?? ''
    navigator.clipboard.writeText(code).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  return (
    <div className="group relative">
      <pre ref={ref} {...props}>
        {children}
      </pre>
      <Button
        variant="ghost"
        size="icon"
        onClick={handleCopy}
        className="absolute right-2 top-2 h-6 w-6 opacity-0 transition-all group-hover:opacity-100"
      >
        {copied ? <Check size={12} /> : <Copy size={12} />}
      </Button>
    </div>
  )
}

interface Props {
  content: string
  streaming?: boolean
}

export function AssistantMessage({ content, streaming = false }: Props) {
  return (
    <div className="flex justify-start">
      <div className="max-w-[80%] rounded-2xl bg-white px-4 py-3 text-sm shadow-sm text-slate-800">
        <div className="prose prose-sm max-w-none prose-slate">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeHighlight]}
            components={{
              pre: CopyablePreBlock as React.ComponentType<React.HTMLAttributes<HTMLPreElement>>,
            }}
          >
            {content}
          </ReactMarkdown>
        </div>
        {streaming && (
          <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-foreground/70" />
        )}
      </div>
    </div>
  )
}
```

- [ ] **Step 2: 类型检查**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx tsc --noEmit 2>&1 | head -30
```

预期：无输出。

- [ ] **Step 3: Commit**

```bash
git add src/components/chat/AssistantMessage.tsx
git commit -m "feat: replace raw button with shadcn Button in AssistantMessage"
```

---

## Task 6: 迁移 SkillCard

**Files:**
- Modify: `frontend/src/components/skills/SkillCard.tsx`

- [ ] **Step 1: 全量替换 SkillCard.tsx**

```tsx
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
import {
  HoverCard,
  HoverCardContent,
  HoverCardTrigger,
} from '@/components/ui/hover-card'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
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
    <TooltipProvider>
      <HoverCard>
        <HoverCardTrigger asChild>
          <Card className="cursor-default">
            <CardHeader className="pb-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <CardTitle className="font-mono text-base">{skill.name}</CardTitle>
                  <CardDescription className="mt-0.5 line-clamp-1">
                    {skill.description}
                  </CardDescription>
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
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={!!busy}
                          onClick={() => run('Disable', () => postSkillDisable(skill.name))}
                        >
                          <PowerOff size={12} className="mr-1" />
                          {busy === 'Disable' ? 'Disabling…' : 'Disable'}
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent>禁用该 Skill</TooltipContent>
                    </Tooltip>
                  ) : (
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          variant="outline"
                          size="sm"
                          disabled={!!busy}
                          onClick={() => run('Enable', () => postSkillEnable(skill.name))}
                        >
                          <Power size={12} className="mr-1" />
                          {busy === 'Enable' ? 'Enabling…' : 'Enable'}
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent>启用该 Skill</TooltipContent>
                    </Tooltip>
                  )}
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={!!busy}
                        onClick={() => run('Reload', () => postSkillReload(skill.name))}
                      >
                        <RotateCcw size={12} className="mr-1" />
                        {busy === 'Reload' ? 'Reloading…' : 'Reload'}
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>重新加载该 Skill</TooltipContent>
                  </Tooltip>
                </div>
              </div>
            </CardContent>
          </Card>
        </HoverCardTrigger>
        <HoverCardContent className="w-80">
          <div className="space-y-2">
            <p className="font-mono text-sm font-semibold">{skill.name}</p>
            <p className="text-sm text-muted-foreground">{skill.description}</p>
            <p className="text-xs text-muted-foreground">版本：{skill.version}</p>
          </div>
        </HoverCardContent>
      </HoverCard>
    </TooltipProvider>
  )
}
```

- [ ] **Step 2: 类型检查**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx tsc --noEmit 2>&1 | head -30
```

预期：无输出。

- [ ] **Step 3: Commit**

```bash
git add src/components/skills/SkillCard.tsx
git commit -m "feat: add HoverCard and Tooltip to SkillCard"
```

---

## Task 7: 迁移 InstallPage + InstallSteps

**Files:**
- Modify: `frontend/src/components/install/InstallPage.tsx`
- Modify: `frontend/src/components/install/InstallSteps.tsx`

- [ ] **Step 1: 全量替换 InstallSteps.tsx**

```tsx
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
```

- [ ] **Step 2: 全量替换 InstallPage.tsx**

```tsx
import { useEffect, useMemo, useState } from 'react'
import { ExternalLink } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { getConnectorInstallInfo, type ConnectorInstallInfo } from '@/api/client'
import { useLocalConnector } from './LocalBackendDetector'
import { InstallSteps } from './InstallSteps'

function detectOS(): 'mac' | 'windows' | 'linux' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac')) return 'mac'
  if (ua.includes('win')) return 'windows'
  return 'linux'
}

function macChip(): 'arm64' | 'x86_64' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac') && (ua.includes('arm') || ua.includes('aarch64'))) return 'arm64'
  return 'x86_64'
}

const OSS_INSTALL_CMD =
  'curl -fsSL https://icecreamxin.oss-cn-beijing.aliyuncs.com/install-oss.sh | bash'

function openUrl(url: string) {
  window.open(url, '_blank', 'noopener,noreferrer')
}

interface CmdBlockProps {
  cmd: string
  successMsg: string
  onCopy: (cmd: string, msg: string) => void
}

function CmdBlock({ cmd, successMsg, onCopy }: CmdBlockProps) {
  return (
    <div className="flex items-center gap-2 rounded-md bg-muted px-3 py-2 font-mono text-xs">
      <span className="flex-1 select-all break-all">{cmd}</span>
      <Button
        size="sm"
        variant="ghost"
        className="h-6 shrink-0 px-2 text-xs"
        onClick={() => onCopy(cmd, successMsg)}
      >
        复制
      </Button>
    </div>
  )
}

export function InstallPage() {
  const os = detectOS()
  const chip = useMemo(() => (os === 'mac' ? macChip() : null), [os])
  const localStatus = useLocalConnector()
  const detected = localStatus === 'detected'
  const [info, setInfo] = useState<ConnectorInstallInfo | null>(null)

  useEffect(() => {
    getConnectorInstallInfo()
      .then(setInfo)
      .catch(() => toast.error('无法获取安装信息，请确认云端服务正常'))
  }, [])

  function copyText(text: string, okMsg: string) {
    navigator.clipboard.writeText(text).then(
      () => toast.success(okMsg),
      () => toast.error('复制失败，请手动选择复制'),
    )
  }

  const steps = [
    { label: '点击按钮下载或复制安装命令', done: detected },
    { label: '在本机完成安装后运行 chatbot-connector', done: detected },
    { label: '本页显示「已连接」', done: detected },
    { label: '返回聊天即可使用本机能力', done: detected },
  ]

  const dl = info?.downloads
  const scripts = info?.install_scripts

  const mgmtCmds = [
    {
      label: '暂停',
      desc: '停止服务，开机不再自动启动',
      cmd: 'launchctl bootout "gui/$(id -u)/com.chatbotagent.connector"',
    },
    {
      label: '重新启动',
      desc: '重新注册并启动服务',
      cmd: 'launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.chatbotagent.connector.plist',
    },
    {
      label: '卸载',
      desc: '彻底删除服务及所有文件',
      cmd: 'launchctl bootout "gui/$(id -u)/com.chatbotagent.connector" && rm -f ~/Library/LaunchAgents/com.chatbotagent.connector.plist && rm -f ~/.local/bin/chatbot-connector && rm -rf ~/.local/share/chatbot-connector',
    },
  ]

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">连接本机能力（Local Connector）</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          聊天仍在云端；本机代理只负责文件、Shell 与提醒。安装完成后保持网页打开，即可使用本机能力。
        </p>
      </div>

      {detected ? (
        <div className="space-y-4">
          <Card className="border-green-500/30 bg-green-500/10">
            <CardContent className="space-y-3 p-4">
              <p className="font-medium text-green-600 dark:text-green-400">
                ✓ 已连接本地 Local Connector
              </p>
              <Button asChild className="w-full">
                <a href="/" target="_self" rel="noreferrer">
                  返回聊天 <ExternalLink size={14} className="ml-1" />
                </a>
              </Button>
            </CardContent>
          </Card>

          {os === 'mac' && (
            <div className="space-y-2">
              <p className="text-sm font-medium text-muted-foreground">管理本地服务</p>
              {mgmtCmds.map(({ label, desc, cmd }) => (
                <Card key={label}>
                  <CardContent className="space-y-2 p-3">
                    <div className="flex items-baseline gap-2">
                      <span className="text-sm font-medium">{label}</span>
                      <span className="text-xs text-muted-foreground">{desc}</span>
                    </div>
                    <CmdBlock
                      cmd={cmd}
                      successMsg={`已复制「${label}」命令`}
                      onCopy={copyText}
                    />
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      ) : (
        <Tabs defaultValue={os}>
          <TabsList className="w-full">
            <TabsTrigger value="mac" className="flex-1">
              Mac
            </TabsTrigger>
            <TabsTrigger value="linux" className="flex-1">
              Linux
            </TabsTrigger>
            <TabsTrigger value="windows" className="flex-1">
              Windows
            </TabsTrigger>
          </TabsList>

          <TabsContent value="mac" className="space-y-3 pt-2">
            <Card>
              <CardContent className="space-y-2 p-4">
                <p className="text-sm font-medium">推荐：终端一键安装（自动识别芯片）</p>
                <CmdBlock
                  cmd={OSS_INSTALL_CMD}
                  successMsg="已复制，粘贴到终端回车即可"
                  onCopy={copyText}
                />
              </CardContent>
            </Card>
            <p className="text-sm font-medium">或手动下载安装包</p>
            {dl?.mac_arm64 && chip === 'arm64' && (
              <Button className="w-full" onClick={() => openUrl(dl.mac_arm64!)}>
                下载 Connector（Apple 芯片）
              </Button>
            )}
            {dl?.mac_x86_64 && chip === 'x86_64' && (
              <Button className="w-full" onClick={() => openUrl(dl.mac_x86_64!)}>
                下载 Connector（Intel）
              </Button>
            )}
            {scripts?.mac && (
              <Button
                variant="outline"
                className="w-full"
                onClick={() =>
                  copyText(
                    `curl -fsSL '${scripts.mac}' | sh`,
                    '已复制：在终端中粘贴并回车',
                  )
                }
              >
                一键复制安装命令（Mac）
              </Button>
            )}
            {!dl && (
              <p className="text-xs text-muted-foreground">
                管理员未配置安装包版本号，请使用上方命令行安装。
              </p>
            )}
          </TabsContent>

          <TabsContent value="linux" className="space-y-3 pt-2">
            <Card>
              <CardContent className="space-y-2 p-4">
                {dl?.linux_x64 && (
                  <Button className="w-full" onClick={() => openUrl(dl.linux_x64!)}>
                    下载 Connector（Linux x64）
                  </Button>
                )}
                {scripts?.linux && (
                  <Button
                    variant="outline"
                    className="w-full"
                    onClick={() =>
                      copyText(
                        `curl -fsSL '${scripts.linux}' | sh`,
                        '已复制：在终端中粘贴并回车',
                      )
                    }
                  >
                    一键复制安装命令（Linux）
                  </Button>
                )}
                {!dl?.linux_x64 && !scripts?.linux && (
                  <p className="text-xs text-muted-foreground">
                    管理员未配置安装包，请联系管理员。
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="windows" className="space-y-3 pt-2">
            <Card>
              <CardContent className="space-y-2 p-4">
                {dl?.windows_exe && (
                  <Button className="w-full" onClick={() => openUrl(dl.windows_exe!)}>
                    下载 Windows 安装包
                  </Button>
                )}
                {!dl?.windows_exe && (
                  <p className="text-xs text-muted-foreground">
                    管理员未配置 Windows 安装包，请联系管理员。
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
```

- [ ] **Step 3: 类型检查**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx tsc --noEmit 2>&1 | head -30
```

预期：无输出。

- [ ] **Step 4: Commit**

```bash
git add src/components/install/InstallPage.tsx src/components/install/InstallSteps.tsx
git commit -m "feat: add Tabs OS-switcher to InstallPage; add Separator to InstallSteps"
```

---

## Task 8: 迁移 Sidebar + AppLayout

**Files:**
- Modify: `frontend/src/components/layout/Sidebar.tsx`
- Modify: `frontend/src/components/layout/AppLayout.tsx`

- [ ] **Step 1: 全量替换 Sidebar.tsx**

```tsx
import { useState } from 'react'
import { Download, Menu, MessageSquare, PlusCircle, Trash2, Wrench } from 'lucide-react'
import { NavLink } from 'react-router-dom'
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
import {
  NavigationMenu,
  NavigationMenuItem,
  NavigationMenuLink,
  NavigationMenuList,
} from '@/components/ui/navigation-menu'
import { Separator } from '@/components/ui/separator'
import {
  Sheet,
  SheetContent,
  SheetTrigger,
} from '@/components/ui/sheet'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { cn } from '@/lib/utils'
import { useSessionStore } from '@/stores/sessionStore'

function SidebarContent() {
  const { sessions, currentSessionId, createSession, selectSession, deleteSession } =
    useSessionStore()

  return (
    <TooltipProvider>
      <div className="flex h-full flex-col">
        <NavigationMenu className="max-w-none px-2 py-2">
          <NavigationMenuList className="gap-1">
            <NavigationMenuItem>
              <NavLink to="/skills">
                {({ isActive }) => (
                  <NavigationMenuLink
                    className={cn(
                      'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
                      isActive && 'bg-muted',
                    )}
                  >
                    <Wrench size={15} /> Skills
                  </NavigationMenuLink>
                )}
              </NavLink>
            </NavigationMenuItem>
            <NavigationMenuItem>
              <NavLink to="/install">
                {({ isActive }) => (
                  <NavigationMenuLink
                    className={cn(
                      'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
                      isActive && 'bg-muted',
                    )}
                  >
                    <Download size={15} /> 本机连接
                  </NavigationMenuLink>
                )}
              </NavLink>
            </NavigationMenuItem>
          </NavigationMenuList>
        </NavigationMenu>

        <Separator />

        <div className="p-2">
          <Button
            variant="outline"
            size="sm"
            className="w-full justify-start gap-2"
            onClick={createSession}
          >
            <PlusCircle size={14} /> New Chat
          </Button>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto px-2">
          {sessions.map((session) => (
            <div
              key={session.id}
              className={cn(
                'group flex cursor-pointer items-center justify-between rounded-md px-2 py-1.5 text-sm transition-colors hover:bg-muted',
                currentSessionId === session.id && 'bg-muted font-medium',
              )}
              onClick={() => selectSession(session.id)}
            >
              <span className="flex min-w-0 items-center gap-1.5">
                <MessageSquare size={13} className="shrink-0 text-muted-foreground" />
                <span className="truncate">{session.title}</span>
              </span>
              <AlertDialog>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <AlertDialogTrigger asChild>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="h-5 w-5 shrink-0 opacity-0 group-hover:opacity-100"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <Trash2 size={12} />
                      </Button>
                    </AlertDialogTrigger>
                  </TooltipTrigger>
                  <TooltipContent>删除会话</TooltipContent>
                </Tooltip>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>删除会话</AlertDialogTitle>
                    <AlertDialogDescription>
                      确定要删除「{session.title}」吗？此操作无法撤销。
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>取消</AlertDialogCancel>
                    <AlertDialogAction
                      className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                      onClick={() => deleteSession(session.id)}
                    >
                      删除
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          ))}
        </nav>
      </div>
    </TooltipProvider>
  )
}

export function Sidebar() {
  return (
    <aside className="hidden h-full w-60 shrink-0 flex-col border-r bg-muted/30 md:flex">
      <SidebarContent />
    </aside>
  )
}

export function MobileSidebarTrigger() {
  const [open, setOpen] = useState(false)
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" className="md:hidden">
          <Menu size={20} />
        </Button>
      </SheetTrigger>
      <SheetContent side="left" className="w-60 p-0">
        <SidebarContent />
      </SheetContent>
    </Sheet>
  )
}
```

- [ ] **Step 2: 全量替换 AppLayout.tsx**

```tsx
import { Outlet } from 'react-router-dom'
import { ConnectorBanner } from './ConnectorBanner'
import { MobileSidebarTrigger, Sidebar } from './Sidebar'
import { useLocalRelay } from '@/hooks/useLocalRelay'
import { useSessionStore } from '@/stores/sessionStore'

export function AppLayout() {
  const sessionId = useSessionStore((s) => s.currentSessionId)
  useLocalRelay(sessionId)

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar />
      <main className="flex flex-1 flex-col overflow-hidden">
        <ConnectorBanner />
        <header className="flex items-center border-b px-3 py-2 md:hidden">
          <MobileSidebarTrigger />
        </header>
        <div className="min-h-0 flex-1 overflow-hidden">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
```

- [ ] **Step 3: 类型检查**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npx tsc --noEmit 2>&1 | head -30
```

预期：无输出。

- [ ] **Step 4: 构建验证**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npm run build 2>&1 | tail -20
```

预期：输出 `✓ built in Xs`，无 error。

- [ ] **Step 5: Commit**

```bash
git add src/components/layout/Sidebar.tsx src/components/layout/AppLayout.tsx
git commit -m "feat: migrate Sidebar to NavigationMenu + AlertDialog + Tooltip + Sheet; add mobile support"
```

---

## 验收清单

完成所有 task 后，启动开发服务器手动验证：

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent/frontend
npm run dev
```

- [ ] `/setup` 页：输入不合法时显示红色提示文字；格式正确时可提交
- [ ] 主界面顶部：有 Local Connector 未连接时显示 Alert 警告条
- [ ] 聊天界面：hover 代码块时显示 Button 复制图标（不是裸 button）
- [ ] `/skills` 页：hover SkillCard 显示 HoverCard；操作按钮 hover 显示 Tooltip
- [ ] `/install` 页：顶部显示 Mac/Linux/Windows Tabs，当前 OS 默认选中
- [ ] Sidebar：删除会话时弹出 AlertDialog 二次确认
- [ ] Sidebar：删除按钮 hover 时显示"删除会话" Tooltip
- [ ] 移动端（浏览器宽度 < 768px）：Sidebar 隐藏，顶部出现汉堡按钮，点击打开 Sheet
