import { useEffect, useMemo, useState } from 'react'
import { ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { getConnectorInstallInfo, type ConnectorInstallInfo } from '@/api/client'
import { useLocalConnector } from './LocalBackendDetector'
import { InstallSteps } from './InstallSteps'

const CONNECTOR_LOCAL = 'http://127.0.0.1:8787'

async function runOnMac(command: string): Promise<boolean> {
  try {
    const res = await fetch(`${CONNECTOR_LOCAL}/invoke`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tool: 'run_shell', arguments: { command } }),
      signal: AbortSignal.timeout(15000),
    })
    const data = await res.json()
    return data.ok === true
  } catch {
    return false
  }
}

function detectOS(): 'mac' | 'windows' | 'linux' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac')) return 'mac'
  if (ua.includes('win')) return 'windows'
  return 'linux'
}

function macChip(): 'arm64' | 'x86_64' | null {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('arm') || ua.includes('aarch64')) return 'arm64'
  // Safari/Chrome on Apple Silicon still reports Intel UA — can't distinguish, return null
  return null
}

const OSS_INSTALL_CMD =
  'curl -fsSL https://icecreamxin.oss-cn-beijing.aliyuncs.com/install-oss.sh | bash'

function openUrl(url: string) {
  window.open(url, '_blank', 'noopener,noreferrer')
}

interface CmdBlockProps {
  cmd: string
  successMsg: string
  onCopy: (cmd: string, msg: string) => void
}

