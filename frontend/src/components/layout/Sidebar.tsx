import { useEffect, useState } from 'react'
import {
  ChevronLeft,
  ChevronRight,
  Download,
  KeyRound,
  Moon,
  PlusCircle,
  Sun,
  Trash2,
  Wrench,
} from 'lucide-react'
import { NavLink, useNavigate } from 'react-router-dom'
import { useTheme } from 'next-themes'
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
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { getSessionHistory, getHealth, probeLocalConnector } from '@/api/client'
import { cn } from '@/lib/utils'
import { useChatStore } from '@/stores/chatStore'
import { useSessionStore } from '@/stores/sessionStore'
import type { Message } from '@/types'

const logoSrc = `${import.meta.env.BASE_URL}logo.png`
const COLLAPSED_KEY = 'sidebar-collapsed'

function useConnectorStatus() {
  const [connected, setConnected] = useState<boolean | null>(null)

  useEffect(() => {
    let cancelled = false
    async function tick() {
      try {
        const [health, localOk] = await Promise.all([getHealth(), probeLocalConnector()])
        if (!cancelled) setConnected(!(health.mode === 'cloud' && !localOk))
      } catch {
        if (!cancelled) setConnected(null)
      }
    }
    tick()
    const id = setInterval(tick, 4000)
    return () => { cancelled = true; clearInterval(id) }
  }, [])

  return connected
}

function ThemeToggle({ collapsed }: { collapsed: boolean }) {
  const { theme, setTheme } = useTheme()
  const isDark = theme === 'dark'

  const btn = (
    <Button
      variant="ghost"
      size="sm"
      onClick={() => setTheme(isDark ? 'light' : 'dark')}
      className={cn(
        'w-full justify-start gap-2.5 text-muted-foreground hover:text-foreground',
        collapsed && 'justify-center px-2',
      )}
    >
      {isDark
        ? <Sun size={15} strokeWidth={1.8} className="shrink-0" />
        : <Moon size={15} strokeWidth={1.8} className="shrink-0" />}
      {!collapsed && <span className="truncate">{isDark ? '浅色模式' : '深色模式'}</span>}
    </Button>
  )

  if (collapsed) {
    return (
      <Tooltip>
        <TooltipTrigger asChild>{btn}</TooltipTrigger>
        <TooltipContent side="right">{isDark ? '浅色模式' : '深色模式'}</TooltipContent>
      </Tooltip>
    )
  }
  return btn
}

function ConnectorDot({ connected }: { connected: boolean | null }) {
  if (connected === null) return null
  return (
    <span
      className={cn(
        'ml-auto h-1.5 w-1.5 shrink-0 rounded-full',
        connected ? 'bg-emerald-500' : 'bg-zinc-400 dark:bg-zinc-600',
      )}
    />
  )
}

interface SidebarContentProps {
  collapsed?: boolean
  onNavigate?: () => void
  onToggleCollapse?: () => void
}

