#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-connector"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
BIN_DIR="$HOME/.local/bin"

# 默认使用你当前的 OSS 包地址；可通过环境变量覆盖
ARCH=$(uname -m)  # arm64 or x86_64
DEFAULT_URL="https://icecreamxin.oss-cn-beijing.aliyuncs.com/chatbot-connector-mac-${ARCH}.tar.gz"
CONNECTOR_TARBALL_URL="${CONNECTOR_TARBALL_URL:-$DEFAULT_URL}"
CONNECTOR_WS_URL="${CONNECTOR_WS_URL:-ws://127.0.0.1:8000/ws/connector}"
CONNECTOR_ID="${CONNECTOR_ID:-default}"
CONNECTOR_TOKEN="${CONNECTOR_TOKEN:-dev-connector-token}"

TARBALL_TMP="/tmp/chatbot-connector-mac-${ARCH}.tar.gz"

echo "Installing $APP_NAME from OSS..."
echo "Download: $CONNECTOR_TARBALL_URL"

mkdir -p "$INSTALL_DIR"
curl -fsSL "$CONNECTOR_TARBALL_URL" -o "$TARBALL_TMP"
tar -xzf "$TARBALL_TMP" -C "$INSTALL_DIR" --strip-components=1
rm -f "$TARBALL_TMP"

xattr -dr com.apple.quarantine "$INSTALL_DIR" 2>/dev/null || true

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
INSTALL_DIR="$HOME/.local/share/chatbot-connector"
cd "$INSTALL_DIR"
set -a
# shellcheck disable=SC1091
source "$INSTALL_DIR/connector.env"
set +a
exec "$INSTALL_DIR/chatbot-connector" "$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

mkdir -p "$INSTALL_DIR/logs"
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
  <string>${INSTALL_DIR}/logs/launchd.out.log</string>
  <key>StandardErrorPath</key>
  <string>${INSTALL_DIR}/logs/launchd.err.log</string>
</dict>
</plist>
EOF

launchctl bootout "gui/${UID_NUM}/${LAUNCH_LABEL}" 2>/dev/null || true
if ! launchctl bootstrap "gui/${UID_NUM}" "$PLIST" 2>/dev/null; then
  echo "Warning: launchctl bootstrap failed; try: launchctl load $PLIST" >&2
fi

echo ""
echo "Installation complete!"
echo "Local Connector is registered as a background service."
echo "Logs: $INSTALL_DIR/logs/launchd.{out,err}.log"
echo "Check status: launchctl print gui/${UID_NUM}/${LAUNCH_LABEL}"
echo "Stop service: launchctl bootout gui/${UID_NUM}/${LAUNCH_LABEL}"
