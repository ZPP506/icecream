# ChatBot-Agent

云端优先的 AI Agent，基于 LangGraph 构建，支持多模型（Claude / DeepSeek）、插件化技能扩展，并可通过本地 Connector 安全启用本机能力。

---

## 功能特性

- **多模型支持**：Claude（Anthropic）、DeepSeek，通过设置页面配置 API Key
- **技能系统**：可插拔的工具集，开箱即用 8 个内置技能
- **会话持久化**：基于 SQLite，对话历史跨会话保存
- **本地优先**：所有数据存储在本机，不上传任何对话内容
- **实时流式输出**：通过 WebSocket 逐字输出 Agent 响应

### 内置技能

| 技能 | 说明 |
|------|------|
| `web_search` | 通过 Tavily 搜索互联网 |
| `web_fetch` | 抓取并解析网页内容 |
| `doc_parser` | 解析 PDF、Word、Excel、PPT、CSV 等文档 |
| `file_ops` | 读写 workspace 目录下的文件 |
| `shell` | 在本机执行 Shell 命令（含安全拦截） |
| `memory` | 跨会话键值记忆存储 |
| `reminders` | 创建 macOS 系统通知提醒 |
| `speech_writer` | 生成演讲稿、报告等结构化文档 |

---

## 安装

### Mac（安装 Local Connector）

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/mac/install.sh | sh
```

自动识别 Apple Silicon（arm64）和 Intel（x86_64）架构。

安装完成后 `chatbot-connector` 命令写入 `~/.local/bin/`，若提示找不到命令，将该目录加入 PATH：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

安装脚本会注册 **LaunchAgent 后台服务**（无需长期开着终端）。日志目录：`~/.local/share/chatbot-connector/logs/`。

**停止 / 卸载 Connector 服务（Mac）**：

```bash
launchctl bootout "gui/$(id -u)/com.chatbotagent.connector"
rm -f ~/Library/LaunchAgents/com.chatbotagent.connector.plist
```

### Linux（安装 Local Connector）

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/linux/install.sh | sh
```

若系统有 `systemd`，安装脚本会启用用户服务 **`chatbot-connector.service`**（登录后后台运行，无需终端常驻）。

**查看 / 停止（Linux）**：

```bash
systemctl --user status chatbot-connector.service
systemctl --user stop chatbot-connector.service
systemctl --user disable chatbot-connector.service
```

无 `systemd` 时，安装结束后需手动执行 `chatbot-connector`。

### Windows（安装 Local Connector）

使用 Inno Setup 编译 [`packaging/windows/installer.iss`](packaging/windows/installer.iss) 生成安装包。安装时可勾选 **登录 Windows 时自动启动**；安装目录会生成 `.env`（若不存在）与 `run-connector.cmd`。卸载安装程序时会尝试移除「启动」注册表项。

---

## 启动

**完整云端/本地主应用**（含 Web UI 与 Agent）：

```bash
chatbot-agent
# 或开发：uv run python main.py
```

看到类似 `Uvicorn running on http://0.0.0.0:8000` 表示主服务已启动。

**Local Connector**（仅本机能力代理）：Mac / Linux 安装后一般由 **LaunchAgent / systemd** 自动拉起；也可手动前台调试：

```bash
chatbot-connector
```

Connector 本地健康检查默认为 `http://127.0.0.1:8787/health`（与主应用 8000 端口不同）。

**主应用后台运行**（关闭终端后继续运行）：

```bash
nohup chatbot-agent > ~/.local/share/chatbot-agent/run.log 2>&1 &
```

**停止主应用后台进程**：

```bash
pkill -f chatbot-agent
```

---

## 首次使用

云端部署后，访问：

```
https://<your-domain>/ui
```

如果要启用本地能力，访问：

```
https://<your-domain>/ui/install
```

安装并完成 **Local Connector 后台服务**（或 Windows 安装选项）后，云端会自动识别连接状态并启用本机技能。

---

## 更新

重新运行安装命令即可覆盖更新到最新版本：

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/mac/install.sh | sh
```

---

## Docker 部署

```bash
cp .env.example .env
# 编辑 .env，填写 API Key
docker compose -f docker/docker-compose.yml up -d
```

服务启动后访问 `http://localhost:8000/ui`。

---

## 开发

### 环境要求

- Python 3.12+
- Node.js 18+
- [uv](https://github.com/astral-sh/uv)

### 本地启动

```bash
# 安装 Python 依赖
uv sync

# 复制并填写环境变量
cp .env.example .env

# 启动后端（支持热重载）
uv run python main.py

# 另开终端，启动前端开发服务器
cd frontend && npm install && npm run dev
```

前端默认代理到 `http://localhost:8000`，访问 `http://localhost:5173` 即可。

### 运行测试

```bash
uv run pytest
```

### 项目结构

```
.
├── main.py                  # 入口，启动 Uvicorn
├── src/
│   ├── agent/               # LangGraph Agent（graph、runner、skill_registry）
│   ├── gateway/             # FastAPI 路由（REST + WebSocket）
│   ├── channels/            # 消息路由
│   ├── store/               # SQLite 会话存储
│   └── config.py            # 环境变量配置
├── skills/                  # 内置技能包
├── frontend/                # React + TypeScript + Vite 前端
├── packaging/               # 打包脚本（Mac / Linux / Windows）
├── docker/                  # Docker 配置
└── tests/                   # 测试套件
```

### 新增自定义技能

在 `skills/` 下新建目录，创建 `skill.py`，导出 `SKILL_META` 和 `TOOLS` 即可自动加载：

```python
# skills/my_skill/skill.py
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(name="my_skill", description="...", version="1.0.0")

@tool
def my_tool(input: str) -> str:
    """Tool description shown to the Agent."""
    return f"result: {input}"

TOOLS = [my_tool]
```

重启后端后技能自动生效，无需修改任何配置。

---

## 配置参考

所有配置通过 `.env` 文件或环境变量设置：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `ANTHROPIC_API_KEY` | — | Anthropic Claude API Key |
| `DEEPSEEK_API_KEY` | — | DeepSeek API Key |
| `TAVILY_API_KEY` | — | Tavily 搜索 API Key |
| `DATABASE_URL` | `data/agent.db` | SQLite 数据库路径 |
| `SKILLS_DIR` | `skills` | 技能目录路径 |
| `WORKSPACE_DIR` | `workspace` | Agent 文件读写根目录 |
| `AGENT_TIMEOUT_SECONDS` | `600` | 单次 Agent 运行超时（秒） |
| `LOG_LEVEL` | `INFO` | 日志级别 |
| `CONNECTOR_TOKEN` | `dev-connector-token` | 云端与 Connector 鉴权 token |
| `CONNECTOR_ID` | `default` | Connector 标识 |
| `CONNECTOR_WS_URL` | `ws://127.0.0.1:8000/ws/connector` | Connector 反向通道地址 |

---

## 打包发布

```bash
# 打包当前平台（mac / linux / windows）
bash packaging/build.sh
```

产物输出到 `dist/` 目录：
- Mac：`dist/chatbot-agent-mac-arm64.tar.gz` / `dist/chatbot-agent-mac-x86_64.tar.gz`
- Linux：`dist/chatbot-agent-linux-x64.tar.gz`
- Connector（Mac/Linux）：`dist/chatbot-connector-*.tar.gz`
- Windows：使用 Inno Setup 编译 `packaging/windows/installer.iss`
