import { useEffect, useMemo, useState } from 'react'
import { Button } from '@/components/ui/button'
import { toast } from 'sonner'
import { getConnectorInstallInfo, type ConnectorInstallInfo } from '@/api/client'
import { useLocalConnector } from './LocalBackendDetector'
import { InstallSteps } from './InstallSteps'
import { ExternalLink } from 'lucide-react'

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

function openUrl(url: string) {
  window.open(url, '_blank', 'noopener,noreferrer')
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
      () => toast.error('复制失败，请手动选择复制')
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

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">连接本机能力（Local Connector）</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          聊天仍在云端；本机代理只负责文件、Shell 与提醒。安装完成后保持网页打开，即可使用本机能力。
        </p>
      </div>

      {detected ? (
        <div className="rounded-lg border border-green-500/30 bg-green-500/10 p-4">
          <p className="font-medium text-green-600 dark:text-green-400">✓ 已连接本地 Local Connector</p>
          <Button asChild className="mt-3 w-full">
            <a href="/" target="_self" rel="noreferrer">
              返回聊天 <ExternalLink size={14} className="ml-1" />
            </a>
          </Button>
        </div>
      ) : (
        <div className="rounded-lg border bg-card p-4 shadow-sm space-y-2">
          <p className="mb-1 text-sm font-medium">推荐：一键下载安装包</p>
          {os === 'mac' && dl?.mac_arm64 && chip === 'arm64' && (
            <Button className="w-full" onClick={() => openUrl(dl.mac_arm64)}>
              下载 Connector（Apple 芯片）
            </Button>
          )}
          {os === 'mac' && dl?.mac_x86_64 && chip === 'x86_64' && (
            <Button className="w-full" onClick={() => openUrl(dl.mac_x86_64)}>
              下载 Connector（Intel）
            </Button>
          )}
          {os === 'linux' && dl?.linux_x64 && (
            <Button className="w-full" onClick={() => openUrl(dl.linux_x64)}>
              下载 Connector（Linux x64）
            </Button>
          )}
          {os === 'windows' && dl?.windows_exe && (
            <Button className="w-full" onClick={() => openUrl(dl.windows_exe)}>
              下载 Windows 安装包
            </Button>
          )}
          {os === 'mac' && scripts?.mac && (
            <Button variant="outline" className="w-full"
              onClick={() => copyText(
                `curl -fsSL '${scripts.mac}' | sh`,
                '已复制：在终端中粘贴并回车'
              )}>
              一键复制安装命令（Mac）
            </Button>
          )}
          {os === 'linux' && scripts?.linux && (
            <Button variant="outline" className="w-full"
              onClick={() => copyText(
                `curl -fsSL '${scripts.linux}' | sh`,
                '已复制：在终端中粘贴并回车'
              )}>
              一键复制安装命令（Linux）
            </Button>
          )}
          {!dl && (
            <p className="text-xs text-muted-foreground">
              管理员未配置安装包版本号，无法直接下载。请使用上方命令行安装。
            </p>
          )}
        </div>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
