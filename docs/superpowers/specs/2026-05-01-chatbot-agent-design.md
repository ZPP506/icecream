# ChatBot-Agent 设计规范

**日期**：2026-05-01
**状态**：已审阅
**参考项目**：/Users/zhangpengpeng/Desktop/openclaw

---

## 1. 目标

构建一个基于 Python + LangGraph 的通用 Agent 平台底座，具备真实执行闭环，而不是"会聊天的模型壳"。核心能力来自五个机制的叠加：

1. **控制平面**：统一 Gateway，所有入口走同一套协议
2. **执行循环**：异步 run，工具调用闭环，流式反馈
3. **工具系统**：动态可插拔 Skill，热加载，不改核心代码
4. **会话状态**：SQLite 持久化，runId 幂等，生命周期管理
5. **交付能力**：结果路由到正确出口（CLI / SSE / WebSocket）

---

## 2. 整体架构

```
┌─────────────────────────────────────────────────────┐
│                   ChatBot-Agent                      │
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │   CLI    │  │  Web UI  │  │  HTTP/WS Client  │  │
│  └────┬─────┘  └────┬─────┘  └────────┬─────────┘  │
│       └─────────────┴─────────────────┘             │
│                       │                             │
│            ┌──────────▼──────────┐                  │
│            │   Gateway (FastAPI) │                  │
│            │  POST /agent        │                  │
│            │  GET  /runs/{runId} │                  │
│            │  GET  /stream/{runId} (SSE)            │
│            │  WS   /ws/{sessionId}│                 │
│            │  GET  /skills       │                  │
│            └──────────┬──────────┘                  │
│                       │ asyncio.Queue               │
│            ┌──────────▼──────────┐                  │
│            │   AgentRunner       │                  │
│            │  (LangGraph Graph)  │                  │
│            └──────┬──────┬───────┘                  │
│                   │      │                          │
│       ┌───────────▼┐  ┌──▼──────────────┐           │
│       │SkillRegistry│  │ SessionStore   │           │
│       │(动态加载)   │  │ (aiosqlite)    │           │
│       └───────────┬┘  └────────────────┘           │
│                   │                                 │
│       ┌───────────▼──────────────────────┐          │
│       │  skills/                         │          │
│       │  ├── web_search/skill.py         │          │
│       │  ├── web_fetch/skill.py          │          │
│       │  ├── file_ops/skill.py           │          │
│       │  ├── shell/skill.py              │          │
│       │  └── memory/skill.py            │          │
│       └──────────────────────────────────┘          │
│                                                     │
│            ┌──────────────────────┐                 │
│            │   ChannelRouter      │                 │
│            │  CLI / SSE / WS      │                 │
│            └──────────────────────┘                 │
└─────────────────────────────────────────────────────┘
```

---

## 3. 执行流

### 3.1 一次 Agent 调用的生命周期

```
客户端                Gateway              AgentRunner          Skill
  │                     │                      │                  │
  │  POST /agent        │                      │                  │
  │  {message, session} │                      │                  │
  ├────────────────────►│                      │                  │
  │                     │ 1. 生成 runId         │                  │
  │                     │ 2. 写 DB: run=pending │                  │
  │                     │ 3. 入队 asyncio.Queue │                  │
  │◄────────────────────┤                      │                  │
  │  202 {runId,        │                      │                  │
  │   status:"accepted"}│                      │                  │
  │                     │                      │                  │
  │  GET /stream/{runId}│  (SSE 长连接)         │                  │
  ├────────────────────►│                      │                  │
  │                     │ 4. 消费队列，启动 run  │                  │
  │                     ├─────────────────────►│                  │
  │                     │                      │ 5. 加载 Session   │
  │                     │                      │ 6. 组装 Prompt    │
  │                     │                      │ 7. LangGraph 推理 │
  │                     │                      ├─────────────────►│
  │                     │                      │  tool_call       │
  │                     │                      │◄─────────────────┤
  │                     │                      │  tool_result     │
  │◄────────────────────┤◄─────────────────────┤                  │
  │  SSE events 流式    │  event stream        │ 8. 事件推送       │
  │                     │                      │ 9. 落盘 SQLite    │
  │                     │                      │ 10.run=done      │
```

### 3.2 LangGraph 图节点

```
[START]
   │
   ▼
[prepare_context]
   │  加载 session 历史，注入 Skill 工具列表，构建系统 prompt
   ▼
[call_model]
   │  调用 LLM（Claude / GPT），得到 tool_calls 或最终文本
   │
   ├── 有 tool_calls ──► [execute_tools]
   │                          │  并发执行工具，结果写回 state
   │                          └──────────────────► 回到 [call_model]
   │
   └── 无 tool_calls ──► [finalize]
                              │  落盘，更新 run 状态，推送 done 事件
                           [END]
```

