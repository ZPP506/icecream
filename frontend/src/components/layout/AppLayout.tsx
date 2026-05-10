import { Outlet } from 'react-router-dom'
import { ConnectorBanner } from './ConnectorBanner'
import { Sidebar } from './Sidebar'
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
        <div className="min-h-0 flex-1 overflow-hidden">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
