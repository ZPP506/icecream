#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-connector"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
BIN_DIR="$HOME/.local/bin"
GITLAB_PROJECT_URL="https://gitlab.sh.sensetime.com/frontendhub/chatbot-agent"
TARBALL="$APP_NAME-linux-x64.tar.gz"

# 获取最新版本号
VERSION=$(curl -fsSL "${GITLAB_PROJECT_URL}/-/releases" | grep -oP 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1)
if [ -z "$VERSION" ]; then
  echo "Error: could not determine latest version" >&2
  exit 1
fi
RELEASE_BASE_URL="${GITLAB_PROJECT_URL}/-/packages/generic/${APP_NAME}/${VERSION}"

echo "Installing $APP_NAME..."

CONNECTOR_WS_URL="${CONNECTOR_WS_URL:-ws://127.0.0.1:8000/ws/connector}"
CONNECTOR_ID="${CONNECTOR_ID:-}"
CONNECTOR_TOKEN="${CONNECTOR_TOKEN:-}"
CONNECTOR_API_BASE_URL="${CONNECTOR_API_BASE_URL:-}"

if [ -z "$CONNECTOR_API_BASE_URL" ]; then
  CONNECTOR_API_BASE_URL=$(python3 - <<'PY'
from urllib.parse import urlparse
import os
ws = os.environ.get("CONNECTOR_WS_URL", "ws://127.0.0.1:8000/ws/connector")
p = urlparse(ws)
scheme = "https" if p.scheme == "wss" else "http"
host = p.netloc or "127.0.0.1:8000"
print(f"{scheme}://{host}")
PY
)
fi

if [ -z "$CONNECTOR_ID" ] || [ -z "$CONNECTOR_TOKEN" ]; then
  REGISTER_JSON=$(curl -fsSL -X POST "${CONNECTOR_API_BASE_URL}/connector/devices/register" \
    -H 'Content-Type: application/json' \
    -d '{"label":"linux-installer"}')
  CONNECTOR_ID=$(printf "%s" "$REGISTER_JSON" | python3 -c 'import json,sys;print(json.load(sys.stdin)["connector_id"])')
  CONNECTOR_TOKEN=$(printf "%s" "$REGISTER_JSON" | python3 -c 'import json,sys;print(json.load(sys.stdin)["token"])')
fi

# Download
mkdir -p "$INSTALL_DIR"
curl -fsSL "$RELEASE_BASE_URL/$TARBALL" -o "/tmp/$TARBALL"
tar -xzf "/tmp/$TARBALL" -C "$INSTALL_DIR" --strip-components=1
rm "/tmp/$TARBALL"

umask 077
cat > "$INSTALL_DIR/connector.env" <<EOF
CONNECTOR_WS_URL=${CONNECTOR_WS_URL}
CONNECTOR_ID=${CONNECTOR_ID}
CONNECTOR_TOKEN=${CONNECTOR_TOKEN}
CONNECTOR_API_BASE_URL=${CONNECTOR_API_BASE_URL}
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

SYSTEMD_DIR="$HOME/.config/systemd/user"
UNIT_PATH="$SYSTEMD_DIR/chatbot-connector.service"

if command -v systemctl >/dev/null 2>&1; then
  mkdir -p "$SYSTEMD_DIR"
  cat > "$UNIT_PATH" <<EOF
[Unit]
Description=ChatBot-Agent Local Connector
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=%h/.local/share/${APP_NAME}
ExecStart=%h/.local/bin/${APP_NAME}
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable --now chatbot-connector.service 2>/dev/null || {
    echo "Note: could not start user service (log in with lingering or run: systemctl --user start chatbot-connector.service)" >&2
  }
  echo ""
  echo "User systemd service enabled: chatbot-connector.service"
  echo "Status: systemctl --user status chatbot-connector.service"
  echo "Stop: systemctl --user stop chatbot-connector.service"
  echo "Disable: systemctl --user disable chatbot-connector.service"
else
  echo ""
  echo "Note: systemctl not found; start manually: chatbot-connector"
fi

echo ""
echo "Installation complete!"
echo "Then open cloud UI: https://<your-domain>/ui/install"
