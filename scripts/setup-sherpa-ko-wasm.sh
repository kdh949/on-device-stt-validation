#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK_DIR="${SHERPA_WORK_DIR:-"$ROOT_DIR/.sherpa-build"}"
OUTPUT_DIR="${SHERPA_OUTPUT_DIR:-"$ROOT_DIR/public/sherpa-ko-wasm"}"
MODEL_PRECISION="${SHERPA_MODEL_PRECISION:-fp32}"
SKIP_UPDATES="${SHERPA_SKIP_UPDATES:-0}"

EMSDK_DIR="$WORK_DIR/emsdk"
SHERPA_DIR="$WORK_DIR/sherpa-onnx"
ASSETS_DIR="$SHERPA_DIR/wasm/asr/assets"
PYTHON_TOOLS_DIR="$WORK_DIR/python-tools"

MODEL_NAME="sherpa-onnx-streaming-zipformer-korean-2024-06-16"
MODEL_ARCHIVE="$MODEL_NAME.tar.bz2"
MODEL_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$MODEL_ARCHIVE"
MODEL_DIR="$ASSETS_DIR/$MODEL_NAME"

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

download_file() {
  local url="$1"
  local output="$2"

  if command -v wget >/dev/null 2>&1; then
    wget -O "$output" "$url"
  elif command -v curl >/dev/null 2>&1; then
    curl -L -o "$output" "$url"
  else
    echo "Missing required command: wget or curl" >&2
    exit 1
  fi
}

select_model_files() {
  case "$MODEL_PRECISION" in
    fp32)
      MODEL_ENCODER="encoder-epoch-99-avg-1.onnx"
      MODEL_DECODER="decoder-epoch-99-avg-1.onnx"
      MODEL_JOINER="joiner-epoch-99-avg-1.onnx"
      ;;
    int8)
      MODEL_ENCODER="encoder-epoch-99-avg-1.int8.onnx"
      MODEL_DECODER="decoder-epoch-99-avg-1.onnx"
      MODEL_JOINER="joiner-epoch-99-avg-1.int8.onnx"
      ;;
    *)
      echo "Unsupported SHERPA_MODEL_PRECISION: $MODEL_PRECISION" >&2
      echo "Expected one of: fp32, int8" >&2
      exit 1
      ;;
  esac
}

require_command git
require_command tar
require_command python3

ensure_cmake() {
  if command -v cmake >/dev/null 2>&1; then
    return
  fi

  if [ -x "$PYTHON_TOOLS_DIR/bin/cmake" ]; then
    export PATH="$PYTHON_TOOLS_DIR/bin:$PATH"
    return
  fi

  echo "cmake is not installed. Installing cmake into $PYTHON_TOOLS_DIR"
  python3 -m venv "$PYTHON_TOOLS_DIR"
  "$PYTHON_TOOLS_DIR/bin/python" -m pip install --upgrade pip
  "$PYTHON_TOOLS_DIR/bin/python" -m pip install cmake
  export PATH="$PYTHON_TOOLS_DIR/bin:$PATH"
}

mkdir -p "$WORK_DIR"

if [ ! -d "$EMSDK_DIR/.git" ]; then
  git clone https://github.com/emscripten-core/emsdk.git "$EMSDK_DIR"
elif [ "$SKIP_UPDATES" != "1" ]; then
  git -C "$EMSDK_DIR" pull --ff-only
fi

"$EMSDK_DIR/emsdk" install latest
"$EMSDK_DIR/emsdk" activate latest
# shellcheck disable=SC1091
source "$EMSDK_DIR/emsdk_env.sh"
ensure_cmake

if [ ! -d "$SHERPA_DIR/.git" ]; then
  git clone https://github.com/k2-fsa/sherpa-onnx "$SHERPA_DIR"
elif [ "$SKIP_UPDATES" != "1" ]; then
  git -C "$SHERPA_DIR" pull --ff-only
fi

mkdir -p "$ASSETS_DIR"
cd "$ASSETS_DIR"

if [ ! -d "$MODEL_DIR" ]; then
  download_file "$MODEL_URL" "$MODEL_ARCHIVE"
  tar xvf "$MODEL_ARCHIVE"
  rm -f "$MODEL_ARCHIVE"
fi

select_model_files

rm -f encoder.onnx decoder.onnx joiner.onnx tokens.txt
cp "$MODEL_DIR/$MODEL_ENCODER" encoder.onnx
cp "$MODEL_DIR/$MODEL_DECODER" decoder.onnx
cp "$MODEL_DIR/$MODEL_JOINER" joiner.onnx
cp "$MODEL_DIR/tokens.txt" tokens.txt

echo "Using $MODEL_PRECISION Korean model files:"
echo "  encoder: $MODEL_ENCODER"
echo "  decoder: $MODEL_DECODER"
echo "  joiner:  $MODEL_JOINER"

cd "$SHERPA_DIR"
./build-wasm-simd-asr.sh

rm -rf "$OUTPUT_DIR"
mkdir -p "$OUTPUT_DIR"
touch "$OUTPUT_DIR/.gitkeep"
cp -R "$SHERPA_DIR/build-wasm-simd-asr/install/bin/wasm/asr/." "$OUTPUT_DIR/"
python3 "$ROOT_DIR/scripts/patch_sherpa_app_asr.py" "$OUTPUT_DIR/app-asr.js"

cat >"$OUTPUT_DIR/MODEL.txt" <<EOF
Model: $MODEL_NAME
Source: $MODEL_URL
Language: Korean
Precision: $MODEL_PRECISION
Encoder: $MODEL_ENCODER
Decoder: $MODEL_DECODER
Joiner: $MODEL_JOINER
Runtime: sherpa-onnx WebAssembly ASR
EOF

echo
echo "sherpa-onnx Korean WASM demo is ready:"
echo "$OUTPUT_DIR"
echo
echo "Run:"
echo "  npm run start"
