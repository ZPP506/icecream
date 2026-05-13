#!/usr/bin/env bash
set -euo pipefail

APP_NAME="icecream"
SHARE_DIR="$HOME/.local/share"
INSTALL_DIR="$SHARE_DIR/$APP_NAME.app"
BINARY="$INSTALL_DIR/Contents/MacOS/$APP_NAME"
LOGS_DIR="$INSTALL_DIR/logs"
BIN_DIR="$HOME/.local/bin"
GITLAB_PROJECT_URL="https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent"

ARCH=$(uname -m)   # arm64 (M 芯片) or x86_64 (Intel)
TARBALL="$APP_NAME-mac-${ARCH}.tar.gz"

VERSION=$(curl -fsSL "${GITLAB_PROJECT_URL}/-/releases" | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1)
if [ -z "$VERSION" ]; then
  echo "Error: could not determine latest version" >&2
  exit 1
fi
RELEASE_BASE_URL="${GITLAB_PROJECT_URL}/-/packages/generic/${APP_NAME}/${VERSION}"

echo "Installing $APP_NAME $VERSION (${ARCH})..."

mkdir -p "$SHARE_DIR"
curl -fsSL "$RELEASE_BASE_URL/$TARBALL" -o "/tmp/$TARBALL"
rm -rf "$INSTALL_DIR"
tar -xzf "/tmp/$TARBALL" -C "$SHARE_DIR"
rm "/tmp/$TARBALL"

xattr -dr com.apple.quarantine "$INSTALL_DIR" 2>/dev/null || true
rm -rf "$SHARE_DIR/$APP_NAME" 2>/dev/null || true  # 清理旧版平铺安装

mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$APP_NAME" <<'EOF'
#!/usr/bin/env bash
BINARY="$HOME/.local/share/icecream.app/Contents/MacOS/icecream"
cd "$(dirname "$BINARY")"
exec "$BINARY" "$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

mkdir -p "$LOGS_DIR"
LAUNCH_LABEL="com.chatbotagent.connector"
PLIST="$HOME/Library/LaunchAgents/${LAUNCH_LABEL}.plist"
LAUNCHER_ABS="$HOME/.local/bin/$APP_NAME"
UID_NUM="$(id -u)"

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
  <string>${LOGS_DIR}/launchd.out.log</string>
  <key>StandardErrorPath</key>
  <string>${LOGS_DIR}/launchd.err.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/${UID_NUM}/${LAUNCH_LABEL}" 2>/dev/null || true
if ! launchctl bootstrap "gui/${UID_NUM}" "$PLIST" 2>/dev/null; then
  echo "Warning: launchctl bootstrap failed; try: launchctl load $PLIST" >&2
fi

echo ""
echo "Installation complete!"
echo "请在「系统设置 → 隐私与安全性 → 完全磁盘访问权限」中将「雪糕」加入允许列表。"
open "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles" 2>/dev/null || true
echo ""
echo "Logs: $LOGS_DIR/launchd.{out,err}.log"
echo "Check status: launchctl print gui/${UID_NUM}/${LAUNCH_LABEL}"
echo "Stop: launchctl bootout gui/${UID_NUM}/${LAUNCH_LABEL}"
echo "Then open cloud UI: https://<your-domain>/ui/install"
