#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-connector"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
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

CONNECTOR_WS_URL="${CONNECTOR_WS_URL:-ws://127.0.0.1:8000/ws/connector}"
CONNECTOR_ID="${CONNECTOR_ID:-default}"
CONNECTOR_TOKEN="${CONNECTOR_TOKEN:-dev-connector-token}"

mkdir -p "$INSTALL_DIR"
curl -fsSL "$RELEASE_BASE_URL/$TARBALL" -o "/tmp/$TARBALL"
tar -xzf "/tmp/$TARBALL" -C "$INSTALL_DIR" --strip-components=1
rm "/tmp/$TARBALL"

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
echo "Local Connector is registered as a background service (LaunchAgent)."
echo "Logs: $INSTALL_DIR/logs/launchd.{out,err}.log"
echo "Check status: launchctl print gui/${UID_NUM}/${LAUNCH_LABEL}"
echo "Stop: launchctl bootout gui/${UID_NUM}/${LAUNCH_LABEL}"
echo "Then open cloud UI: https://<your-domain>/ui/install"
