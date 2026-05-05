import { Button } from '@/components/ui/button'
import { ExternalLink } from 'lucide-react'
import { useLocalBackend } from './LocalBackendDetector'
import { InstallSteps } from './InstallSteps'

function detectOS(): 'mac' | 'windows' | 'linux' {
  const ua = navigator.userAgent.toLowerCase()
  if (ua.includes('mac')) return 'mac'
  if (ua.includes('win')) return 'windows'
  return 'linux'
}

const GITLAB_RELEASES = 'https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/releases'

const INSTALL_CMDS: Record<'mac' | 'linux', string> = {
  mac: `curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/mac/install.sh | sh`,
  linux: `curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/linux/install.sh | sh`,
}

export function InstallPage() {
  const os = detectOS()
  const localStatus = useLocalBackend()
  const detected = localStatus === 'detected'

  const steps = [
    { label: '在终端运行安装命令', done: detected },
    { label: '运行 chatbot-agent 启动服务', done: detected },
    { label: '填写 API Key 并保存', done: detected },
    { label: '连接成功', done: detected },
  ]

  return (
    <div className="mx-auto max-w-lg space-y-8 p-8">
      <div>
        <h1 className="text-2xl font-bold">安装本地版后端</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          本地版支持文件读写、Shell 命令等完整功能，所有数据保存在你自己的电脑上。
        </p>
      </div>

      {detected ? (
        <div className="rounded-lg border border-green-500/30 bg-green-500/10 p-4">
          <p className="font-medium text-green-600 dark:text-green-400">✓ 已检测到本地后端正在运行</p>
          <Button asChild className="mt-3 w-full">
            <a href="http://localhost:8000/ui/" target="_blank" rel="noopener noreferrer">
              打开本地版 <ExternalLink size={14} className="ml-1" />
            </a>
          </Button>
        </div>
      ) : (
        <div className="space-y-4">
          {os === 'windows' ? (
            <div className="space-y-2">
              <p className="text-sm font-medium">Windows 暂不支持自动安装，请联系管理员。</p>
            </div>
          ) : (
            <div className="space-y-2" id="install-cmd">
              <p className="text-sm font-medium">在终端中运行以下命令：</p>
              <code className="block rounded-md bg-muted px-4 py-3 text-sm break-all">{INSTALL_CMDS[os]}</code>
            </div>
          )}
          <p className="text-xs text-muted-foreground text-center">
            安装完成后运行 <code className="bg-muted px-1 rounded">chatbot-agent</code>，再刷新此页面…
          </p>
        </div>
      )}

      <InstallSteps steps={steps} />
    </div>
  )
}
