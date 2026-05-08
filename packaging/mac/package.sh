#!/usr/bin/env bash
set -euo pipefail

ARCH=$(uname -m)   # arm64 or x86_64
DIST_DIR="$(dirname "$0")/../../dist"
PKG_OUT="$DIST_DIR/chatbot-agent-mac-${ARCH}.tar.gz"
CONNECTOR_OUT="$DIST_DIR/chatbot-connector-mac-${ARCH}.tar.gz"

tar -czf "$PKG_OUT" -C "$DIST_DIR" chatbot-agent
tar -czf "$CONNECTOR_OUT" -C "$DIST_DIR" chatbot-connector

echo "Built: $PKG_OUT  (arch: $ARCH)"
echo "Built: $CONNECTOR_OUT  (arch: $ARCH)"
