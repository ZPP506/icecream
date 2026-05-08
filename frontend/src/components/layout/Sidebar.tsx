import { Download, MessageSquare, PlusCircle, Trash2, Wrench } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useSessionStore } from '@/stores/sessionStore'

export function Sidebar() {
  const { sessions, currentSessionId, createSession, selectSession, deleteSession } =
    useSessionStore()

  return (
    <aside className="flex h-full w-60 shrink-0 flex-col border-r bg-muted/30">
      <div className="flex items-center gap-1 border-b p-3">
        <NavLink
          to="/skills"
          className={({ isActive }) =>
            cn(
              'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
              isActive && 'bg-muted'
            )
          }
        >
          <Wrench size={15} /> Skills
        </NavLink>
        <NavLink
          to="/install"
          className={({ isActive }) =>
            cn(
              'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
              isActive && 'bg-muted'
            )
          }
        >
          <Download size={15} /> 本机连接
        </NavLink>
      </div>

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
              currentSessionId === session.id && 'bg-muted font-medium'
            )}
            onClick={() => selectSession(session.id)}
          >
            <span className="flex min-w-0 items-center gap-1.5">
              <MessageSquare size={13} className="shrink-0 text-muted-foreground" />
              <span className="truncate">{session.title}</span>
            </span>
            <Button
              variant="ghost"
              size="icon"
              className="h-5 w-5 shrink-0 opacity-0 group-hover:opacity-100"
              onClick={(e) => {
                e.stopPropagation()
                deleteSession(session.id)
              }}
            >
              <Trash2 size={12} />
            </Button>
          </div>
        ))}
      </nav>
    </aside>
  )
}
