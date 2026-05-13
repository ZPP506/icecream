# UI/UX 全量重设计 设计文档

**日期：** 2026-05-13
**范围：** 前端视觉层 + 交互层全量重设计，不触碰 hooks/stores/API
**目标：** shadcn zinc 风格，ChatGPT 全宽聊天，可折叠 Sidebar，暗色模式，更友好的交互

---

## Section 1：Design System

### 配色：shadcn zinc 调色板

| Token | Light | Dark |
|-------|-------|------|
| `--background` | zinc-50 | zinc-950 |
| `--foreground` | zinc-900 | zinc-50 |
| `--card` | white | zinc-900 |
| `--card-foreground` | zinc-900 | zinc-50 |
| `--muted` | zinc-100 | zinc-800 |
| `--muted-foreground` | zinc-500 | zinc-400 |
| `--border` | zinc-200 | zinc-800 |
| `--input` | zinc-200 | zinc-800 |
| `--primary` | zinc-900 | zinc-50 |
| `--primary-foreground` | zinc-50 | zinc-900 |
| `--secondary` | zinc-100 | zinc-800 |
| `--destructive` | red-500 | red-900 |
| `--ring` | zinc-900 | zinc-300 |
| `--radius` | 0.5rem | 0.5rem |

Sidebar 有独立 token，始终深色（不随系统亮/暗切换）：

| Token | 值（固定） |
|-------|----------|
| `--sidebar-bg` | zinc-900 |
| `--sidebar-fg` | zinc-100 |
| `--sidebar-muted` | zinc-400 |
| `--sidebar-border` | zinc-800 |
| `--sidebar-active` | zinc-700/60 |
| `--sidebar-hover` | zinc-800/60 |

### 字体

- **字体族：** Inter，通过 Google Fonts CDN 引入（preconnect + link）
- **引入位置：** `frontend/index.html` `<head>`
- **CSS：** `body { font-family: 'Inter', sans-serif; -webkit-font-smoothing: antialiased; }`

### 暗色模式

- **切换方式：** class-based，在 `<html>` 加/移除 `dark` 类
- **持久化：** `localStorage.setItem('theme', 'dark' | 'light')`
- **初始化：** `main.tsx` 在挂载前读取 localStorage，写入 `document.documentElement.classList`
- **切换入口：** Sidebar 底部 Sun/Moon 图标按钮

---

## Section 2：Layout + Sidebar

### 整体布局

```
┌──────────────────────────────────────────────┐
│ Sidebar (256px 或 64px)  │  Main Content      │
│  [始终深色]              │  [跟随主题]         │
└──────────────────────────────────────────────┘
```

无顶部 Header（ConnectorBanner 完全移除，见下文），只有 Sidebar + 内容区。

### Sidebar 状态

**展开（256px）：**
```
┌──────────────────────────┐
│ 🍦 雪糕          [←折叠] │  ← 折叠按钮 hover 显示
├──────────────────────────┤
│ [+ 新对话]               │
├──────────────────────────┤
│ · 会话标题 A   [Trash]   │  ← hover 时显示删除
│ · 会话标题 B   [Trash]   │
│   ...                    │
├──────────────────────────┤
│ 🔧 Skills                │
│ 💻 本机连接  ●           │  ← 圆点：绿=已连接，灰=未连接
│ [🌙/☀️]                  │  ← 暗色切换
└──────────────────────────┘
```

**折叠（64px icon rail）：**
```
┌────┐
│ 🍦 │  ← logo，点击展开
│[→] │  ← 展开按钮
├────┤
│ +  │  ← 新对话，Tooltip
├────┤
│    │  ← 无会话列表（空间不够）
├────┤
│ 🔧 │  ← Skills，Tooltip
│ 💻●│  ← 本机连接 + 状态点，Tooltip
│ 🌙 │  ← 暗色切换，Tooltip
└────┘
```

### 交互细节

- **折叠动画：** `transition-[width] duration-200 ease-in-out`，内容区 `overflow-hidden`
- **折叠状态持久化：** `localStorage.setItem('sidebar-collapsed', 'true'|'false')`
- **折叠按钮：** 仅在 hover Sidebar 时显示（`group-hover:opacity-100`），避免常驻占位
- **会话列表：** 所有 session 都显示（包括空消息的新对话），空消息显示「新对话」占位标题
- **会话 hover：** 右侧出现删除图标（Trash2），确认 dialog 保持不变
- **会话 active：** `bg-zinc-700/60 text-zinc-100`
- **ConnectorBanner 完全移除：** 连接状态改为 Sidebar「本机连接」导航项右侧小圆点
  - 绿色实心点：connector 已连接
  - 灰色实心点：未连接
  - 折叠态下同样显示圆点
