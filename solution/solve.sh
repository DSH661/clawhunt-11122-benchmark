#!/usr/bin/env bash
# Copy the reference implementation into a target workspace directory.
# Usage: bash solution/solve.sh [TARGET_DIR]   (default: ./workspace)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REF="$HERE/reference"
TARGET="${1:-./workspace}"

mkdir -p "$TARGET"
rm -rf "$TARGET"/index.html "$TARGET"/css "$TARGET"/js "$TARGET"/tests "$TARGET"/README.md
cp -R "$REF"/. "$TARGET"/

echo "reference solution copied to: $TARGET"
echo "serve it with: python -m http.server 8000 --directory \"$TARGET\""
