#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-agent"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
BIN_DIR="$HOME/.local/bin"
GITEE_REPO="sensetimelib/chat-bot-agent"
TARBALL="$APP_NAME-linux-x64.tar.gz"

# 获取最新 Release 的附件下载地址
echo "Fetching latest release info..."
RELEASE_JSON=$(curl -fsSL "https://gitee.com/api/v5/repos/${GITEE_REPO}/releases/latest")
VERSION=$(echo "$RELEASE_JSON" | grep -o '"tag_name":"[^"]*"' | cut -d'"' -f4)
DOWNLOAD_URL=$(echo "$RELEASE_JSON" | grep -o '"browser_download_url":"[^"]*'"$TARBALL"'[^"]*"' | cut -d'"' -f4)

if [ -z "$VERSION" ] || [ -z "$DOWNLOAD_URL" ]; then
  echo "Error: could not fetch latest release from Gitee." >&2
  echo "Please visit https://gitee.com/${GITEE_REPO}/releases and download manually." >&2
  exit 1
fi
echo "Found version: $VERSION"

echo "Installing $APP_NAME..."

# Download
mkdir -p "$INSTALL_DIR"
curl -fsSL "$DOWNLOAD_URL" -o "/tmp/$TARBALL"
tar -xzf "/tmp/$TARBALL" -C "$INSTALL_DIR" --strip-components=1
rm "/tmp/$TARBALL"

# Launcher
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$APP_NAME" <<'EOF'
#!/usr/bin/env bash
INSTALL_DIR="$HOME/.local/share/chatbot-agent"
cd "$INSTALL_DIR"
exec "$INSTALL_DIR/chatbot-agent-bin" --host 127.0.0.1 --port 8000 "$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

echo ""
echo "Installation complete!"
echo "Run: chatbot-agent"
echo "Then open: http://localhost:8000/ui"