- **移动端：** 保持现有 Sheet 抽屉行为，无 icon rail

### 文件改动

| 文件 | 动作 |
|------|------|
| `frontend/src/components/layout/AppLayout.tsx` | 移除 ConnectorBanner，Sidebar 宽度响应折叠状态 |
| `frontend/src/components/layout/Sidebar.tsx` | 全量重写：折叠逻辑、深色主题、状态点、暗色切换 |
| `frontend/src/components/layout/ConnectorBanner.tsx` | 删除文件（逻辑迁移到 Sidebar） |

---

## Section 3：聊天区域

### 消息布局

全宽无气泡，ChatGPT 风格：

```
┌─────────────────────────────────────────────┐
│                                              │
│  你                                          │
│  ┌──────────────────────────────────────┐   │
│  │  bg-zinc-100 / dark:bg-zinc-800      │   │
│  │  用户消息文字内容                     │   │
│  └──────────────────────────────────────┘   │
│                                              │
│  🍦 雪糕                                     │
│  助手消息，无背景，prose 渲染                  │
│                                              │
│  ┌────────────────────────────────────┐      │
│  │ > read_file · 参数  ✓  [展开]      │      │
│  └────────────────────────────────────┘      │
│                                              │
└─────────────────────────────────────────────┘
```

### 用户消息（UserMessage）

- 顶部标注「你」（`text-xs text-zinc-500`）
- 消息内容：`rounded-2xl bg-zinc-100 dark:bg-zinc-800 px-4 py-3`
- 支持多行，`whitespace-pre-wrap`
- 无头像，靠角色标签区分

### 助手消息（AssistantMessage）

- 顶部：雪糕头像（`logo.png` 18px 圆形）+ 「雪糕」文字
- 消息内容：无背景，`prose prose-sm prose-zinc dark:prose-invert`
- 代码块：深色背景（固定，不随主题变），顶部语言标签 + 复制按钮
- 流式光标：`animate-pulse` 闪烁竖线 `|`

### ToolCallCard

- 始终在对应助手消息的上方渲染
- 默认折叠，标题行：`> {toolName} · {argsSummary} {statusIcon} [展开/折叠]`
- 状态图标：`running` = spinner，`done` = ✓（绿），`error` = ✗（红）
- 展开内容标签改中文：「输入」/「输出」
- `running` 状态标题行有轻微脉冲背景动画

### 空状态（MessageList）

```
┌──────────────────────────────────────┐
│                                      │
│          🍦（大 logo，64px）          │
│        有什么我能帮你的？             │
│                                      │
│  [写一封邮件]  [解释代码]  [查文件]  │  ← 建议 chip
│                                      │
└──────────────────────────────────────┘
```

- 三个建议 chip（写死文案），点击后自动填入输入框并 focus
- chip 样式：`border rounded-full px-3 py-1.5 text-sm hover:bg-muted`

### ChatInput 重设计

```
┌─────────────────────────────────────────────┐
│                                              │
│  ╔═══════════════════════════════════════╗  │
│  ║  消息输入...                          ║  │
│  ║                                  [▶] ║  │
│  ╚═══════════════════════════════════════╝  │
│  Enter 发送 · Shift+Enter 换行              │
│                                              │
└─────────────────────────────────────────────┘
```

- **容器：** `max-w-3xl mx-auto px-4 pb-4`
- **输入框卡片：** `rounded-2xl border border-zinc-200 dark:border-zinc-700 shadow-sm bg-card`
- **Textarea：** 自动高度（`onInput` 重置 height 再设 `scrollHeight`），最小 52px，最大 200px，`resize-none`，无边框（外层卡片提供边框）
- **发送按钮：** 右下角内嵌，有内容时 `bg-zinc-900 text-white`，无内容时 `disabled opacity-40`
- **底部 hint：** `text-xs text-muted-foreground text-center mt-1.5`
- **拖拽路径：** 保留现有 `dragLocalPaths.ts` 逻辑

### 文件改动

| 文件 | 动作 |
|------|------|
| `frontend/src/components/chat/UserMessage.tsx` | 全量重写：全宽 + 角色标签 + zinc 背景 |
| `frontend/src/components/chat/AssistantMessage.tsx` | 全量重写：头像 + 名字 + prose-zinc + 代码块 |
| `frontend/src/components/chat/ToolCallCard.tsx` | 重写：中文标签 + running 动画 |
| `frontend/src/components/chat/MessageList.tsx` | 修改：新空状态 + 建议 chip |
| `frontend/src/components/chat/ChatInput.tsx` | 全量重写：自动高度 + 内嵌发送 + 新样式 |

---

## Section 4：Install 页 + Skills 页

### InstallPage 重设计