function SidebarContent({ collapsed = false, onNavigate, onToggleCollapse }: SidebarContentProps) {
  const navigate = useNavigate()
  const messagesBySession = useChatStore((s) => s.messages)
  const setMessages = useChatStore((s) => s.setMessages)
  const { sessions, currentSessionId, createSession, selectSession, deleteSession } =
    useSessionStore()
  const connected = useConnectorStatus()

  useEffect(() => {
    let cancelled = false
    for (const session of sessions) {
      if (useChatStore.getState().messages[session.id] !== undefined) continue
      getSessionHistory(session.id)
        .then(({ messages: raw }) => {
          if (cancelled) return
          const mapped: Message[] = raw
            .filter((m) => m.role === 'user' || m.role === 'assistant')
            .map((m) => ({
              id: String(m.id),
              role: m.role as 'user' | 'assistant',
              content: m.content,
              createdAt: m.created_at,
            }))
          setMessages(session.id, mapped)
        })
        .catch(() => {})
    }
    return () => { cancelled = true }
  }, [sessions, setMessages])

  function goToChat() {
    navigate('/')
    onNavigate?.()
  }

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      'flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition-colors',
      'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
      isActive && 'bg-accent text-accent-foreground font-medium',
      collapsed && 'justify-center px-2',
    )

  return (
    <div className="flex h-full min-h-0 flex-col">
      {/* Header */}
      <div className={cn(
        'group flex shrink-0 items-center px-3 py-3',
        collapsed ? 'justify-center' : 'justify-between',
      )}>
        {!collapsed && (
          <div className="flex min-w-0 items-center gap-2.5">
            <img src={logoSrc} alt="" className="h-7 w-7 shrink-0 rounded-lg object-cover" />
            <div className="min-w-0 leading-tight">
              <div className="truncate text-sm font-semibold">雪糕</div>
              <div className="truncate text-[11px] text-muted-foreground">icecream</div>
            </div>
          </div>
        )}
        {collapsed && (
          <img src={logoSrc} alt="" className="h-7 w-7 shrink-0 rounded-lg object-cover" />
        )}
        {onToggleCollapse && (
          <Button
            variant="ghost"
            size="icon"
            onClick={onToggleCollapse}
            className={cn(
              'h-6 w-6 text-muted-foreground',
              !collapsed && 'opacity-0 group-hover:opacity-100',
            )}
          >
            {collapsed
              ? <ChevronRight size={14} strokeWidth={2} />
              : <ChevronLeft size={14} strokeWidth={2} />}
          </Button>
        )}
      </div>

      {/* New chat */}
      <div className={cn('shrink-0 px-2 pb-2', collapsed && 'flex justify-center')}>
        {collapsed ? (
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="h-8 w-8 text-muted-foreground hover:text-foreground"
                onClick={() => { createSession(); goToChat() }}
              >
                <PlusCircle size={16} strokeWidth={1.8} />
              </Button>
            </TooltipTrigger>
            <TooltipContent side="right">新对话</TooltipContent>
          </Tooltip>
        ) : (
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start gap-2 text-muted-foreground hover:text-foreground"
            onClick={() => { createSession(); goToChat() }}
          >
            <PlusCircle size={15} strokeWidth={1.8} className="shrink-0" />
            新对话
          </Button>
        )}
      </div>

      <div className="mx-3 mb-1 h-px bg-border" />

      {/* Session list */}
      {!collapsed && (
        <nav className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 py-1">
          {sessions.length === 0 && (
            <p className="px-2 py-4 text-center text-xs text-muted-foreground">暂无对话</p>
          )}
          {sessions.map((session) => {
            const msgs = messagesBySession[session.id]
            const firstUserMsg = msgs?.find((m) => m.role === 'user')
            const title = session.title || firstUserMsg?.content?.slice(0, 30) || '新对话'
            const isActive = currentSessionId === session.id

            return (
              <div
                key={session.id}
                role="button"
                tabIndex={0}
                className={cn(
                  'group flex cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-sm transition-colors',
                  'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                  isActive && 'bg-accent text-accent-foreground font-medium',
                )}
                onClick={() => { selectSession(session.id); goToChat() }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault()
                    selectSession(session.id)
                    goToChat()
                  }
                }}
              >
                <span className="min-w-0 flex-1 truncate">{title}</span>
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
                          <Trash2 size={11} />
                        </Button>
                      </AlertDialogTrigger>
                    </TooltipTrigger>
                    <TooltipContent>删除会话</TooltipContent>
                  </Tooltip>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>删除会话</AlertDialogTitle>
                      <AlertDialogDescription>
                        确定要删除「{title}」吗？此操作无法撤销。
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
            )
          })}
        </nav>
      )}
      {collapsed && <div className="flex-1" />}

      <div className="mx-3 mt-1 h-px bg-border" />

      {/* Bottom nav */}
      <div className={cn('shrink-0 space-y-0.5 px-2 py-2', collapsed && 'flex flex-col items-center')}>
        {collapsed ? (
          <>
            <Tooltip>
              <TooltipTrigger asChild>
                <NavLink
                  to="/secrets"
                  className={({ isActive }) =>
                    cn(
                      'flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground',
                      isActive && 'bg-accent text-accent-foreground',
                    )
                  }
                  onClick={onNavigate}
                >
                  <KeyRound size={15} strokeWidth={1.8} />
                </NavLink>
              </TooltipTrigger>
              <TooltipContent side="right">密钥管理</TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <NavLink
                  to="/skills"
                  className={({ isActive }) =>
                    cn(
                      'flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground',
                      isActive && 'bg-accent text-accent-foreground',
                    )
                  }
                  onClick={onNavigate}
                >
                  <Wrench size={15} strokeWidth={1.8} />
                </NavLink>
              </TooltipTrigger>
              <TooltipContent side="right">Skills</TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <NavLink
                  to="/install"
                  className={({ isActive }) =>
                    cn(
                      'relative flex h-8 w-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground',
                      isActive && 'bg-accent text-accent-foreground',
                    )
                  }
                  onClick={onNavigate}
                >
                  <Download size={15} strokeWidth={1.8} />
                  <ConnectorDot connected={connected} />
                </NavLink>
              </TooltipTrigger>
              <TooltipContent side="right">
                本机连接 · {connected ? '已连接' : '未连接'}
              </TooltipContent>
            </Tooltip>
            <ThemeToggle collapsed />
          </>
        ) : (
          <>
            <NavLink to="/secrets" className={navLinkClass} onClick={onNavigate}>
              <KeyRound size={15} strokeWidth={1.8} className="shrink-0" />
              <span className="truncate">密钥管理</span>
            </NavLink>
            <NavLink to="/skills" className={navLinkClass} onClick={onNavigate}>
              <Wrench size={15} strokeWidth={1.8} className="shrink-0" />
              <span className="truncate">Skills</span>
            </NavLink>
            <NavLink to="/install" className={navLinkClass} onClick={onNavigate}>
              <Download size={15} strokeWidth={1.8} className="shrink-0" />
              <span className="min-w-0 flex-1 truncate">本机连接</span>
              {connected === true ? (
                <span className="shrink-0 rounded-md bg-emerald-500/12 px-1.5 py-0.5 text-[10px] font-medium tabular-nums text-emerald-700 dark:text-emerald-400">
                  已连接
                </span>
              ) : connected === false ? (
                <span className="shrink-0 rounded-md bg-muted px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground">
                  未连接
                </span>
              ) : (
                <ConnectorDot connected={connected} />
              )}
            </NavLink>
            <ThemeToggle collapsed={false} />
          </>
        )}
      </div>
    </div>
  )
}

