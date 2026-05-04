#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="$(dirname "$0")/../../dist"
PAYLOAD="$DIST_DIR/mac-payload"
PKG_OUT="$DIST_DIR/chatbot-agent-mac.pkg"

mkdir -p "$PAYLOAD/Applications/ChatBotAgent"

# Copy PyInstaller output
cp -r "$DIST_DIR/chatbot-agent/" "$PAYLOAD/Applications/ChatBotAgent/"

# Scripts dir
SCRIPTS_DIR="$(mktemp -d)"
cp "$(dirname "$0")/postinstall" "$SCRIPTS_DIR/postinstall"
chmod +x "$SCRIPTS_DIR/postinstall"

pkgbuild \
  --root "$PAYLOAD" \
  --scripts "$SCRIPTS_DIR" \
  --identifier "com.yourapp.chatbot-agent" \
  --version "1.0.0" \
  --install-location "/" \
  "$PKG_OUT"

echo "Built: $PKG_OUT"