### 3.3 AgentState

```python
class AgentState(TypedDict):
    run_id: str
    session_id: str
    messages: Annotated[list[BaseMessage], add_messages]
    events: list[AgentEvent]   # 待推送事件，由 ChannelRouter 消费
    status: Literal["running", "done", "error"]
    error: str | None
```

---

## 4. Skill 接口协议

### 4.1 Skill 目录结构

```
skills/
├── web_search/
│   ├── skill.py          # 必须：入口文件
│   └── requirements.txt  # 可选：额外依赖
├── web_fetch/
│   └── skill.py
├── file_ops/
│   └── skill.py
├── shell/
│   └── skill.py
└── memory/
    └── skill.py
```

### 4.2 skill.py 接口约定

每个 `skill.py` 必须导出：
- `SKILL_META: SkillMeta` — 元信息
- `TOOLS: list[BaseTool]` — 工具列表

```python
# skills/web_search/skill.py
from langchain_core.tools import tool
from src.agent.skill_registry import SkillMeta

SKILL_META = SkillMeta(
    name="web_search",
    description="搜索网页内容",
    version="1.0.0",
)

@tool
def web_search(query: str) -> str:
    """搜索网页，返回摘要结果。"""
    ...

TOOLS = [web_search]
```

### 4.3 SkillRegistry

```python
class SkillRegistry:
    def load_all(self) -> None
        # 扫描 skills/ 目录，import 所有 skill.py，注册 TOOLS

    def reload(self, skill_name: str) -> None
        # 热加载单个 Skill（importlib.reload）

    def get_tools(self, enabled_only: bool = True) -> list[BaseTool]
        # 返回所有（已启用的）工具，注入 LangGraph execute_tools 节点

    def list_skills(self) -> list[SkillMeta]
        # 列出所有 Skill，供 GET /skills 接口返回

    def enable(self, name: str) -> None
    def disable(self, name: str) -> None
```

热加载机制：启动一个 `watchdog` FileWatcher 监听 `skills/` 目录；文件变更时调用 `reload()`；下一次 Agent run 自动使用新版本。

### 4.4 内置 Skill 清单（MVP）

| Skill | 工具 | 实现 |
|---|---|---|
| `web_search` | `web_search` | Tavily Search API（`tavily-python`） |
| `web_fetch` | `web_fetch` | httpx + BeautifulSoup 提取正文 |
| `file_ops` | `read_file`, `write_file`, `list_dir` | pathlib，限制在 `./workspace/` 目录内 |
| `shell` | `run_shell` | asyncio subprocess，超时 30s |
| `memory` | `remember`, `recall` | SQLite KV，按 session 隔离 |

---

## 5. 会话状态（SQLite）

### 5.1 数据库表

```sql
-- 会话表
CREATE TABLE sessions (
    session_id   TEXT PRIMARY KEY,
    created_at   INTEGER NOT NULL,
    updated_at   INTEGER NOT NULL,
    metadata     TEXT DEFAULT '{}'  -- JSON
);

-- 运行表
CREATE TABLE runs (
    run_id           TEXT PRIMARY KEY,
    session_id       TEXT NOT NULL REFERENCES sessions(session_id),
    status           TEXT NOT NULL DEFAULT 'pending',
    idempotency_key  TEXT UNIQUE,
    created_at       INTEGER NOT NULL,
    started_at       INTEGER,
    ended_at         INTEGER,
    error            TEXT
);

-- 消息表（会话历史）
CREATE TABLE messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  TEXT NOT NULL,
    run_id      TEXT NOT NULL,
    role        TEXT NOT NULL,  -- 'user' | 'assistant' | 'tool'
    content     TEXT NOT NULL,
    created_at  INTEGER NOT NULL
);
```

### 5.2 幂等性

`POST /agent` 可传 `idempotency_key`；重复请求直接返回已有 `runId`，不重复执行。

---

## 6. Gateway API

### 6.1 HTTP 接口

```
POST /agent
  Body: { message, session_id?, idempotency_key?, model? }
  → 202 { run_id, status: "accepted", accepted_at }

GET  /runs/{run_id}
  → 200 { run_id, status, started_at, ended_at, error }

GET  /stream/{run_id}
  → SSE stream，事件格式见 6.2

GET  /sessions/{session_id}/history
  → 200 { messages: [...] }

GET  /skills
  → 200 { skills: [{ name, description, version, enabled, tools: [...] }] }

POST /skills/{name}/enable
POST /skills/{name}/disable
POST /skills/{name}/reload
```

### 6.2 SSE 事件格式

