import { useEffect, useMemo, useState } from 'react'
import { ExternalLink } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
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

  const mgmtCmds = [
    {
      label: '暂停',
      desc: '停止服务，开机不再自动启动',
      cmd: 'launchctl bootout "gui/$(id -u)/com.chatbotagent.connector"',
    },
    {
      label: '重新启动',
      desc: '重新注册并启动服务',
      cmd: 'launchctl bootstrap "gui/$(id -u)" ~/Library/LaunchAgents/com.chatbotagent.connector.plist',
    },
    {
      label: '卸载',
      desc: '彻底删除服务及所有文件',
      cmd: 'launchctl bootout "gui/$(id -u)/com.chatbotagent.connector" && rm -f ~/Library/LaunchAgents/com.chatbotagent.connector.plist && rm -f ~/.local/bin/chatbot-connector && rm -rf ~/.local/share/chatbot-connector',
    },
  ]

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">连接本机能力（Local Connector）</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          聊天仍在云端；本机代理只负责文件、Shell 与提醒。安装完成后保持网页打开，即可使用本机能力。
        </p>
      </div>

      {detected ? (
        <div className="space-y-4">
          <Card className="border-green-500/30 bg-green-500/10">
            <CardContent className="space-y-3 p-4">
              <p className="font-medium text-green-600 dark:text-green-400">
                ✓ 已连接本地 Local Connector
              </p>
              <Button asChild className="w-full">
                <a href="/" target="_self" rel="noreferrer">
                  返回聊天 <ExternalLink size={14} className="ml-1" />
                </a>
              </Button>
            </CardContent>
          </Card>

          {os === 'mac' && (
            <div className="space-y-2">
              <p className="text-sm font-medium text-muted-foreground">管理本地服务</p>
              {mgmtCmds.map(({ label, desc, cmd }) => (
                <Card key={label}>
                  <CardContent className="space-y-2 p-3">
                    <div className="flex items-baseline gap-2">
                      <span className="text-sm font-medium">{label}</span>
                      <span className="text-xs text-muted-foreground">{desc}</span>
                    </div>
                    <CmdBlock
                      cmd={cmd}
                      successMsg={`已复制「${label}」命令`}
                      onCopy={copyText}
                    />
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      ) : (
        <Tabs defaultValue={os}>
          <TabsList className="w-full">
            <TabsTrigger value="mac" className="flex-1">
              Mac
            </TabsTrigger>
            <TabsTrigger value="linux" className="flex-1">
              Linux
            </TabsTrigger>
            <TabsTrigger value="windows" className="flex-1">
              Windows
            </TabsTrigger>
          </TabsList>

          <TabsContent value="mac" className="space-y-3 pt-2">
            <div className="space-y-3">
              <div className="rounded-lg border bg-card p-4 shadow-sm space-y-3">
                <p className="text-sm font-medium">下载安装包</p>
                {chip === 'arm64' && dl?.mac_arm64_pkg && (
                  <Button className="w-full" onClick={() => openUrl(dl.mac_arm64_pkg!)}>
                    下载 Connector 安装包（Apple 芯片）
                  </Button>
                )}
                {chip === 'x86_64' && dl?.mac_x86_64_pkg && (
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
                  <div className="flex items-center gap-2 rounded-md bg-muted px-3 py-2 font-mono text-xs">
                    <span className="flex-1 select-all break-all">{OSS_INSTALL_CMD}</span>
                    <Button size="sm" variant="ghost" className="h-6 shrink-0 px-2 text-xs"
                      onClick={() => copyText(OSS_INSTALL_CMD, '已复制，粘贴到终端回车即可')}>
                      复制
                    </Button>
                  </div>
                  {dl?.mac_arm64 && chip === 'arm64' && (
                    <Button variant="outline" size="sm" className="w-full text-xs"
                      onClick={() => openUrl(dl.mac_arm64!)}>
                      下载 .tar.gz（Apple 芯片）
                    </Button>
                  )}
                  {dl?.mac_x86_64 && chip === 'x86_64' && (
                    <Button variant="outline" size="sm" className="w-full text-xs"
                      onClick={() => openUrl(dl.mac_x86_64!)}>
                      下载 .tar.gz（Intel）
                    </Button>
                  )}
                </div>
              </details>
            </div>
          </TabsContent>

          <TabsContent value="linux" className="space-y-3 pt-2">
            <Card>
              <CardContent className="space-y-2 p-4">
                {dl?.linux_x64 && (
                  <Button className="w-full" onClick={() => openUrl(dl.linux_x64!)}>
                    下载 Connector（Linux x64）
                  </Button>
                )}
                {scripts?.linux && (
                  <Button
                    variant="outline"
                    className="w-full"
                    onClick={() =>
                      copyText(
                        `curl -fsSL '${scripts.linux}' | sh`,
                        '已复制：在终端中粘贴并回车',
                      )
                    }
                  >
                    一键复制安装命令（Linux）
                  </Button>
                )}
                {!dl?.linux_x64 && !scripts?.linux && (
                  <p className="text-xs text-muted-foreground">
                    管理员未配置安装包，请联系管理员。
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="windows" className="space-y-3 pt-2">
            <Card>
              <CardContent className="space-y-2 p-4">
                {dl?.windows_exe && (
                  <Button className="w-full" onClick={() => openUrl(dl.windows_exe!)}>
                    下载 Windows 安装包
                  </Button>
                )}
                {!dl?.windows_exe && (
                  <p className="text-xs text-muted-foreground">
                    管理员未配置 Windows 安装包，请联系管理员。
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
