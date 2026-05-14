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
  --name icecream \
  --onedir \
  --add-data "skills:skills" \
  --hidden-import uvicorn.lifespan.on \
  --hidden-import uvicorn.protocols.http.auto \
  connector_main.py

if [[ "$PLATFORM" == "darwin" || "$PLATFORM" == "mac" ]]; then
  echo "=== Ad-hoc signing bundles (macOS Gatekeeper) ==="
  for bundle in chatbot-agent icecream; do
    bundle_dir="$DIST/$bundle"
    if [ -d "$bundle_dir" ]; then
      find "$bundle_dir" \( -name "*.dylib" -o -name "*.so" \) \
        -exec codesign --force --sign - {} \;
      codesign --force --sign - "$bundle_dir/$bundle"
      echo "Signed: $bundle"
    fi
  done

  echo "=== Wrapping icecream in .app bundle (required for macOS TCC permissions) ==="
  APP_BUNDLE="$DIST/icecream.app"
  rm -rf "$APP_BUNDLE"
  mkdir -p "$APP_BUNDLE/Contents/MacOS"
  cp -R "$DIST/icecream/." "$APP_BUNDLE/Contents/MacOS/"
  # PyInstaller in .app-bundle mode sets sys.prefix to Contents/Frameworks; symlink it to _internal
  # so base_library.zip, libpython, and lib-dynload are all found there automatically.
  ln -sfn "MacOS/_internal" "$APP_BUNDLE/Contents/Frameworks"
  cp "$ROOT/packaging/mac/Info.plist" "$APP_BUNDLE/Contents/Info.plist"
  # dist-info dirs are pip metadata, not needed at runtime; codesign rejects them as invalid bundles
  find "$APP_BUNDLE" -name "*.dist-info" -type d -exec rm -rf {} + 2>/dev/null || true
  codesign --force --deep --sign - "$APP_BUNDLE"
  echo "Wrapped: $APP_BUNDLE"
fi

echo "=== Packaging for $PLATFORM ==="
case "$PLATFORM" in
  darwin|mac)
    bash "$ROOT/packaging/mac/package.sh"
    ;;
  linux)
    tar -czf "$DIST/chatbot-agent-linux-x64.tar.gz" -C "$DIST" chatbot-agent
    tar -czf "$DIST/icecream-linux-x64.tar.gz" -C "$DIST" icecream
    echo "Built: $DIST/chatbot-agent-linux-x64.tar.gz"
    echo "Built: $DIST/icecream-linux-x64.tar.gz"
    ;;
  windows|mingw*|msys*)
    echo "Run Inno Setup compiler on packaging/windows/installer.iss"
    ;;
esac

echo "=== Done ==="