```jsonc
// 工具调用
{"type": "tool_call", "name": "web_search", "input": {"query": "..."}}

// 工具结果
{"type": "tool_result", "name": "web_search", "output": "..."}

// 模型输出（流式增量）
{"type": "assistant_delta", "content": "根据搜索结果..."}

// 运行完成
{"type": "done", "run_id": "...", "duration_ms": 1234}

// 错误
{"type": "error", "message": "..."}
```

### 6.3 WebSocket

`WS /ws/{session_id}`：双向通道，客户端发消息触发 run，服务端推送同一套事件格式。

---

## 7. Web UI

FastAPI 托管 `frontend/dist/` 静态文件，挂载在 `/`。

**技术栈**：React + Vite + TypeScript。

**页面**：
- `/` — 对话主界面，SSE 接收事件，实时渲染工具调用过程和助手回复
- `/skills` — Skill 管理面板，列表 + 启用/禁用/热加载

---

## 8. 错误处理策略

| 场景 | 处理方式 |
|---|---|
| 工具调用异常 | 捕获异常，以 `error` 类型写回 state，让模型自行决定是否重试 |
| LLM 调用超时 | 默认 60s 超时，重试 2 次，再失败则 run 状态置为 error |
| run 整体超时 | 默认 10 分钟，可通过环境变量 `AGENT_TIMEOUT_SECONDS` 配置 |
| Skill 加载失败 | 记录错误日志，该 Skill 标记为 disabled，不影响其他 Skill |
| 重复请求 | 幂等键命中则直接返回已有 runId，不重复执行 |

---

## 9. 目录结构

```
chatbot-agent/
├── src/
│   ├── gateway/
│   │   ├── app.py           # FastAPI 应用，路由注册
│   │   ├── routes/
│   │   │   ├── agent.py     # POST /agent, GET /runs, GET /stream
│   │   │   ├── skills.py    # GET /skills, enable/disable/reload
│   │   │   └── sessions.py  # 会话历史
│   │   └── ws.py            # WebSocket handler
│   ├── agent/
│   │   ├── runner.py        # AgentRunner，asyncio.Queue + 消费循环
│   │   ├── graph.py         # LangGraph 图定义
│   │   ├── state.py         # AgentState TypedDict
│   │   └── skill_registry.py# SkillRegistry + SkillMeta
│   ├── store/
│   │   ├── session_store.py # SessionStore，aiosqlite CRUD
│   │   └── schema.sql       # 建表 SQL
│   ├── channels/
│   │   └── router.py        # ChannelRouter，SSE/WS/CLI 事件推送
│   └── config.py            # 环境变量，Settings（pydantic-settings）
├── skills/                  # 用户 Skill 目录（热加载）
│   ├── web_search/skill.py
│   ├── web_fetch/skill.py
│   ├── file_ops/skill.py
│   ├── shell/skill.py
│   └── memory/skill.py
├── frontend/                # React + Vite Web UI
│   ├── src/
│   └── dist/                # 构建产物，FastAPI 托管
├── tests/
│   ├── test_skills/         # 各 Skill 单测
│   ├── test_agent/          # AgentRunner 集成测试
│   └── test_gateway/        # FastAPI 路由测试
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── .env.example
├── pyproject.toml
└── README.md
```

---

## 10. 测试策略

- **Skill 单测**：每个 `skill.py` 独立测试，mock 外部 HTTP/系统调用
- **AgentRunner 集成测试**：用 `langchain_core` 的 fake LLM 驱动图执行，验证节点流转
- **Gateway 路由测试**：`httpx.AsyncClient` + `TestClient`，验证 202 响应和 SSE 事件序列
- **端到端测试**：一条真实 message 走完完整 run，断言最终 run.status == "done"

---

## 11. 技术栈

| 层 | 选型 |
|---|---|
| Agent 框架 | `langgraph` >= 0.2 |
| LLM 接入 | `langchain-anthropic`（Claude），可扩展其他 |
| Gateway | `fastapi` + `uvicorn` |
| 异步 HTTP | `httpx` |
| 数据库 | `aiosqlite` |
| 配置管理 | `pydantic-settings` |
| Skill 热加载 | `watchdog` |
| Web UI | React 18 + Vite + TypeScript |
| 容器 | Docker + docker-compose |
| 包管理 | `uv` |
| 测试 | `pytest` + `pytest-asyncio` |

---

## 12. 部署

```yaml
# docker-compose.yml 核心结构
services:
  agent:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./skills:/app/skills          # Skill 热加载
      - ./data:/app/data              # SQLite 持久化
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - AGENT_TIMEOUT_SECONDS=600
```

本地开发：`uv run uvicorn src.gateway.app:app --reload`
生产：`docker compose up -d`
