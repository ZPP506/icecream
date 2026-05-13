import { useEffect, useState } from 'react'
import {
  ChevronLeft,
  ChevronRight,
  Download,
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
    <button
      onClick={() => setTheme(isDark ? 'light' : 'dark')}
      className={cn(
        'flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition-colors',
        'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
        collapsed && 'justify-center px-2',
      )}
    >
      {isDark
        ? <Sun size={16} strokeWidth={1.8} className="shrink-0" />
        : <Moon size={16} strokeWidth={1.8} className="shrink-0" />}
      {!collapsed && (
        <span className="truncate">{isDark ? '浅色模式' : '深色模式'}</span>
      )}
    </button>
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
        connected ? 'bg-emerald-400' : 'bg-zinc-500',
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
      'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100',
      isActive && 'bg-zinc-800 text-zinc-100',
      collapsed && 'justify-center px-2',
    )

  return (
    <div className="flex h-full min-h-0 flex-col bg-zinc-900">
      {/* Header */}
      <div className={cn('group flex shrink-0 items-center px-3 py-3', collapsed ? 'justify-center' : 'justify-between')}>
        {!collapsed && (
          <div className="flex min-w-0 items-center gap-2.5">
            <img src={logoSrc} alt="" className="h-7 w-7 shrink-0 rounded-lg object-cover" />
            <div className="min-w-0 leading-tight">
              <div className="truncate text-sm font-semibold text-zinc-100">雪糕</div>
              <div className="truncate text-[11px] text-zinc-500">icecream</div>
            </div>
          </div>
        )}
        {collapsed && (
          <img src={logoSrc} alt="" className="h-7 w-7 shrink-0 rounded-lg object-cover" />
        )}
        {onToggleCollapse && (
          <button
            onClick={onToggleCollapse}
            className={cn(
              'rounded-md p-1 text-zinc-500 transition-all hover:bg-zinc-800 hover:text-zinc-300',
              collapsed ? 'mt-0' : 'opacity-0 group-hover:opacity-100',
            )}
          >
            {collapsed
              ? <ChevronRight size={14} strokeWidth={2} />
              : <ChevronLeft size={14} strokeWidth={2} />}
          </button>
        )}
      </div>

      {/* New chat button */}
      <div className={cn('shrink-0 px-2 pb-2', collapsed && 'flex justify-center')}>
        {collapsed ? (
          <Tooltip>
            <TooltipTrigger asChild>
              <button
                onClick={() => { createSession(); goToChat() }}
                className="flex h-8 w-8 items-center justify-center rounded-lg text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-100"
              >
                <PlusCircle size={16} strokeWidth={1.8} />
              </button>
            </TooltipTrigger>
            <TooltipContent side="right">新对话</TooltipContent>
          </Tooltip>
        ) : (
          <button
            onClick={() => { createSession(); goToChat() }}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-100"
          >
            <PlusCircle size={15} strokeWidth={1.8} className="shrink-0" />
            <span>新对话</span>
          </button>
        )}
      </div>

      {/* Divider */}
      <div className="mx-3 mb-1 h-px bg-zinc-800" />

      {/* Session list */}
      {!collapsed && (
        <nav className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-2 py-1">
          {sessions.length === 0 && (
            <p className="px-2 py-4 text-center text-xs text-zinc-600">暂无对话</p>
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
                  'group flex cursor-pointer items-center justify-between rounded-lg px-2 py-2 text-sm transition-colors',
                  'text-zinc-400 hover:bg-zinc-800 hover:text-zinc-200',
                  isActive && 'bg-zinc-800 text-zinc-100',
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
                          className="h-5 w-5 shrink-0 opacity-0 hover:bg-zinc-700 hover:text-zinc-200 group-hover:opacity-100"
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

      {/* Divider */}
      <div className="mx-3 mt-1 h-px bg-zinc-800" />

      {/* Bottom nav */}
      <div className={cn('shrink-0 space-y-0.5 px-2 py-2', collapsed && 'flex flex-col items-center')}>
        {collapsed ? (
          <>
            <Tooltip>
              <TooltipTrigger asChild>
                <NavLink
                  to="/skills"
                  className={({ isActive }) =>
                    cn(
                      'flex h-8 w-8 items-center justify-center rounded-lg text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-100',
                      isActive && 'bg-zinc-800 text-zinc-100',
                    )
                  }
                  onClick={onNavigate}
                >
                  <Wrench size={16} strokeWidth={1.8} />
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
                      'relative flex h-8 w-8 items-center justify-center rounded-lg text-zinc-400 transition-colors hover:bg-zinc-800 hover:text-zinc-100',
                      isActive && 'bg-zinc-800 text-zinc-100',
                    )
                  }
                  onClick={onNavigate}
                >
                  <Download size={16} strokeWidth={1.8} />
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
            <NavLink to="/skills" className={navLinkClass} onClick={onNavigate}>
              <Wrench size={15} strokeWidth={1.8} className="shrink-0" />
              <span className="truncate">Skills</span>
            </NavLink>
            <NavLink to="/install" className={navLinkClass} onClick={onNavigate}>
              <Download size={15} strokeWidth={1.8} className="shrink-0" />
              <span className="flex-1 truncate">本机连接</span>
              <ConnectorDot connected={connected} />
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
        'hidden h-full shrink-0 flex-col border-r border-zinc-800 md:flex',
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
      <SheetContent side="left" className="w-[256px] border-zinc-800 p-0">
        <SheetHeader className="sr-only">
          <SheetTitle>导航菜单</SheetTitle>
        </SheetHeader>
        <SidebarContent onNavigate={() => setOpen(false)} />
      </SheetContent>
    </Sheet>
  )
}
