#!/usr/bin/env bash
set -euo pipefail

DIST_DIR="$(dirname "$0")/../../dist"
PKG_OUT="$DIST_DIR/chatbot-agent-mac-x64.tar.gz"

tar -czf "$PKG_OUT" -C "$DIST_DIR" chatbot-agent

echo "Built: $PKG_OUT"
