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
  NavigationMenuList,
} from '@/components/ui/navigation-menu'
import { Separator } from '@/components/ui/separator'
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
import { cn } from '@/lib/utils'
import { useSessionStore } from '@/stores/sessionStore'

function SidebarContent() {
  const { sessions, currentSessionId, createSession, selectSession, deleteSession } =
    useSessionStore()

  return (
    <div className="flex h-full flex-col">
        <div className="flex items-center gap-2 px-3 py-3">
          <img src="/logo.png" alt="雪糕" className="h-8 w-8 rounded-lg object-cover" />
          <div className="flex flex-col leading-tight">
            <span className="text-sm font-semibold">雪糕</span>
            <span className="text-[10px] text-muted-foreground">Chatbot AI 个人助手</span>
          </div>
        </div>
        <Separator />
        <NavigationMenu className="max-w-none px-2 py-2">
          <NavigationMenuList className="gap-1">
            <NavigationMenuItem>
              <NavLink
                to="/skills"
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
                    isActive && 'bg-muted',
                  )
                }
              >
                <Wrench size={15} /> Skills
              </NavLink>
            </NavigationMenuItem>
            <NavigationMenuItem>
              <NavLink
                to="/install"
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-1.5 rounded-md px-2 py-1 text-sm font-medium transition-colors hover:bg-muted',
                    isActive && 'bg-muted',
                  )
                }
              >
                <Download size={15} /> 本机连接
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
              role="button"
              tabIndex={0}
              className={cn(
                'group flex cursor-pointer items-center justify-between rounded-md px-2 py-1.5 text-sm transition-colors hover:bg-muted',
                currentSessionId === session.id && 'bg-muted font-medium',
              )}
              onClick={() => selectSession(session.id)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  selectSession(session.id)
                }
              }}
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
        <SheetHeader className="sr-only">
          <SheetTitle>导航菜单</SheetTitle>
        </SheetHeader>
        <SidebarContent />
      </SheetContent>
    </Sheet>
  )
}