function CmdBlock({ cmd, successMsg, onCopy }: CmdBlockProps) {
  return (
    <div className="flex items-center gap-2 rounded-md bg-muted px-3 py-2 font-mono text-xs">
      <span className="flex-1 select-all break-all">{cmd}</span>
      <Button
        size="sm"
        variant="ghost"
        className="h-6 shrink-0 px-2 text-xs"
        onClick={() => onCopy(cmd, successMsg)}
      >
        复制
      </Button>
    </div>
  )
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
      () => toast.error('复制失败，请手动选择复制'),
    )
  }

  const steps = os === 'mac'
    ? [
        { label: '下载 .pkg 安装包', done: detected },
        { label: '双击安装包，按提示完成安装', done: detected },
        { label: '本页显示「已连接」', done: detected },
        { label: '返回聊天即可使用本机能力', done: detected },
      ]
    : [
        { label: '点击按钮下载或复制安装命令', done: detected },
        { label: '在本机完成安装后运行 chatbot-connector', done: detected },
        { label: '本页显示「已连接」', done: detected },
        { label: '返回聊天即可使用本机能力', done: detected },
      ]

  const dl = info?.downloads
  const scripts = info?.install_scripts

  const [mgmtLoading, setMgmtLoading] = useState<string | null>(null)

  async function handlePause() {
    setMgmtLoading('pause')
    const ok = await runOnMac('launchctl bootout "gui/$(id -u)/com.chatbotagent.connector"')
    setMgmtLoading(null)
    ok ? toast.success('雪糕已暂停，重启电脑后不会自动启动') : toast.error('暂停失败，请稍后重试')
  }

  async function handleRestart() {
    setMgmtLoading('restart')
    const ok = await runOnMac('launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.chatbotagent.connector.plist')
    setMgmtLoading(null)
    ok ? toast.success('雪糕已重新启动') : toast.error('重启失败，请稍后重试')
  }

  async function handleUninstall() {
    setMgmtLoading('uninstall')
    const ok = await runOnMac(
      'launchctl bootout "gui/$(id -u)/com.chatbotagent.connector" ; ' +
      'rm -f ~/Library/LaunchAgents/com.chatbotagent.connector.plist ; ' +
      'rm -f ~/.local/bin/chatbot-connector ; ' +
      'rm -rf ~/.local/share/chatbot-connector'
    )
    setMgmtLoading(null)
    ok ? toast.success('卸载完成，雪糕已从你的电脑移除') : toast.error('卸载失败，请稍后重试')
  }

  return (
    <div className="h-full min-h-0 overflow-y-auto overscroll-contain">
      <div className="mx-auto max-w-lg space-y-8 p-8 pb-16">
      <div>
        <h1 className="text-2xl font-bold">让雪糕连接你的电脑</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          对话仍在云端；本机小程序只负责读写文件、执行命令和发送提醒。安装后保持页面打开，雪糕就能帮你操作本机了。
        </p>
      </div>

      {detected && (
        <div className="space-y-4">
          <Card className="border-green-500/30 bg-green-500/10">
            <CardContent className="space-y-3 p-4">
              <p className="font-medium text-green-600 dark:text-green-400">
                ✓ 雪糕已连接你的电脑
              </p>
              <Button asChild className="w-full">
                <Link to="/">
                  返回聊天 <ExternalLink size={14} className="ml-1" />
                </Link>
              </Button>
            </CardContent>
          </Card>

          {os === 'mac' && (
            <Card>
              <CardContent className="p-4 space-y-3">
                <p className="text-sm font-medium text-muted-foreground">管理雪糕服务</p>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    className="flex-1"
                    disabled={!!mgmtLoading}
                    onClick={handlePause}
                  >
                    {mgmtLoading === 'pause' ? '暂停中…' : '暂停'}
                  </Button>
                  <Button
                    variant="outline"
                    className="flex-1"
                    disabled={!!mgmtLoading}
                    onClick={handleRestart}
                  >
                    {mgmtLoading === 'restart' ? '重启中…' : '重新启动'}
                  </Button>
                </div>
                <AlertDialog>
                  <AlertDialogTrigger asChild>
                    <Button
                      variant="ghost"
                      className="w-full text-destructive hover:text-destructive hover:bg-destructive/10"
                      disabled={!!mgmtLoading}
                    >
                      {mgmtLoading === 'uninstall' ? '卸载中…' : '卸载雪糕'}
                    </Button>
                  </AlertDialogTrigger>
                  <AlertDialogContent>
                    <AlertDialogHeader>
                      <AlertDialogTitle>确认卸载雪糕？</AlertDialogTitle>
                      <AlertDialogDescription>
                        这将停止服务并删除所有本机文件，之后雪糕将无法操作你的电脑。可以随时重新安装。
                      </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                      <AlertDialogCancel>取消</AlertDialogCancel>
                      <AlertDialogAction
                        className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                        onClick={handleUninstall}
                      >
                        确认卸载
                      </AlertDialogAction>
                    </AlertDialogFooter>
                  </AlertDialogContent>
                </AlertDialog>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {!detected && os !== 'mac' && (
        <div className="rounded-lg border bg-card p-4 shadow-sm space-y-2">
          {os === 'linux' && dl?.linux_x64 && (
            <Button className="w-full" onClick={() => openUrl(dl.linux_x64!)}>
              下载 Connector（Linux x64）
            </Button>
          )}
          {os === 'windows' && dl?.windows_exe && (
            <Button className="w-full" onClick={() => openUrl(dl.windows_exe!)}>
              下载 Windows 安装包
            </Button>
          )}
          {os === 'linux' && scripts?.linux && (
            <Button variant="outline" className="w-full"
              onClick={() => copyText(`curl -fsSL '${scripts.linux}' | sh`, '已复制：在终端中粘贴并回车')}>
              一键复制安装命令（Linux）
            </Button>
          )}
          {os === 'linux' && !dl?.linux_x64 && !scripts?.linux && (
            <p className="text-xs text-muted-foreground">
              管理员未配置安装包版本号，无法直接下载，请联系管理员。
            </p>
          )}
          {os === 'windows' && !dl?.windows_exe && (
            <p className="text-xs text-muted-foreground">
              管理员未配置安装包版本号，无法直接下载，请联系管理员。
            </p>
          )}
        </div>
      )}

      {!detected && os === 'mac' && (
        <div className="space-y-3">
          <div className="rounded-lg border bg-card p-4 shadow-sm space-y-3">
            <p className="text-sm font-medium">下载安装包</p>
            {dl?.mac_arm64_pkg && (chip === 'arm64' || chip === null) && (
              <Button className="w-full" onClick={() => openUrl(dl.mac_arm64_pkg!)}>
                下载 Connector 安装包（Apple 芯片）
              </Button>
            )}
            {dl?.mac_x86_64_pkg && (chip === 'x86_64' || chip === null) && (
              <Button className="w-full" onClick={() => openUrl(dl.mac_x86_64_pkg!)}>
                下载 Connector 安装包（Intel）
              </Button>
            )}
            {!dl?.mac_arm64_pkg && !dl?.mac_x86_64_pkg && (
              <p className="text-xs text-muted-foreground">
                管理员未配置安装包版本号，请使用下方命令行安装。
              </p>
            )}
            <p className="text-xs text-muted-foreground">
              双击 .pkg 文件，按提示完成安装，服务将自动在后台运行。
            </p>
          </div>

          <details className="rounded-lg border bg-card p-3 shadow-sm">
            <summary className="cursor-pointer select-none text-sm text-muted-foreground">
              高级选项（命令行安装）
            </summary>
            <div className="mt-3 space-y-2">
              <CmdBlock
                cmd={OSS_INSTALL_CMD}
                successMsg="已复制，粘贴到终端回车即可"
                onCopy={copyText}
              />
              {dl?.mac_arm64 && (chip === 'arm64' || chip === null) && (
                <Button variant="outline" size="sm" className="w-full text-xs"
                  onClick={() => openUrl(dl.mac_arm64!)}>
                  下载 .tar.gz（Apple 芯片）
                </Button>
              )}
              {dl?.mac_x86_64 && (chip === 'x86_64' || chip === null) && (
                <Button variant="outline" size="sm" className="w-full text-xs"
                  onClick={() => openUrl(dl.mac_x86_64!)}>
                  下载 .tar.gz（Intel）
                </Button>
              )}
            </div>
          </details>
        </div>
      )}

      <InstallSteps steps={steps} />
      </div>
    </div>
  )
}