export function Sidebar() {
  const [collapsed, setCollapsed] = useState(() => {
    try { return localStorage.getItem(COLLAPSED_KEY) === 'true' } catch { return false }
  })

  const toggle = () =>
    setCollapsed((prev) => {
      const next = !prev
      try { localStorage.setItem(COLLAPSED_KEY, String(next)) } catch {}
      return next
    })

  return (
    <aside
      className={cn(
        'hidden h-full shrink-0 flex-col border-r bg-background md:flex',
        'transition-[width] duration-200 ease-in-out',
        collapsed ? 'w-16' : 'w-[256px]',
      )}
    >
      <SidebarContent collapsed={collapsed} onToggleCollapse={toggle} />
    </aside>
  )
}

export function MobileSidebarTrigger() {
  const [open, setOpen] = useState(false)
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <SheetTrigger asChild>
        <Button variant="ghost" size="icon" className="md:hidden">
          <ChevronRight size={20} />
        </Button>
      </SheetTrigger>
      <SheetContent side="left" className="w-[256px] bg-background p-0">
        <SheetHeader className="sr-only">
          <SheetTitle>导航菜单</SheetTitle>
        </SheetHeader>
        <SidebarContent onNavigate={() => setOpen(false)} />
      </SheetContent>
    </Sheet>
  )
}
