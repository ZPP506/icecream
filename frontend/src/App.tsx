import { Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from '@/components/ui/sonner'
import { TooltipProvider } from '@/components/ui/tooltip'
import { AppLayout } from '@/components/layout/AppLayout'
import { ChatPage } from '@/components/chat/ChatPage'
import { SkillsPage } from '@/components/skills/SkillsPage'
import { SetupPage } from '@/components/setup/SetupPage'
import { InstallPage } from '@/components/install/InstallPage'
import { SecretsPage } from '@/components/settings/SecretsPage'

export default function App() {
  return (
    <TooltipProvider>
      <Routes>
        <Route path="setup" element={<SetupPage />} />
        <Route element={<AppLayout />}>
          <Route index element={<ChatPage />} />
          <Route path="skills" element={<SkillsPage />} />
          <Route path="install" element={<InstallPage />} />
          <Route path="secrets" element={<SecretsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
      <Toaster />
    </TooltipProvider>
  )
}
