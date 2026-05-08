#!/usr/bin/env bash
# Build frontend, then PyInstaller bundle for the current platform.
# Usage: bash packaging/build.sh [mac|windows|linux]
set -euo pipefail

PLATFORM="${1:-$(uname -s | tr '[:upper:]' '[:lower:]')}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/dist"

echo "=== Building frontend ==="
cd "$ROOT/frontend"
npm run build
cd "$ROOT"

echo "=== Building Cloud app bundle ==="
uv run pyinstaller -y \
  --name chatbot-agent \
  --onedir \
  --add-data "frontend/dist:frontend/dist" \
  --add-data "skills:skills" \
  --add-data "src/store/schema.sql:src/store" \
  --hidden-import uvicorn.lifespan.on \
  --hidden-import uvicorn.protocols.http.auto \
  main.py

echo "=== Building Local Connector bundle ==="
uv run pyinstaller -y \
  --name chatbot-connector \
  --onedir \
  --add-data "skills:skills" \
  --hidden-import uvicorn.lifespan.on \
  --hidden-import uvicorn.protocols.http.auto \
  connector_main.py

echo "=== Packaging for $PLATFORM ==="
case "$PLATFORM" in
  darwin|mac)
    bash "$ROOT/packaging/mac/package.sh"
    ;;
  linux)
    tar -czf "$DIST/chatbot-agent-linux-x64.tar.gz" -C "$DIST" chatbot-agent
    tar -czf "$DIST/chatbot-connector-linux-x64.tar.gz" -C "$DIST" chatbot-connector
    echo "Built: $DIST/chatbot-agent-linux-x64.tar.gz"
    echo "Built: $DIST/chatbot-connector-linux-x64.tar.gz"
    ;;
  windows|mingw*|msys*)
    echo "Run Inno Setup compiler on packaging/windows/installer.iss"
    ;;
esac

echo "=== Done ==="
