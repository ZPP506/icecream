# shadcn 全面迁移设计文档

**日期：** 2026-05-13  
**范围：** 前端 `frontend/src` 所有组件  
**目标：** 将所有原生 HTML 元素替换为 shadcn 组件，增补缺失的 shadcn 原语，全面提升 UI 一致性

---

## 现状分析

项目已有以下 shadcn 组件：`Button`、`Card`、`Badge`、`Textarea`、`ScrollArea`、`Collapsible`、`Sonner`

CSS 变量体系完整，`tailwind.config.ts` 已映射 shadcn 色彩 token，无需改动主题配置。

主要缺口：
- `SetupPage`：原生 `<input>` / `<label>`，无表单校验
- `AssistantMessage`：复制按钮为原生 `<button>`
- `ConnectorBanner`：警告条为原生 `<div>`
- `Sidebar`：导航链接手写 className，删除无二次确认，无移动端适配
- `SkillCard`：缺 hover 详情展示
- `InstallPage`：OS 切换靠条件渲染，无 Tabs 结构

---

## 新增 shadcn 组件

| 组件 | 用途 |
|------|------|
| `Input` | SetupPage 输入框 |
| `Label` | SetupPage 字段标签 |
| `Alert` | ConnectorBanner 警告条 |
| `AlertDialog` | Sidebar 删除会话二次确认 |
| `Tooltip` | Sidebar 图标按钮提示、SkillCard 操作按钮提示 |
| `Separator` | Sidebar 区块分割、InstallSteps 步骤间分割 |
| `Sheet` | 移动端侧边栏抽屉 |
| `NavigationMenu` | Sidebar 顶部导航链接 |
| `Form` | SetupPage 表单（依赖 react-hook-form + zod） |
| `HoverCard` | SkillCard 悬停展示完整 skill 信息 |
| `Tabs` | InstallPage 按 OS 切换内容 |

**新增 npm 依赖：** `react-hook-form`、`@hookform/resolvers`、`zod`

---

## 各组件改造方案

### SetupPage
- 引入 `Form` + `react-hook-form` + `zod`
- zod schema：deepseek 非空且以 `sk-` 开头；tavily 可选，非空时以 `tvly-` 开头
- 原生 `<input>` → `<Input>`，原生 `<label>` → `<Label>`
- 错误信息通过 `<FormMessage>` 展示，替换手写 `{error}` 段落

### ConnectorBanner
- 整体替换为 shadcn `Alert`
- 使用 `variant="default"`，图标用 `AlertTriangle`
- 内部 `Button` 保持不变

### AssistantMessage
- 复制按钮从原生 `<button>` 换为 `<Button variant="ghost" size="icon">`

### SkillCard
- 将 `Card` 包裹在 `HoverCard` 中：`HoverCardTrigger` 触发，`HoverCardContent` 展示 skill 的完整描述 + 版本号
- 操作按钮（Enable/Disable/Reload）加 `Tooltip`

### InstallPage
- 顶部加 `Tabs`（Mac / Linux / Windows），`defaultValue` 由 `detectOS()` 决定
- 每个 `TabsContent` 包含对应 OS 的安装内容
- 命令行块改用 shadcn `Card` 统一包装

### InstallSteps
- 步骤之间加 `Separator`，视觉层次更清晰

### Sidebar
- 顶部导航从手写 NavLink 换为 `NavigationMenu`（`NavigationMenuList` + `NavigationMenuItem` + `NavigationMenuLink`，无下拉触发器）
- 删除按钮加 `Tooltip`（内容："删除会话"）
- 点击删除触发 `AlertDialog` 二次确认
- `Separator` 分割顶部导航与会话列表区
- 移动端（`< md`）：隐藏固定 Sidebar，`AppLayout` 层注入汉堡按钮，点击触发 `Sheet` 抽屉展示 Sidebar 内容

---

## 实施顺序

1. `shadcn add input label alert alert-dialog tooltip separator sheet navigation-menu form hover-card tabs`
2. `npm install react-hook-form @hookform/resolvers zod`
3. 逐文件改造（顺序如下，后改的依赖前改的稳定）：
   1. `SetupPage`
   2. `ConnectorBanner`
   3. `AssistantMessage`
   4. `SkillCard`
   5. `InstallPage` + `InstallSteps`
   6. `Sidebar` + `AppLayout`（最后，改动最大）

---

## 不变的部分

- 所有 hooks：`useChat`、`useSSE`、`useLocalRelay`
- 所有 stores：`chatStore`、`sessionStore`
- API client、类型定义（`types/index.ts`）
- CSS 变量、`tailwind.config.ts`
- `ChatPage`、`MessageList`、`UserMessage`、`ToolCallCard`（已使用 shadcn）

---

## 风险与注意事项

- `NavigationMenu` 默认带下拉行为，Sidebar 中只需用 `NavigationMenuList` + `NavigationMenuItem` + `NavigationMenuLink`，不使用 `NavigationMenuTrigger`，需验证无多余样式
- `Sheet` 需要在 `AppLayout` 注入汉堡按钮入口，涉及布局层改动，需测试桌面/移动端两种断点
- `HoverCard` 在触控设备上不触发 hover，SkillCard 现有操作按钮保持可点击，HoverCard 仅作信息增强
