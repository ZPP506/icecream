# ChatBot-Agent

本地运行的 AI Agent，支持文件读写、Shell 命令、联网搜索等能力，数据全部保存在本地。

---

## 安装

### Linux

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/linux/install.sh | sh
```

### Mac

```bash
curl -fsSL https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent/-/raw/main/packaging/mac/install.sh | sh
```

安装完成后 `chatbot-agent` 命令会写入 `~/.local/bin/`，若提示找不到命令，将该目录加入 PATH：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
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

后台运行（关闭终端后继续运行）：

```bash
nohup chatbot-agent > ~/.local/share/chatbot-agent/run.log 2>&1 &
```

停止后台进程：

```bash
pkill -f chatbot-agent
```

---

## 首次使用

启动后在浏览器打开：

```
http://localhost:8000/ui/setup
```

填写 API Key：

| Key | 说明 |
|-----|------|
| Anthropic API Key | 必填，格式 `sk-ant-...` |
| DeepSeek API Key | 可选 |
| Tavily API Key | 可选，用于联网搜索 |

点「保存并开始」后自动进入主界面。

---

## 日常使用

每次使用前启动服务，然后浏览器访问：

```
http://localhost:8000/ui
```

---

## 更新

重新运行安装命令即可覆盖更新到最新版本。

---

## 开发

```bash
# 安装依赖
uv sync

# 启动后端（开发模式）
uv run python main.py

# 启动前端（另开终端）
cd frontend && npm install && npm run dev
```
