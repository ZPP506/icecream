#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ARCH=$(uname -m)   # arm64 or x86_64
DIST_DIR="$SCRIPT_DIR/../../dist"
VERSION="${CONNECTOR_VERSION:-1.0.0}"

PKG_OUT="$DIST_DIR/chatbot-agent-mac-${ARCH}.tar.gz"
CONNECTOR_OUT="$DIST_DIR/chatbot-connector-mac-${ARCH}.tar.gz"

tar -czf "$PKG_OUT" -C "$DIST_DIR" chatbot-agent
tar -czf "$CONNECTOR_OUT" -C "$DIST_DIR" chatbot-connector

echo "Built: $PKG_OUT  (arch: $ARCH)"
echo "Built: $CONNECTOR_OUT  (arch: $ARCH)"

# 构建 .pkg 安装包
"$SCRIPT_DIR/build-pkg.sh" "$VERSION"
