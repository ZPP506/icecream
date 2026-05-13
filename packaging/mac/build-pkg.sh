#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DIST_DIR="$REPO_ROOT/dist"
VERSION="${1:-1.0.0}"
ARCH=$(uname -m)  # arm64 or x86_64

PKG_SCRIPTS_DIR="$SCRIPT_DIR/pkg-scripts"
CONNECTOR_DIST="$DIST_DIR/chatbot-connector"
PKG_OUT="$DIST_DIR/chatbot-connector-mac-${ARCH}.pkg"

if [ ! -d "$CONNECTOR_DIST" ]; then
    echo "Error: connector dist not found at $CONNECTOR_DIST" >&2
    echo "Run PyInstaller first to build the binary." >&2
    exit 1
fi

echo "Building $PKG_OUT (version $VERSION, arch $ARCH)..."

pkgbuild \
    --root "$CONNECTOR_DIST" \
    --install-location "/usr/local/share/chatbot-connector" \
    --scripts "$PKG_SCRIPTS_DIR" \
    --identifier "com.chatbotagent.connector" \
    --version "$VERSION" \
    "$PKG_OUT"

echo "Built: $PKG_OUT"
