#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK_DIR="${SHERPA_WORK_DIR:-"$ROOT_DIR/.sherpa-build"}"
OUTPUT_DIR="${SHERPA_OUTPUT_DIR:-"$ROOT_DIR/public/sherpa-ko-wasm"}"

rm -rf "$WORK_DIR"
find "$OUTPUT_DIR" -mindepth 1 ! -name ".gitkeep" -exec rm -rf {} +

echo "Removed generated sherpa-onnx build files."
