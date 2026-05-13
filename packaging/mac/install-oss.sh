#!/usr/bin/env bash
set -euo pipefail

APP_NAME="icecream"
SHARE_DIR="$HOME/.local/share"
INSTALL_DIR="$SHARE_DIR/$APP_NAME.app"
BINARY="$INSTALL_DIR/Contents/MacOS/$APP_NAME"
LOGS_DIR="$INSTALL_DIR/logs"
BIN_DIR="$HOME/.local/bin"

ARCH=$(uname -m)  # arm64 or x86_64
DEFAULT_URL="https://icecreamxin.oss-cn-beijing.aliyuncs.com/icecream-mac-${ARCH}.tar.gz"
CONNECTOR_TARBALL_URL="${CONNECTOR_TARBALL_URL:-$DEFAULT_URL}"
CONNECTOR_WS_URL="${CONNECTOR_WS_URL:-ws://127.0.0.1:8000/ws/connector}"
CONNECTOR_ID="${CONNECTOR_ID:-default}"
CONNECTOR_TOKEN="${CONNECTOR_TOKEN:-dev-connector-token}"

TARBALL_TMP="/tmp/icecream-mac-${ARCH}.tar.gz"

echo "Installing $APP_NAME from OSS..."
echo "Download: $CONNECTOR_TARBALL_URL"

mkdir -p "$SHARE_DIR"
curl -fsSL "$CONNECTOR_TARBALL_URL" -o "$TARBALL_TMP"
rm -rf "$INSTALL_DIR"
tar -xzf "$TARBALL_TMP" -C "$SHARE_DIR"
rm -f "$TARBALL_TMP"

xattr -dr com.apple.quarantine "$INSTALL_DIR" 2>/dev/null || true
rm -rf "$SHARE_DIR/$APP_NAME" 2>/dev/null || true  # 清理旧版平铺安装

umask 077
cat > "$INSTALL_DIR/connector.env" <<EOF
CONNECTOR_WS_URL=${CONNECTOR_WS_URL}
CONNECTOR_ID=${CONNECTOR_ID}
CONNECTOR_TOKEN=${CONNECTOR_TOKEN}
EOF
chmod 600 "$INSTALL_DIR/connector.env"

mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$APP_NAME" <<'EOF'
#!/usr/bin/env bash
BINARY="$HOME/.local/share/icecream.app/Contents/MacOS/icecream"
INSTALL_DIR="$(dirname "$BINARY")/.."
cd "$(dirname "$BINARY")"
set -a
ENV_FILE="$HOME/.local/share/icecream.app/connector.env"
[ -f "$ENV_FILE" ] && source "$ENV_FILE"
set +a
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
echo "Stop service: launchctl bootout gui/${UID_NUM}/${LAUNCH_LABEL}"
