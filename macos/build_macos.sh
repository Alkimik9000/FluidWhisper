#!/usr/bin/env bash
# Build the native macOS FluidVoice app from this fork (unsigned).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

if [ "$(uname -s)" != "Darwin" ]; then
    echo "ERROR: macOS build requires Darwin (this is $(uname -s))." >&2
    echo "Build it on the MacBook; the Linux port lives in ./linux." >&2
    exit 1
fi

if ! command -v xcodebuild >/dev/null 2>&1; then
    echo "ERROR: xcodebuild not found. Install Xcode 16+ and run xcode-select --install." >&2
    exit 1
fi

echo "== macOS $(sw_vers -productVersion) / $(xcodebuild -version | head -n 1) =="
echo "== building unsigned public profile =="

./build.sh unsigned

APP="$REPO_DIR/DerivedData/Build/Products/Debug/FluidVoice Debug.app"
if [ ! -d "$APP" ]; then
    echo "ERROR: build finished but app bundle not found at:" >&2
    echo "  $APP" >&2
    exit 1
fi

echo
echo "Built: $APP"
echo "Size:  $(du -sh "$APP" | cut -f1)"
echo
echo "First launch (clears Gatekeeper quarantine):"
echo "  xattr -dr com.apple.quarantine \"$APP\""
echo "  open \"$APP\""
