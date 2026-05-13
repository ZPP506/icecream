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
          雪糕还没连接你的电脑，文件操作、命令执行和系统提醒暂不可用。
        </span>
        <Button size="sm" asChild>
          <Link to="/install">帮雪糕连上电脑</Link>
        </Button>
      </AlertDescription>
    </Alert>
  )
}