页面按连接状态分三种视图：

**视图 A：加载中**
- 全屏居中 Spinner

**视图 B：未连接**
```
┌──────────────────────────────────────┐
│  💻 让雪糕连接你的电脑               │
│  对话仍在云端；本机小程序负责         │
│  读写文件、执行命令和发送提醒。       │
├──────────────────────────────────────┤
│  [下载安装包（Apple 芯片）]   主按钮  │
│  [下载安装包（Intel）]        主按钮  │
│                                      │
│  ▸ 其他安装方式                      │  ← Collapsible
│    命令行一键安装（OSS）              │
│    [复制命令]                        │
│    .tar.gz 手动下载                  │
├──────────────────────────────────────┤
│  安装步骤                            │
│  ① 下载并双击 .pkg 安装包            │
│  ② 等待本页显示「已连接」            │
│  ③ 返回聊天，雪糕即可操作本机        │
└──────────────────────────────────────┘
```

**视图 C：已连接**
```
┌──────────────────────────────────────┐
│  ✅ 雪糕已连接你的电脑               │
│  [返回聊天]                    主按钮 │
├──────────────────────────────────────┤
│  服务管理（仅 Mac 显示）             │
│  [暂停]       [重新启动]             │
│  [卸载雪糕...]                危险区  │
└──────────────────────────────────────┘
```

改动点：
- 移除 `<details>` 原生折叠，改用 shadcn `Collapsible`
- 移除 `InstallSteps` 独立组件，内联一个竖向 stepper（简单 ol + 连线）
- Mac 芯片不做检测，直接展示两个下载按钮，用户自选

### SkillsPage 重设计

- 顶部加搜索框（`Input`，本地 filter by name/description），无网络请求
- 移除 `HoverCard`（在移动端不可用），描述直接写在卡片里（不 `line-clamp`，完整展示）
- 按 enabled/disabled 分组显示，各组有小标题
- 按钮全部中文：**启用 / 禁用 / 重载**
- `SkillCard` 布局：左侧名称+描述，右侧操作按钮组

### 文件改动

| 文件 | 动作 |
|------|------|
| `frontend/src/components/install/InstallPage.tsx` | 全量重写 |
| `frontend/src/components/install/InstallSteps.tsx` | 删除，逻辑内联 |
| `frontend/src/components/skills/SkillsPage.tsx` | 修改：搜索框 + 分组 |
| `frontend/src/components/skills/SkillCard.tsx` | 修改：中文按钮 + 移除 HoverCard |

---

## 完整文件改动清单

| 文件 | 动作 | 说明 |
|------|------|------|
| `frontend/index.html` | 修改 | 加 Inter 字体 |
| `frontend/src/index.css` | 全量替换 | zinc 变量 + 字体平滑 + sidebar token |
| `frontend/src/main.tsx` | 修改 | 暗色模式初始化 |
| `frontend/src/App.tsx` | 微调 | 无 ConnectorBanner |
| `frontend/src/components/layout/AppLayout.tsx` | 修改 | 移除 Banner，Sidebar 宽度 |
| `frontend/src/components/layout/Sidebar.tsx` | 全量重写 | 折叠、深色、状态点、暗色切换 |
| `frontend/src/components/layout/ConnectorBanner.tsx` | 删除 | 逻辑迁移到 Sidebar |
| `frontend/src/components/chat/UserMessage.tsx` | 全量重写 | 全宽 zinc 风格 |
| `frontend/src/components/chat/AssistantMessage.tsx` | 全量重写 | 头像 + prose-zinc |
| `frontend/src/components/chat/ToolCallCard.tsx` | 重写 | 中文 + running 动画 |
| `frontend/src/components/chat/MessageList.tsx` | 修改 | 新空状态 + chip |
| `frontend/src/components/chat/ChatInput.tsx` | 全量重写 | 自动高度 + 内嵌按钮 |
| `frontend/src/components/install/InstallPage.tsx` | 全量重写 | 三视图 |
| `frontend/src/components/install/InstallSteps.tsx` | 删除 | 内联 |
| `frontend/src/components/install/LocalBackendDetector.tsx` | 不动 | 逻辑层 |
| `frontend/src/components/skills/SkillsPage.tsx` | 修改 | 搜索 + 分组 |
| `frontend/src/components/skills/SkillCard.tsx` | 修改 | 中文 + 布局 |

**不动：** 所有 `hooks/`、`stores/`、`api/`、`types/`、`lib/`、`components/ui/`、`components/setup/`

---

## 约束

- 不引入新的 npm 依赖（shadcn 组件按需用 `npx shadcn add`）
- 不改路由结构
- 不改后端 API
- 移动端行为（Sheet 抽屉）保持现有逻辑
