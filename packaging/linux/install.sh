#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-agent"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
BIN_DIR="$HOME/.local/bin"
RELEASE_BASE_URL="https://yourapp.com/downloads"
TARBALL="$APP_NAME-linux-x64.tar.gz"

echo "Installing $APP_NAME..."

# Download
mkdir -p "$INSTALL_DIR"
curl -fsSL "$RELEASE_BASE_URL/$TARBALL" -o "/tmp/$TARBALL"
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
