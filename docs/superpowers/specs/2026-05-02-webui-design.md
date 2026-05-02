# ChatBot-Agent Web UI 设计规范

**日期**：2026-05-02
**状态**：已审阅
**依赖**：`docs/superpowers/specs/2026-05-01-chatbot-agent-design.md`

---

## 1. 目标

为 ChatBot-Agent 后端提供一个浏览器端操作界面，支持：
- 多会话对话，实时流式展示工具调用过程和助手回复
- Skill 管理（启用 / 禁用 / 热加载）
- 跟随系统的亮/暗主题切换

FastAPI 托管 `frontend/dist/` 静态文件，挂载在 `/ui`。

---

## 2. 页面与路由

| 路由 | 页面 | 说明 |
|---|---|---|
| `/` | ChatPage | 对话主界面，含侧边栏 |
| `/skills` | SkillsPage | Skill 管理面板 |

React Router v6 单页应用，`BrowserRouter` 模式，`basename="/ui"`（FastAPI 将 SPA 挂载在 `/ui`）。

---

## 3. 组件树

```
App (ThemeProvider + Router)
└── AppLayout
    ├── Sidebar
    │   ├── NavLink → /skills (顶部)
    │   ├── NewSessionButton
    │   └── SessionItem × N
    │       └── 悬停显示删除按钮
    └── <Outlet>
        ├── / → ChatPage
        │   ├── MessageList (ScrollArea, 自动滚动到底部)
        │   │   ├── UserMessage
        │   │   ├── ToolCallCard × N (Collapsible)
        │   │   │   ├── 头部：工具名 + 状态图标 (⟳ / ✓ / ✗)
        │   │   │   └── 展开：input JSON + output 文本
        │   │   └── AssistantMessage (react-markdown + 语法高亮)
        │   └── ChatInput
        │       └── Textarea (Enter 发送 / Shift+Enter 换行)
        └── /skills → SkillsPage
            └── SkillCard × N
                └── 名称 / 描述 / 版本 / 工具数 + Enable/Disable/Reload
```

---

## 4. 目录结构

```
frontend/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   └── client.ts          # 所有后端接口的 typed fetch wrapper
│   ├── stores/
│   │   ├── sessionStore.ts    # 会话列表、当前 sessionId（localStorage 持久化）
│   │   └── chatStore.ts       # 消息列表、流式运行状态（内存）
│   ├── hooks/
│   │   ├── useSSE.ts          # SSE 连接，解析 AgentEvent 流
│   │   └── useChat.ts         # POST /agent + SSE 编排
│   ├── components/
│   │   ├── layout/
│   │   │   ├── AppLayout.tsx
│   │   │   └── Sidebar.tsx
│   │   ├── chat/
│   │   │   ├── ChatPage.tsx
│   │   │   ├── MessageList.tsx
│   │   │   ├── UserMessage.tsx
│   │   │   ├── AssistantMessage.tsx
│   │   │   ├── ToolCallCard.tsx
│   │   │   └── ChatInput.tsx
│   │   └── skills/
│   │       ├── SkillsPage.tsx
│   │       └── SkillCard.tsx
│   └── types/
│       └── index.ts           # AgentEvent, Message, Session, Skill 类型
├── index.html
├── vite.config.ts
├── tailwind.config.ts
├── components.json            # shadcn/ui 配置
└── package.json
```

---

## 5. 状态管理

### 5.0 核心类型（types/index.ts）

```typescript
type Role = 'user' | 'assistant' | 'error'

interface Message {
  id: string
  role: Role
  content: string        // 最终文本；error 消息存错误描述
  toolCalls?: ToolCallState[]  // assistant 消息附带的工具调用记录
  createdAt: number
}
```

### 5.1 sessionStore（Zustand + localStorage）

```typescript
interface Session {
  id: string          // UUID
  title: string       // 第一条用户消息的前 30 字
  createdAt: number
}

interface SessionStore {
  sessions: Session[]
  currentSessionId: string | null
  createSession: () => string          // 返回新 sessionId
  selectSession: (id: string) => void
  setTitle: (id: string, title: string) => void
  deleteSession: (id: string) => void
}
```

### 5.2 chatStore（Zustand，内存）

```typescript
interface ToolCallState {
  id: string
  name: string
  input: Record<string, unknown>
  output?: string
  status: 'running' | 'done' | 'error'
}

interface StreamingBlock {
  deltaText: string
  toolCalls: ToolCallState[]
}

interface ChatStore {
  messages: Record<string, Message[]>       // sessionId → Message[]
  streaming: Record<string, StreamingBlock> // runId → StreamingBlock
  setMessages: (sessionId: string, msgs: Message[]) => void
  appendMessage: (sessionId: string, msg: Message) => void
  appendDelta: (runId: string, content: string) => void
  upsertToolCall: (runId: string, tc: ToolCallState) => void
  finalizeRun: (sessionId: string, runId: string) => void
  errorRun: (runId: string, message: string) => void
}
```

