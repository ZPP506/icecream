# UI 视觉刷新设计文档（现代中性风格）

**日期：** 2026-05-13  
**范围：** 前端 `frontend/src` 视觉层（CSS 变量、组件样式、字体）  
**目标：** 解决配色单调、气泡难看、布局问题、字体排版四大痛点，达到 Linear / Vercel 级别的现代中性视感

---

## 现状问题

1. **配色单调**：background 带蓝色调（`220 16% 96%`），primary 是深海军蓝，整体偏工程感，缺乏层次
2. **气泡难看**：UserMessage 硬编码 `bg-indigo-500`（与主题脱节）；AssistantMessage 硬编码 `bg-white text-slate-800`（不主题化、暗模式下失效）
3. **布局太紧**：消息间距 `space-y-4` 偏密，侧边栏和内容区对比不够
4. **字体/排版**：使用系统默认字体，无字体平滑，视觉质量偏低

---

## 方案：现代中性（zinc/neutral 调色盘 + 深色 Sidebar）

### 1. CSS 变量变更（index.css）

**亮色模式替换：**

```css
:root {
  --background: 0 0% 98%;           /* 纯白，去蓝色调 */
  --foreground: 240 10% 3.9%;       /* 近黑，更清晰 */
  --card: 0 0% 100%;
  --card-foreground: 240 10% 3.9%;
  --primary: 240 5.9% 10%;          /* zinc-900，简洁 */
  --primary-foreground: 0 0% 98%;
  --secondary: 240 4.8% 95.9%;      /* zinc-100 */
  --secondary-foreground: 240 5.9% 10%;
  --muted: 240 4.8% 95.9%;          /* 去蓝，暖灰 */
  --muted-foreground: 240 3.8% 46.1%;
  --accent: 240 4.8% 95.9%;
  --accent-foreground: 240 5.9% 10%;
  --destructive: 0 84.2% 60.2%;
  --destructive-foreground: 0 0% 98%;
  --border: 240 5.9% 90%;           /* 暖灰边框 */
  --input: 240 5.9% 90%;
  --ring: 240 5.9% 10%;
  --radius: 0.625rem;               /* 圆角稍大，更柔和 */
}
```

**暗色模式保持现有值不变。**

**全局字体平滑（index.css）：**

```css
@layer base {
  body {
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
  }
}
```

### 2. Inter 字体引入（index.html）

在 `<head>` 中加入：

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
```

### 3. Sidebar 深色改造（Sidebar.tsx）

`<aside>` 的 className 从 `hidden h-full w-60 shrink-0 flex-col border-r bg-muted/30 md:flex` 改为：
```
hidden h-full w-60 shrink-0 flex-col border-r border-zinc-800 bg-zinc-900 md:flex
```

`SheetContent` 同步改为 `className="w-60 p-0 bg-zinc-900 border-zinc-800"`

**SidebarContent 内部各元素适配深色：**

- NavLink active/hover className：`hover:bg-zinc-800 text-zinc-200`，active 加 `bg-zinc-800 text-white`
- NavigationMenu 区：`className="max-w-none px-2 py-2"`（保持），内部图标 `text-zinc-400`
- Separator：加 `className="bg-zinc-800"`
- "New Chat" Button：替换为 `className="w-full justify-start gap-2 border-zinc-700 text-zinc-200 hover:bg-zinc-800 hover:text-white"` `variant="outline"`
- 会话 item div：hover `hover:bg-zinc-800`，active `bg-zinc-800 text-white`，文字默认 `text-zinc-300`，图标 `text-zinc-500`
- 删除按钮：`text-zinc-500 hover:text-zinc-300`
- AlertDialogTrigger 区背景跟随 zinc

### 4. 聊天气泡重做

**UserMessage.tsx：**
```tsx
<div className="flex justify-end">
  <div className="max-w-[75%] rounded-2xl rounded-br-sm bg-zinc-900 px-4 py-2.5 text-sm text-white">
    {message.content}
  </div>
</div>
```

**AssistantMessage.tsx 外层气泡：**
```tsx
<div className="max-w-[85%] rounded-2xl rounded-bl-sm border border-zinc-100 bg-white px-4 py-3 text-sm shadow-sm text-zinc-800">
```

**消息间距（MessageList.tsx）：**
- `space-y-4` → `space-y-6`

**空状态（MessageList.tsx）：**
```tsx
<div className="flex flex-1 flex-col items-center justify-center gap-3 text-muted-foreground">
  <MessageSquare size={32} className="opacity-30" />
  <span className="text-sm">发消息开始对话</span>
</div>
```
需要引入 `MessageSquare` from `lucide-react`。

### 5. ChatInput 输入区微调（ChatInput.tsx）

外层 div 去掉 `border-t`，改用 shadow：
```tsx
<div className="bg-background px-4 py-3 shadow-[0_-1px_0_0_hsl(var(--border))]">
```

---

## 不改动的部分

- 所有 hooks、stores、API client
- shadcn 组件文件（`src/components/ui/`）
- `tailwind.config.ts` 的 color mapping（仍从 CSS 变量读取，改变量即改颜色）
- ConnectorBanner（Alert 警告色保持）
- SkillCard、InstallPage、SetupPage 的组件结构

---

## 实施顺序

1. `index.html`：加 Inter 字体
2. `index.css`：替换 CSS 变量 + 字体平滑
3. `UserMessage.tsx`：重做气泡
4. `AssistantMessage.tsx`：重做气泡
5. `MessageList.tsx`：调整间距 + 空状态
6. `ChatInput.tsx`：去 border-t 改 shadow
7. `Sidebar.tsx`：深色改造（改动最多，放最后）
