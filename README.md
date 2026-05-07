# ChatBot-Agent

本地运行的 AI Agent，基于 LangGraph 构建，支持多模型（Claude / DeepSeek）、插件化技能扩展，数据全部保存在本地。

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

### Mac

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/mac/install.sh | sh
```

自动识别 Apple Silicon（arm64）和 Intel（x86_64）架构。

安装完成后 `chatbot-agent` 命令写入 `~/.local/bin/`，若提示找不到命令，将该目录加入 PATH：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

### Linux

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/linux/install.sh | sh
```

---

## 启动

```bash
chatbot-agent
```

看到以下输出表示启动成功：

```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

**后台运行**（关闭终端后继续运行）：

```bash
nohup chatbot-agent > ~/.local/share/chatbot-agent/run.log 2>&1 &
```

**停止后台进程**：

```bash
pkill -f chatbot-agent
```

---

## 首次使用

启动后在浏览器打开设置页：

```
http://localhost:8000/ui/setup
```

填写 API Key：

| Key | 说明 |
|-----|------|
| Anthropic API Key | 必填，格式 `sk-ant-...` |
| DeepSeek API Key | 可选，与 Anthropic 二选一 |
| Tavily API Key | 可选，启用联网搜索技能 |

保存后自动进入主界面。之后每次使用直接访问：

```
http://localhost:8000/ui
```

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

---

## 打包发布

```bash
# 打包当前平台（mac / linux / windows）
bash packaging/build.sh
```

产物输出到 `dist/` 目录：
- Mac：`dist/chatbot-agent-mac-arm64.tar.gz` / `dist/chatbot-agent-mac-x86_64.tar.gz`
- Linux：`dist/chatbot-agent-linux-x64.tar.gz`
- Windows：使用 Inno Setup 编译 `packaging/windows/installer.iss`