---

## 6. 数据流：一次完整对话

```
用户输入 → ChatInput.handleSend()
  1. POST /agent { message, session_id } → run_id (202)
  2. chatStore.appendMessage(sessionId, UserMessage)
  3. 若是会话第一条消息 → sessionStore.setTitle(sessionId, message[:30])
  4. useSSE(run_id) 打开 GET /stream/{run_id}
  5. 逐条处理 SSE 事件：
     - tool_call      → chatStore.upsertToolCall(runId, { status:'running', ... })
     - tool_result    → chatStore.upsertToolCall(runId, { status:'done', output })
     - assistant_delta→ chatStore.appendDelta(runId, content)
     - done           → chatStore.finalizeRun(sessionId, runId)
     - error          → chatStore.errorRun(runId, message)
  6. finalizeRun：将 streaming[runId] 转为 AssistantMessage 追加到 messages[sessionId]，
     删除 streaming[runId]
```

**切换会话**：`selectSession(id)` → `GET /sessions/{id}/history` → `chatStore.setMessages(id, msgs)`

---

## 7. SSE 实现

使用原生 `fetch` + `ReadableStream`（而非 `EventSource`），以便在需要时能传自定义 Header（如未来的 Auth）。

```typescript
// hooks/useSSE.ts
async function* streamSSE(runId: string): AsyncGenerator<AgentEvent> {
  const res = await fetch(`/stream/${runId}`)
  const reader = res.body!.getReader()
  // 逐行解析 "data: {...}\n\n" 格式
  ...
}
```

---

## 8. 关键组件行为

### ToolCallCard
- 默认折叠；头部显示工具名 + 状态图标
- 展开：上方 `input`（JSON.stringify 格式化），下方 `output`（纯文本，滚动）
- 使用 shadcn/ui `Collapsible`
- 后端 AgentEvent 无 tool_call_id：`tool_result` 事件按到达顺序更新最早处于 `running` 状态的 ToolCallCard（FIFO 匹配）

### AssistantMessage
- `react-markdown` + `remark-gfm` + `rehype-highlight`
- 代码块右上角有复制按钮（自定义 `CodeBlock` 组件）
- streaming 时，deltaText 实时更新，组件随 store 变化重渲染

### ChatInput
- `Enter` 发送，`Shift+Enter` 换行
- 发送中：禁用 + spinner；收到 `done`/`error` 恢复
- 空消息不发送

### MessageList
- shadcn/ui `ScrollArea`
- 新消息到达时自动滚动到底部（`useEffect` + `scrollIntoView`）

---

## 9. 技术栈

| 用途 | 库 |
|---|---|
| 框架 | React 18 + TypeScript |
| 构建 | Vite |
| 路由 | React Router v6 |
| UI 组件 | shadcn/ui |
| 样式 | Tailwind CSS v3 |
| 主题 | next-themes（跟随系统） |
| 状态 | Zustand |
| Markdown | react-markdown + remark-gfm + rehype-highlight |
| 图标 | lucide-react |
| 工具 | clsx + tailwind-merge |
| 包管理 | npm |

---

## 10. 错误处理

| 场景 | 处理方式 |
|---|---|
| POST /agent 失败 | Toast 提示，输入框恢复可用 |
| SSE error 事件 | 在消息列表中显示红色错误 bubble |
| SSE 连接中断 | 显示"连接断开"提示，不自动重试 |
| Skills 操作失败 | Toast 提示具体错误信息 |

---

## 11. 构建与集成

```bash
cd frontend && npm install && npm run build
# 产物输出到 frontend/dist/
# FastAPI 在 /ui 托管静态文件（已在 src/gateway/app.py 中实现）
```

开发时：`npm run dev`（Vite dev server，端口 5173），通过 `vite.config.ts` 将 `/agent`、`/stream`、`/skills`、`/sessions` 代理到后端 `http://localhost:8000`。

---

## 12. 测试策略

- 不写 UI 单测（YAGNI：组件逻辑简单，手动验证覆盖成本更低）
- `chatStore` / `sessionStore` 的纯函数逻辑可选写 Vitest 单测
- 验收标准：启动后端 + 前端，走通"发消息 → 看到 ToolCallCard → 看到 Markdown 回复"完整路径
