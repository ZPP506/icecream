# Local Connector Mac .pkg 安装器设计

**日期：** 2026-05-13  
**状态：** 已批准

## 背景

当前 Local Connector 的 Mac 安装方式要求用户在终端执行 `curl | bash` 命令，或手动解压 `.tar.gz`，对非技术用户极不友好。Windows 已有 `.exe` 图形安装包；本方案为 Mac 补齐同等体验。Linux 保持现状（命令行）。

## 目标

- Mac 用户：下载 `.pkg` → 双击 → 安装向导 → 服务自动启动，全程无需终端
- Windows / Linux：不改动

## 架构概览

改动分三层：打包层（新增）、后端层（微调）、前端层（主要改动）。

```
用户点击"下载安装包"
  → 下载 chatbot-connector-mac-{arch}.pkg
  → 双击，macOS 安装向导（TouchID 授权）
  → postinstall 脚本运行：
      ├─ 复制 binary 到 ~/.local/share/chatbot-connector/
      ├─ 写入 ~/.local/bin/chatbot-connector 启动脚本
      └─ 注册 LaunchAgent，launchctl bootstrap 启动服务
  → 前端每 3 秒探测，检测到连接后显示"已连接"
```

## 打包层

### 新增：`packaging/mac/connector-postinstall`

`.pkg` 安装后由 macOS installer 以 root 身份执行。需检测当前登录用户（pkg 环境下 `$USER` 不可靠），用 `stat -f '%Su' /dev/console` 获取。

关键步骤：
1. 确定 `CURRENT_USER` 和 `USER_HOME`
2. 将 payload（已由 pkgbuild 装到 `/usr/local/share/chatbot-connector/`）复制到 `$USER_HOME/.local/share/chatbot-connector/`
3. 在 `$USER_HOME/.local/bin/chatbot-connector` 写入 wrapper 启动脚本（source `connector.env`，exec binary）
4. 在 `$USER_HOME/Library/LaunchAgents/com.chatbotagent.connector.plist` 写入 plist
5. `launchctl bootstrap "gui/$(id -u $CURRENT_USER)" "$PLIST"` 启动服务
6. 清理 `/usr/local/share/chatbot-connector/`（payload 只是传输媒介）

### 新增：`packaging/mac/build-pkg.sh`

CI 调用，对 `arm64` 和 `x86_64` 各执行一次：

```bash
pkgbuild \
  --root dist/chatbot-connector \
  --install-location /usr/local/share/chatbot-connector \
  --scripts packaging/mac/pkg-scripts/ \
  --identifier com.chatbotagent.connector \
  --version "$VERSION" \
  "dist/chatbot-connector-mac-${ARCH}.pkg"
```

脚本目录 `packaging/mac/pkg-scripts/` 仅含 `postinstall`（即 `connector-postinstall`）。

### 修改：`packaging/mac/package.sh`

在现有 `.tar.gz` 打包后，追加调用 `build-pkg.sh`，产出：
- `dist/chatbot-connector-mac-arm64.pkg`
- `dist/chatbot-connector-mac-x86_64.pkg`

两种格式上传到 OSS / GitLab Release 并存，`.tar.gz` 保留供高级用户使用。

## 后端层

### 修改：`src/gateway/routes/connector.py`

`/connector/install-info` 的 `downloads` 字典新增两个 key：

```python
"mac_arm64_pkg":  f"{pkg}chatbot-connector-mac-arm64.pkg",
"mac_x86_64_pkg": f"{pkg}chatbot-connector-mac-x86_64.pkg",
```

原有 `mac_arm64` / `mac_x86_64`（`.tar.gz`）保留，供前端"高级选项"使用。

## 前端层

### 修改：`frontend/src/components/install/InstallPage.tsx`

**Mac 未连接状态：**

- 移除 `curl | bash` 命令块（`OSS_INSTALL_CMD` 相关 JSX 全部删除）
- 主按钮改为"下载安装包（.pkg）"，根据芯片类型（`chip`）指向 `dl.mac_arm64_pkg` 或 `dl.mac_x86_64_pkg`
- 新增折叠的"高级选项"区块，保留 `.tar.gz` 下载和 `curl | bash` 命令（给开发者）
- 安装步骤文案更新为：
  1. 点击下载安装包
  2. 双击 .pkg，按提示完成安装
  3. 本页显示「已连接」
  4. 返回聊天即可使用本机能力

**Mac 已连接状态：**
- 不改动（停止/重启/卸载三个命令保留）

**Linux：**
- 不改动

## 不在本次范围内

- macOS 代码签名 / Notarization（当前 binary 用 ad-hoc 签名，.pkg 同理）
- Windows / Linux 安装体验改进
- Connector 凭证动态注入（启动后自动配置，无需嵌入安装包）
