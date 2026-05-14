import { useEffect, useMemo, useState } from 'react'
import {
  ArrowRight,
  Check,
  ChevronDown,
  Loader2,
  MonitorDown,
  RotateCcw,
  Square,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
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
import { getConnectorInstallInfo, type ConnectorInstallInfo } from '@/api/client'
import { useLocalConnector } from './LocalBackendDetector'
import { cn } from '@/lib/utils'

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

const OSS_INSTALL_CMD =
  'curl -fsSL https://icecreamxin.oss-cn-beijing.aliyuncs.com/install-oss.sh | bash'

function openUrl(url: string) {
  window.open(url, '_blank', 'noopener,noreferrer')
}

function copyText(text: string, okMsg: string) {
  navigator.clipboard.writeText(text).then(
    () => toast.success(okMsg),
    () => toast.error('复制失败，请手动选择复制'),
  )
}

const STEPS_MAC = [
  '下载并双击 .pkg 安装包',
  '按提示完成安装，服务自动在后台启动',
  '等待本页显示「已连接」',
  '返回聊天，雪糕即可操作本机',
]

const STEPS_OTHER = [
  '点击下载按钮或复制安装命令',
  '在终端执行安装命令',
  '等待本页显示「已连接」',
  '返回聊天，雪糕即可操作本机',
]

function Stepper({ steps, done }: { steps: string[]; done: boolean }) {
  return (
    <ol className="space-y-0">
      {steps.map((step, i) => (
        <li key={step} className="flex gap-3">
          <div className="flex flex-col items-center">
            <div
              className={cn(
                'flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 text-xs font-semibold',
                done
                  ? 'border-emerald-500 bg-emerald-500 text-white'
                  : 'border-border bg-background text-muted-foreground',
              )}
            >
              {done ? <Check size={12} strokeWidth={2.5} /> : i + 1}
            </div>
            {i < steps.length - 1 && (
              <div
                className={cn('mt-1 w-0.5 flex-1 rounded', done ? 'bg-emerald-500/40' : 'bg-border')}
                style={{ minHeight: 20 }}
              />
            )}
          </div>
          <p
            className={cn(
              'pb-4 pt-0.5 text-sm leading-relaxed',
              done ? 'text-muted-foreground line-through' : 'text-foreground',
            )}
          >
            {step}
          </p>
        </li>
      ))}
    </ol>
  )
}

export function InstallPage() {
  const os = useMemo(detectOS, [])
  const localStatus = useLocalConnector()
  const detected = localStatus === 'detected'
  const loading = localStatus === 'checking'
  const [info, setInfo] = useState<ConnectorInstallInfo | null>(null)
  const [infoLoading, setInfoLoading] = useState(true)
  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [mgmtLoading, setMgmtLoading] = useState<string | null>(null)

  useEffect(() => {
    getConnectorInstallInfo()
      .then(setInfo)
      .catch(() => toast.error('无法获取安装信息，请确认云端服务正常'))
      .finally(() => setInfoLoading(false))
  }, [])

  async function handlePause() {
    setMgmtLoading('pause')
    const ok = await runOnMac('launchctl bootout "gui/$(id -u)/com.chatbotagent.connector"')
    setMgmtLoading(null)
    ok ? toast.success('雪糕已暂停') : toast.error('暂停失败，请稍后重试')
  }

  async function handleRestart() {
    setMgmtLoading('restart')
    const ok = await runOnMac(
      'launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.chatbotagent.connector.plist',
    )
    setMgmtLoading(null)
    ok ? toast.success('雪糕已重新启动') : toast.error('重启失败，请稍后重试')
  }

  async function handleUninstall() {
    setMgmtLoading('uninstall')
    const ok = await runOnMac(
      'launchctl bootout "gui/$(id -u)/com.chatbotagent.connector" 2>/dev/null ; ' +
        'pkill -f "icecream" 2>/dev/null ; ' +
        'rm -f ~/Library/LaunchAgents/com.chatbotagent.connector.plist ; ' +
        'rm -f ~/.local/bin/icecream ; ' +
        'rm -rf ~/.local/share/icecream.app ~/.local/share/icecream',
    )
    setMgmtLoading(null)
    ok ? toast.success('卸载完成，雪糕已从你的电脑移除') : toast.error('卸载失败，请稍后重试')
  }

  if (loading || infoLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    )
  }

  const dl = info?.downloads

  if (detected) {
    return (
      <div className="h-full overflow-y-auto overscroll-contain">
        <div className="mx-auto max-w-lg px-6 py-10 pb-20 sm:px-8">
          <div
            className={cn(
              'relative overflow-hidden rounded-3xl border p-8',
              'border-emerald-200/80 bg-gradient-to-br from-emerald-50 via-background to-teal-50/60',
              'shadow-sm shadow-emerald-900/[0.04]',
              'dark:border-emerald-900/45 dark:from-emerald-950/35 dark:via-background dark:to-teal-950/25',
            )}
          >
            <div
              className="pointer-events-none absolute -right-20 -top-24 h-48 w-48 rounded-full bg-emerald-400/15 blur-3xl dark:bg-emerald-500/10"
              aria-hidden
            />
            <div className="relative">
              <div className="mb-6 flex gap-4">
                <div
                  className={cn(
                    'flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl text-white',
                    'bg-gradient-to-br from-emerald-500 to-teal-600 shadow-lg shadow-emerald-500/20',
                  )}
                >
                  <Check size={26} strokeWidth={2.5} />
                </div>
                <div className="min-w-0 flex-1 space-y-2">
                  <h2 className="text-xl font-semibold tracking-tight text-foreground">
                    本机已连接
                  </h2>
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    雪糕可以读写文件、执行命令并发送系统提醒。保持连接器在后台运行即可。
                  </p>
                  <div
                    className={cn(
                      'inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium',
                      'border-emerald-200/90 bg-emerald-500/[0.07] text-emerald-900',
                      'dark:border-emerald-800/70 dark:bg-emerald-500/10 dark:text-emerald-200',
                    )}
                  >
                    <span
                      className="h-2 w-2 shrink-0 rounded-full bg-emerald-500 shadow-[0_0_0_3px_rgba(16,185,129,0.25)] dark:shadow-[0_0_0_3px_rgba(16,185,129,0.2)]"
                      aria-hidden
                    />
                    连接器在线
                  </div>
                  {info?.connector_package_version ? (
                    <p className="text-[11px] text-muted-foreground">
                      安装包版本 {info.connector_package_version}
                    </p>
                  ) : null}
                </div>
              </div>
              <Button asChild size="lg" className="w-full gap-2 font-medium shadow-sm">
                <Link to="/">
                  进入聊天
                  <ArrowRight size={17} strokeWidth={2} />
                </Link>
              </Button>
            </div>
          </div>

          {os === 'mac' && (
            <div className="mt-6 rounded-2xl border bg-card/80 p-5 shadow-sm backdrop-blur-sm">
              <h3 className="mb-1 text-sm font-semibold">本机服务</h3>
              <p className="mb-4 text-xs text-muted-foreground">暂停或重启连接器，不影响云端对话记录。</p>
              <div className="grid grid-cols-2 gap-2">
                <Button
                  variant="outline"
                  className="h-10 gap-1.5"
                  disabled={!!mgmtLoading}
                  onClick={handlePause}
                >
                  {mgmtLoading === 'pause' ? (
                    <Loader2 size={14} className="animate-spin" />
                  ) : (
                    <Square size={13} />
                  )}
                  {mgmtLoading === 'pause' ? '暂停中…' : '暂停'}
                </Button>
                <Button
                  variant="outline"
                  className="h-10 gap-1.5"
                  disabled={!!mgmtLoading}
                  onClick={handleRestart}
                >
                  {mgmtLoading === 'restart' ? (
                    <Loader2 size={14} className="animate-spin" />
                  ) : (
                    <RotateCcw size={13} />
                  )}
                  {mgmtLoading === 'restart' ? '重启中…' : '重新启动'}
                </Button>
              </div>
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button
                    variant="ghost"
                    className="mt-1 h-9 w-full text-xs text-destructive hover:bg-destructive/10 hover:text-destructive"
                    disabled={!!mgmtLoading}
                  >
                    {mgmtLoading === 'uninstall' ? '卸载中…' : '从本机卸载…'}
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>确认卸载雪糕？</AlertDialogTitle>
                    <AlertDialogDescription>
                      这将停止服务并删除所有本机文件。之后雪糕将无法操作你的电脑，可以随时重新安装。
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
            </div>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto overscroll-contain">
      <div className="mx-auto max-w-lg space-y-5 p-8 pb-16">
        <div>
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-muted">
            <MonitorDown size={22} className="text-muted-foreground" strokeWidth={1.5} />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">让雪糕连接你的电脑</h1>
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
            对话仍在云端，本机小程序只负责读写文件、执行命令和发送提醒。安装后保持页面打开，雪糕就能帮你操作本机了。
          </p>
        </div>

        <div className="rounded-2xl border p-5 space-y-3">
          {os === 'mac' && (
            <>
              <h3 className="text-sm font-medium">下载安装包</h3>
              {dl?.mac_arm64_pkg && (
                <Button
                  className="w-full justify-start gap-2"
                  onClick={() => openUrl(dl.mac_arm64_pkg!)}
                >
                  <MonitorDown size={15} />
                  下载安装包（Apple 芯片 · M1/M2/M3）
                </Button>
              )}
              {dl?.mac_x86_64_pkg && (
                <Button
                  className="w-full justify-start gap-2"
                  variant={dl?.mac_arm64_pkg ? 'outline' : 'default'}
                  onClick={() => openUrl(dl.mac_x86_64_pkg!)}
                >
                  <MonitorDown size={15} />
                  下载安装包（Intel 芯片）
                </Button>
              )}
              {!dl?.mac_arm64_pkg && !dl?.mac_x86_64_pkg && (
                <p className="text-xs text-muted-foreground">
                  管理员未配置安装包，请使用下方命令行安装。
                </p>
              )}
              <p className="text-xs text-muted-foreground">
                双击 .pkg 文件按提示安装，服务将自动在后台运行。
              </p>

              <Collapsible open={advancedOpen} onOpenChange={setAdvancedOpen}>
                <CollapsibleTrigger className="flex items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground">
                  <ChevronDown
                    size={13}
                    className={cn('transition-transform duration-200', advancedOpen && 'rotate-180')}
                  />
                  其他安装方式
                </CollapsibleTrigger>
                <CollapsibleContent className="mt-3 space-y-2">
                  <div className="flex items-center gap-2 rounded-xl bg-muted px-3 py-2.5 font-mono text-xs">
                    <span className="flex-1 select-all break-all text-muted-foreground">
                      {OSS_INSTALL_CMD}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      className="h-7 shrink-0 px-2 text-xs"
                      onClick={() => copyText(OSS_INSTALL_CMD, '已复制，粘贴到终端回车即可')}
                    >
                      复制
                    </Button>
                  </div>
                  {dl?.mac_arm64 && (
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-8 w-full justify-start text-xs"
                      onClick={() => openUrl(dl.mac_arm64!)}
                    >
                      下载 .tar.gz（Apple 芯片）
                    </Button>
                  )}
                  {dl?.mac_x86_64 && (
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-8 w-full justify-start text-xs"
                      onClick={() => openUrl(dl.mac_x86_64!)}
                    >
                      下载 .tar.gz（Intel）
                    </Button>
                  )}
                </CollapsibleContent>
              </Collapsible>
            </>
          )}

          {os === 'linux' && (
            <>
              <h3 className="text-sm font-medium">安装到 Linux</h3>
              {dl?.linux_x64 && (
                <Button
                  className="w-full justify-start gap-2"
                  onClick={() => openUrl(dl.linux_x64!)}
                >
                  <MonitorDown size={15} />
                  下载（Linux x64）
                </Button>
              )}
              {info?.install_scripts?.linux && (
                <div className="flex items-center gap-2 rounded-xl bg-muted px-3 py-2.5 font-mono text-xs">
                  <span className="flex-1 select-all break-all text-muted-foreground">
                    {`curl -fsSL '${info.install_scripts.linux}' | sh`}
                  </span>
                  <Button
                    variant="outline"
                    size="sm"
                    className="h-7 shrink-0 px-2 text-xs"
                    onClick={() =>
                      copyText(
                        `curl -fsSL '${info!.install_scripts!.linux}' | sh`,
                        '已复制安装命令',
                      )
                    }
                  >
                    复制
                  </Button>
                </div>
              )}
              {!dl?.linux_x64 && !info?.install_scripts?.linux && (
                <p className="text-xs text-muted-foreground">管理员未配置安装包，请联系管理员。</p>
              )}
            </>
          )}

          {os === 'windows' && (
            <>
              <h3 className="text-sm font-medium">安装到 Windows</h3>
              {dl?.windows_exe ? (
                <Button
                  className="w-full justify-start gap-2"
                  onClick={() => openUrl(dl.windows_exe!)}
                >
                  <MonitorDown size={15} />
                  下载 Windows 安装包
                </Button>
              ) : (
                <p className="text-xs text-muted-foreground">管理员未配置安装包，请联系管理员。</p>
              )}
            </>
          )}
        </div>

        <div className="rounded-2xl border p-5">
          <h3 className="mb-4 text-sm font-medium">安装步骤</h3>
          <Stepper steps={os === 'mac' ? STEPS_MAC : STEPS_OTHER} done={detected} />
        </div>
      </div>
    </div>
  )
}
