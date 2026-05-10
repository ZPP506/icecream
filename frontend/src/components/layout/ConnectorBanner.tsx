import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getHealth, probeLocalConnector } from '@/api/client'
import { Button } from '@/components/ui/button'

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
    <div className="flex flex-wrap items-center justify-center gap-2 border-b border-amber-200 bg-amber-50 px-3 py-2 text-center text-sm text-amber-950 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
      <span>
        本机文件、Shell、系统提醒尚未连接。完成一次下载/安装并运行 Local Connector 后即可使用。
      </span>
      <Button size="sm" asChild>
        <Link to="/install">一键下载并连接</Link>
      </Button>
    </div>
  )
}
