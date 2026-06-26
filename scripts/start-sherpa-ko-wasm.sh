#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${SHERPA_OUTPUT_DIR:-"$ROOT_DIR/public/sherpa-ko-wasm"}"
PORT="${PORT:-6006}"
HOST="${HOST:-127.0.0.1}"

if [ ! -f "$OUTPUT_DIR/index.html" ]; then
  echo "Missing $OUTPUT_DIR/index.html" >&2
  echo "Run npm run setup first." >&2
  exit 1
fi

if [ -f "$OUTPUT_DIR/app-asr.js" ]; then
  python3 "$ROOT_DIR/scripts/patch_sherpa_app_asr.py" "$OUTPUT_DIR/app-asr.js"
fi
if [ -f "$OUTPUT_DIR/app-vad-asr.js" ]; then
  python3 "$ROOT_DIR/scripts/patch_sherpa_app_vad_asr.py" "$OUTPUT_DIR/app-vad-asr.js"
fi

echo "Serving sherpa-onnx Korean WASM demo"
echo "URL: http://$HOST:$PORT/"
python3 "$ROOT_DIR/scripts/serve-sherpa-ko-wasm.py" \
  --host "$HOST" \
  --port "$PORT" \
  --directory "$OUTPUT_DIR"
