import { useEffect, useMemo, useState } from 'react'
import { Button } from '@/components/ui/button'
import { ExternalLink } from 'lucide-react'
import { toast } from 'sonner'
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
      .catch(() => {
        setInfo(null)
        toast.error('无法获取安装信息，请确认云端服务正常')
      })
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

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">连接本机能力（Local Connector）</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          聊天仍在云端；本机代理只负责文件、Shell 与提醒。下面提供一键下载与一键复制命令，尽量无需手打配置。
        </p>
        {info?.connector_ws_url && (
          <p className="mt-2 break-all text-xs text-muted-foreground">
            当前云端通道：<span className="font-mono">{info.connector_ws_url}</span>
          </p>
        )}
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
        <div className="space-y-4">
          <div className="rounded-lg border bg-card p-4 shadow-sm">
            <p className="mb-3 text-sm font-medium">推荐：一键操作</p>
            <div className="flex flex-col gap-2">
              {os === 'mac' && dl && chip === 'arm64' && dl.mac_arm64 && (
                <Button type="button" className="w-full" onClick={() => openUrl(dl.mac_arm64)}>
                  一键下载 Connector（本机 Apple 芯片）
                </Button>
              )}
              {os === 'mac' && dl && chip === 'x86_64' && dl.mac_x86_64 && (
                <Button type="button" className="w-full" onClick={() => openUrl(dl.mac_x86_64)}>
                  一键下载 Connector（本机 Intel）
                </Button>
              )}
              {os === 'mac' && dl && chip === 'arm64' && dl.mac_x86_64 && (
                <Button type="button" variant="ghost" className="w-full text-xs" onClick={() => openUrl(dl.mac_x86_64)}>
                  需要 Intel 版安装包？点这里下载
                </Button>
              )}
              {os === 'mac' && dl && chip === 'x86_64' && dl.mac_arm64 && (
                <Button type="button" variant="ghost" className="w-full text-xs" onClick={() => openUrl(dl.mac_arm64)}>
                  需要 Apple 芯片版？点这里下载
                </Button>
              )}
              {os === 'linux' && dl?.linux_x64 && (
                <Button type="button" className="w-full" onClick={() => openUrl(dl.linux_x64)}>
                  一键下载 Connector（Linux x64）
                </Button>
              )}
              {os === 'windows' && dl?.windows_exe && (
                <Button type="button" className="w-full" onClick={() => openUrl(dl.windows_exe)}>
                  一键下载 Windows 安装包
                </Button>
              )}
              {!dl && (
                <p className="text-xs text-muted-foreground">
                  管理员未配置分发版本号（CONNECTOR_PACKAGE_VERSION）时，无法直接下载安装包。请使用下方「一键复制安装命令」。
                </p>
              )}

              {os === 'mac' && info?.curl_install.mac && (
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={() => copyText(info.curl_install.mac, '已复制：在「终端」中粘贴并回车')}
                >
                  一键复制安装命令（Mac · 已带云端地址）
                </Button>
              )}
              {os === 'linux' && info?.curl_install.linux && (
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  onClick={() => copyText(info.curl_install.linux, '已复制：在终端中粘贴并回车')}
                >
                  一键复制安装命令（Linux · 已带云端地址）
                </Button>
              )}
              {os === 'windows' && (
                <p className="text-xs text-muted-foreground">
                  Windows：下载安装包后双击安装；若未自动启动，可在开始菜单运行 ChatBot-Connector。
                </p>
              )}

              {info?.shell_quick_start && (
                <Button
                  type="button"
                  variant="ghost"
                  className="w-full text-muted-foreground"
                  onClick={() => copyText(info.shell_quick_start, '已复制启动命令')}
                >
                  已手动安装？一键复制启动命令
                </Button>
              )}
            </div>
          </div>

          {os === 'mac' && chip && !dl && (
            <p className="text-center text-xs text-muted-foreground">
              本机检测为 {chip === 'arm64' ? 'Apple 芯片' : 'Intel'}。未配置安装包时，请使用「一键复制安装命令」。
            </p>
          )}
        </div>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
