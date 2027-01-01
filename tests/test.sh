#!/usr/bin/env bash
# Run the official verifier for #11122 against a target directory.
# Usage: bash tests/test.sh [TARGET_DIR] [OUT_JSON]   (defaults: solution/reference, verifier/report.json)
# Set PYTHON_BIN to a Python 3.12+ interpreter with playwright + pillow installed.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
TARGET="${1:-$ROOT/solution/reference}"
OUT="${2:-$ROOT/verifier/report.json}"
PY="${PYTHON_BIN:-python}"

"$PY" -X utf8 "$ROOT/verifier/run_verifier.py" --target "$TARGET" --out "$OUT"
