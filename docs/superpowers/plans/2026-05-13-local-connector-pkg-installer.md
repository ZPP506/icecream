# Local Connector Mac .pkg 安装器 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 Mac 用户提供双击即可安装的 `.pkg` 安装包，彻底去掉终端命令操作，同时保持 Windows/Linux 不变。

**Architecture:** 新增打包脚本（`build-pkg.sh` + `postinstall`）产出 `.pkg` 文件；后端 `install-info` 接口新增 pkg 下载 URL；前端 `InstallPage.tsx` Mac 区域将主 CTA 改为下载 `.pkg`，原命令行方式移入折叠的「高级选项」。

**Tech Stack:** Bash (`pkgbuild`)、Python/FastAPI、React/TypeScript

---

## 文件清单

| 操作 | 路径 |
|------|------|
| 创建 | `packaging/mac/pkg-scripts/postinstall` |
| 创建 | `packaging/mac/build-pkg.sh` |
| 修改 | `packaging/mac/package.sh` |
| 修改 | `src/gateway/routes/connector.py` |
| 修改 | `tests/test_gateway/test_connector.py` |
| 修改 | `frontend/src/components/install/InstallPage.tsx` |

---

## Task 1: 后端——新增 `.pkg` 下载 URL（TDD）

**Files:**
- Modify: `tests/test_gateway/test_connector.py`
- Modify: `src/gateway/routes/connector.py`

- [ ] **Step 1: 在测试文件末尾追加失败测试**

打开 `tests/test_gateway/test_connector.py`，在文件末尾追加：

```python
async def test_install_info_pkg_urls(app, monkeypatch):
    from unittest.mock import MagicMock
    import src.gateway.routes.connector as conn_mod
    mock_settings = MagicMock()
    mock_settings.connector_public_base_url = "https://example.com"
    mock_settings.connector_package_version = "1.2.3"
    monkeypatch.setattr(conn_mod, "settings", mock_settings)
    a, _ = app
    async with AsyncClient(transport=ASGITransport(app=a), base_url="http://test") as client:
        resp = await client.get("/connector/install-info")
    assert resp.status_code == 200
    data = resp.json()
    downloads = data["downloads"]
    assert downloads is not None
    assert "mac_arm64_pkg" in downloads
    assert "mac_x86_64_pkg" in downloads
    pkg_base = "https://example.com/-/packages/generic/chatbot-connector/1.2.3/"
    assert downloads["mac_arm64_pkg"] == f"{pkg_base}chatbot-connector-mac-arm64.pkg"
    assert downloads["mac_x86_64_pkg"] == f"{pkg_base}chatbot-connector-mac-x86_64.pkg"
```

- [ ] **Step 2: 运行，确认测试失败**

```bash
cd /Users/zhangpengpeng/Desktop/_AI项目/ChatBot-Agent
python -m pytest tests/test_gateway/test_connector.py::test_install_info_pkg_urls -v
```

期望输出：`FAILED` — `AssertionError: assert 'mac_arm64_pkg' in {...}`

- [ ] **Step 3: 修改 `src/gateway/routes/connector.py`，新增 pkg key**

找到 `downloads` 字典定义（第 28-34 行），替换为：

```python
        downloads = {
            "mac_arm64":      f"{pkg}chatbot-connector-mac-arm64.tar.gz",
            "mac_x86_64":     f"{pkg}chatbot-connector-mac-x86_64.tar.gz",
            "mac_arm64_pkg":  f"{pkg}chatbot-connector-mac-arm64.pkg",
            "mac_x86_64_pkg": f"{pkg}chatbot-connector-mac-x86_64.pkg",
            "linux_x64":      f"{pkg}chatbot-connector-linux-x64.tar.gz",
            "windows_exe":    f"{pkg}chatbot-connector-windows.exe",
        }
```

- [ ] **Step 4: 运行所有 connector 测试，确认全部通过**

```bash
python -m pytest tests/test_gateway/test_connector.py -v
```

期望输出：所有测试 `PASSED`

- [ ] **Step 5: Commit**

```bash
git add tests/test_gateway/test_connector.py src/gateway/routes/connector.py
git commit -m "feat: add mac pkg download URLs to connector install-info endpoint"
```

---

## Task 2: 打包——创建 `postinstall` 脚本

**Files:**
- 创建: `packaging/mac/pkg-scripts/postinstall`

- [ ] **Step 1: 创建目录和文件**

```bash
mkdir -p packaging/mac/pkg-scripts
```

