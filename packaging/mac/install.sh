#!/usr/bin/env bash
set -euo pipefail

APP_NAME="chatbot-agent"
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

mkdir -p "$INSTALL_DIR"
curl -fsSL "$RELEASE_BASE_URL/$TARBALL" -o "/tmp/$TARBALL"
tar -xzf "/tmp/$TARBALL" -C "$INSTALL_DIR" --strip-components=1
rm "/tmp/$TARBALL"

xattr -dr com.apple.quarantine "$INSTALL_DIR" 2>/dev/null || true

mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$APP_NAME" <<'EOF'
#!/usr/bin/env bash
INSTALL_DIR="$HOME/.local/share/chatbot-agent"
cd "$INSTALL_DIR"
exec "$INSTALL_DIR/chatbot-agent" --host 127.0.0.1 --port 8000 "$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

echo ""
echo "Installation complete!"
echo "Run: chatbot-agent"
echo "Then open: http://localhost:8000/ui"