创建 `packaging/mac/pkg-scripts/postinstall`，内容如下：

```bash
#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-connector"
LAUNCH_LABEL="com.chatbotagent.connector"
PAYLOAD_DIR="/usr/local/share/$APP_NAME"

# pkg postinstall 以 root 运行，需要检测真实登录用户
CURRENT_USER=$(stat -f '%Su' /dev/console 2>/dev/null || echo "")
if [ -z "$CURRENT_USER" ] || [ "$CURRENT_USER" = "root" ]; then
    echo "Warning: could not detect logged-in user, skipping LaunchAgent setup" >&2
    exit 0
fi

USER_HOME=$(eval echo ~"$CURRENT_USER")
UID_NUM=$(id -u "$CURRENT_USER")

INSTALL_DIR="$USER_HOME/.local/share/$APP_NAME"
BIN_DIR="$USER_HOME/.local/bin"
PLIST="$USER_HOME/Library/LaunchAgents/${LAUNCH_LABEL}.plist"
LAUNCHER_ABS="$BIN_DIR/$APP_NAME"

# 1. 复制 binary 到用户目录
mkdir -p "$INSTALL_DIR"
cp -R "$PAYLOAD_DIR/" "$INSTALL_DIR/"
chown -R "$CURRENT_USER" "$INSTALL_DIR"

# 2. 创建 wrapper 启动脚本
mkdir -p "$BIN_DIR"
cat > "$LAUNCHER_ABS" <<'EOF'
#!/usr/bin/env bash
INSTALL_DIR="$HOME/.local/share/chatbot-connector"
cd "$INSTALL_DIR"
exec "$INSTALL_DIR/chatbot-connector" "$@"
EOF
chmod +x "$LAUNCHER_ABS"
chown "$CURRENT_USER" "$LAUNCHER_ABS"

# 3. 写入 LaunchAgent plist
mkdir -p "$USER_HOME/Library/LaunchAgents"
mkdir -p "$INSTALL_DIR/logs"
chown -R "$CURRENT_USER" "$INSTALL_DIR/logs"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>${LAUNCH_LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>${LAUNCHER_ABS}</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>${INSTALL_DIR}/logs/launchd.out.log</string>
  <key>StandardErrorPath</key>
  <string>${INSTALL_DIR}/logs/launchd.err.log</string>
</dict>
</plist>
EOF
chown "$CURRENT_USER" "$PLIST"

# 4. 注册并启动 LaunchAgent（以用户身份）
sudo -u "$CURRENT_USER" launchctl bootout "gui/${UID_NUM}/${LAUNCH_LABEL}" 2>/dev/null || true
sudo -u "$CURRENT_USER" launchctl bootstrap "gui/${UID_NUM}" "$PLIST" 2>/dev/null || true

# 5. 清理 payload（只是传输媒介）
rm -rf "$PAYLOAD_DIR"

echo "chatbot-connector installed and started for user: $CURRENT_USER"
```

- [ ] **Step 2: 赋予可执行权限**

```bash
chmod +x packaging/mac/pkg-scripts/postinstall
```

- [ ] **Step 3: Commit**

```bash
git add packaging/mac/pkg-scripts/postinstall
git commit -m "feat: add postinstall script for Mac .pkg installer"
```

---

## Task 3: 打包——创建 `build-pkg.sh`

**Files:**
- 创建: `packaging/mac/build-pkg.sh`

- [ ] **Step 1: 创建 `packaging/mac/build-pkg.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DIST_DIR="$REPO_ROOT/dist"
VERSION="${1:-1.0.0}"
ARCH=$(uname -m)  # arm64 or x86_64

PKG_SCRIPTS_DIR="$SCRIPT_DIR/pkg-scripts"
CONNECTOR_DIST="$DIST_DIR/chatbot-connector"
PKG_OUT="$DIST_DIR/chatbot-connector-mac-${ARCH}.pkg"

if [ ! -d "$CONNECTOR_DIST" ]; then
    echo "Error: connector dist not found at $CONNECTOR_DIST" >&2
    echo "Run PyInstaller first to build the binary." >&2
    exit 1
fi

echo "Building $PKG_OUT (version $VERSION, arch $ARCH)..."

pkgbuild \
    --root "$CONNECTOR_DIST" \
    --install-location "/usr/local/share/chatbot-connector" \
    --scripts "$PKG_SCRIPTS_DIR" \
    --identifier "com.chatbotagent.connector" \
    --version "$VERSION" \
    "$PKG_OUT"

echo "Built: $PKG_OUT"
```

- [ ] **Step 2: 赋予可执行权限**

```bash
chmod +x packaging/mac/build-pkg.sh
```

- [ ] **Step 3: Commit**

```bash
git add packaging/mac/build-pkg.sh
git commit -m "feat: add build-pkg.sh to produce Mac .pkg installer"
```

---

## Task 4: 打包——更新 `package.sh` 调用 `build-pkg.sh`

**Files:**
- 修改: `packaging/mac/package.sh`

- [ ] **Step 1: 在 `packaging/mac/package.sh` 末尾追加 pkg 构建调用**

当前 `package.sh` 内容（全文）：

```bash
#!/usr/bin/env bash
set -euo pipefail

ARCH=$(uname -m)   # arm64 or x86_64
DIST_DIR="$(dirname "$0")/../../dist"
PKG_OUT="$DIST_DIR/chatbot-agent-mac-${ARCH}.tar.gz"
CONNECTOR_OUT="$DIST_DIR/chatbot-connector-mac-${ARCH}.tar.gz"

tar -czf "$PKG_OUT" -C "$DIST_DIR" chatbot-agent
tar -czf "$CONNECTOR_OUT" -C "$DIST_DIR" chatbot-connector

echo "Built: $PKG_OUT  (arch: $ARCH)"
echo "Built: $CONNECTOR_OUT  (arch: $ARCH)"
```

替换为（追加 pkg 构建，VERSION 从环境变量读取）：

```bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ARCH=$(uname -m)   # arm64 or x86_64
DIST_DIR="$SCRIPT_DIR/../../dist"
VERSION="${CONNECTOR_VERSION:-1.0.0}"

PKG_OUT="$DIST_DIR/chatbot-agent-mac-${ARCH}.tar.gz"
CONNECTOR_OUT="$DIST_DIR/chatbot-connector-mac-${ARCH}.tar.gz"

tar -czf "$PKG_OUT" -C "$DIST_DIR" chatbot-agent
tar -czf "$CONNECTOR_OUT" -C "$DIST_DIR" chatbot-connector

echo "Built: $PKG_OUT  (arch: $ARCH)"
echo "Built: $CONNECTOR_OUT  (arch: $ARCH)"

# 构建 .pkg 安装包
"$SCRIPT_DIR/build-pkg.sh" "$VERSION"
```

- [ ] **Step 2: Commit**

```bash
git add packaging/mac/package.sh
git commit -m "feat: update package.sh to also build .pkg installer"
```

---

## Task 5: 前端——更新 `InstallPage.tsx`

**Files:**
- 修改: `frontend/src/components/install/InstallPage.tsx`

- [ ] **Step 1: 更新 `ConnectorInstallInfo` 类型（若有单独类型定义则在 `@/api/client` 处修改，否则跳过）**

检查 `frontend/src/api/client.ts`（或类似路径），找到 `ConnectorInstallInfo` 类型定义，将 `downloads` 的类型更新为包含 pkg key：

```typescript
export type ConnectorInstallInfo = {
  connector_public_base_url: string
  connector_package_version: string
  downloads: {
    mac_arm64?: string
    mac_x86_64?: string
    mac_arm64_pkg?: string
    mac_x86_64_pkg?: string
    linux_x64?: string
    windows_exe?: string
  } | null
  install_scripts: {
    mac?: string
    linux?: string
  }
}
```

- [ ] **Step 2: 更新 Mac 未连接区块**

在 `InstallPage.tsx` 中，将 Mac 未连接时的整个渲染块（目前在 `<div className="rounded-lg border bg-card p-4 shadow-sm space-y-2">` 内）替换为如下结构：

```tsx
{os !== 'mac' ? (
  // Linux / Windows 原有逻辑（不改动）
  <div className="rounded-lg border bg-card p-4 shadow-sm space-y-2">
    {os === 'linux' && dl?.linux_x64 && (
      <Button className="w-full" onClick={() => openUrl(dl.linux_x64!)}>
        下载 Connector（Linux x64）
      </Button>
    )}
    {os === 'windows' && dl?.windows_exe && (
      <Button className="w-full" onClick={() => openUrl(dl.windows_exe!)}>
        下载 Windows 安装包
      </Button>
    )}
    {os === 'linux' && scripts?.linux && (
      <Button variant="outline" className="w-full"
        onClick={() => copyText(`curl -fsSL '${scripts.linux}' | sh`, '已复制：在终端中粘贴并回车')}>
        一键复制安装命令（Linux）
      </Button>
    )}
    {!dl && (
      <p className="text-xs text-muted-foreground">
        管理员未配置安装包版本号，无法直接下载。请使用上方命令行安装。
      </p>
    )}
  </div>
) : (
  // Mac：主 CTA 为 .pkg，高级选项折叠
  <div className="space-y-3">
    <div className="rounded-lg border bg-card p-4 shadow-sm space-y-3">
      <p className="text-sm font-medium">下载安装包</p>
      {chip === 'arm64' && dl?.mac_arm64_pkg && (
        <Button className="w-full" onClick={() => openUrl(dl.mac_arm64_pkg!)}>
          下载 Connector 安装包（Apple 芯片）
        </Button>
      )}
      {chip === 'x86_64' && dl?.mac_x86_64_pkg && (
        <Button className="w-full" onClick={() => openUrl(dl.mac_x86_64_pkg!)}>
          下载 Connector 安装包（Intel）
        </Button>
      )}
      {!dl?.mac_arm64_pkg && !dl?.mac_x86_64_pkg && (
        <p className="text-xs text-muted-foreground">
          管理员未配置安装包版本号，请使用下方命令行安装。
        </p>
      )}
      <p className="text-xs text-muted-foreground">
        双击 .pkg 文件，按提示完成安装，服务将自动在后台运行。
      </p>
    </div>

    <details className="rounded-lg border bg-card p-3 shadow-sm">
      <summary className="cursor-pointer select-none text-sm text-muted-foreground">
        高级选项（命令行安装）
      </summary>
      <div className="mt-3 space-y-2">
        <div className="flex items-center gap-2 rounded-md bg-muted px-3 py-2 font-mono text-xs">
          <span className="flex-1 select-all break-all">{OSS_INSTALL_CMD}</span>
          <Button size="sm" variant="ghost" className="h-6 shrink-0 px-2 text-xs"
            onClick={() => copyText(OSS_INSTALL_CMD, '已复制，粘贴到终端回车即可')}>
            复制
          </Button>
        </div>
        {dl?.mac_arm64 && chip === 'arm64' && (
          <Button variant="outline" size="sm" className="w-full text-xs"
            onClick={() => openUrl(dl.mac_arm64!)}>
            下载 .tar.gz（Apple 芯片）
          </Button>
        )}
        {dl?.mac_x86_64 && chip === 'x86_64' && (
          <Button variant="outline" size="sm" className="w-full text-xs"
            onClick={() => openUrl(dl.mac_x86_64!)}>
            下载 .tar.gz（Intel）
          </Button>
        )}
      </div>
    </details>
  </div>
)}
```

- [ ] **Step 3: 更新安装步骤文案，Mac 和非 Mac 显示不同内容**

将 `steps` 数组定义替换为：

```tsx
const steps = os === 'mac'
  ? [
      { label: '下载 .pkg 安装包', done: detected },
      { label: '双击安装包，按提示完成安装', done: detected },
      { label: '本页显示「已连接」', done: detected },
      { label: '返回聊天即可使用本机能力', done: detected },
    ]
  : [
      { label: '点击按钮下载或复制安装命令', done: detected },
      { label: '在本机完成安装后运行 chatbot-connector', done: detected },
      { label: '本页显示「已连接」', done: detected },
      { label: '返回聊天即可使用本机能力', done: detected },
    ]
```

- [ ] **Step 4: 确认 TypeScript 无类型错误**

```bash
cd frontend && npx tsc --noEmit
```

期望输出：无报错退出（exit 0）

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/install/InstallPage.tsx
# 若修改了 api/client.ts 也一并加入
git commit -m "feat: update InstallPage to use .pkg as primary Mac install method"
```

---

## 自检

- [x] 后端新增 `mac_arm64_pkg` / `mac_x86_64_pkg` key，有测试覆盖
- [x] `postinstall` 脚本以 root 运行但正确切换到真实用户
- [x] `build-pkg.sh` 从 `dist/chatbot-connector/` 读取 binary，与 PyInstaller 产出路径一致
- [x] `package.sh` 通过 `CONNECTOR_VERSION` 环境变量传版本号
- [x] 前端 Mac 主 CTA 改为 `.pkg`，命令行折叠在「高级选项」
- [x] Linux / Windows 前端逻辑未改动
- [x] `.tar.gz` 格式和 `curl | bash` 命令保留在高级选项，不影响高级用户
