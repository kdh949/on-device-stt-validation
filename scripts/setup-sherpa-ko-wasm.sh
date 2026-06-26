#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK_DIR="${SHERPA_WORK_DIR:-"$ROOT_DIR/.sherpa-build"}"
OUTPUT_DIR="${SHERPA_OUTPUT_DIR:-"$ROOT_DIR/public/sherpa-ko-wasm"}"
DEMO_MODE="${SHERPA_DEMO_MODE:-vad-asr}"
MODEL_PRECISION="${SHERPA_MODEL_PRECISION:-fp32}"
MODEL_PRECISION_LABEL="$MODEL_PRECISION"
OFFLINE_MODEL_FAMILY="${SHERPA_OFFLINE_MODEL_FAMILY:-zipformer}"
SKIP_UPDATES="${SHERPA_SKIP_UPDATES:-0}"
FORCE_REPACK="${SHERPA_FORCE_REPACK:-1}"

EMSDK_DIR="$WORK_DIR/emsdk"
SHERPA_DIR="$WORK_DIR/sherpa-onnx"
STREAMING_ASSETS_DIR="$SHERPA_DIR/wasm/asr/assets"
VAD_ASR_ASSETS_DIR="$SHERPA_DIR/wasm/vad-asr/assets"
PYTHON_TOOLS_DIR="$WORK_DIR/python-tools"
SILERO_VAD_MODEL="$WORK_DIR/silero_vad.onnx"
SILERO_VAD_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx"

STREAMING_MODEL_NAME="sherpa-onnx-streaming-zipformer-korean-2024-06-16"
STREAMING_MODEL_ARCHIVE="$STREAMING_MODEL_NAME.tar.bz2"
STREAMING_MODEL_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$STREAMING_MODEL_ARCHIVE"
STREAMING_MODEL_DIR="$STREAMING_ASSETS_DIR/$STREAMING_MODEL_NAME"

OFFLINE_MODEL_NAME="sherpa-onnx-zipformer-korean-2024-06-24"
OFFLINE_MODEL_ARCHIVE="$OFFLINE_MODEL_NAME.tar.bz2"
OFFLINE_MODEL_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$OFFLINE_MODEL_ARCHIVE"
OFFLINE_MODEL_DIR="$VAD_ASR_ASSETS_DIR/$OFFLINE_MODEL_NAME"

COHERE_MODEL_NAME="sherpa-onnx-cohere-transcribe-14-lang-int8-2026-04-01"
COHERE_MODEL_ARCHIVE="$COHERE_MODEL_NAME.tar.bz2"
COHERE_MODEL_URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$COHERE_MODEL_ARCHIVE"
COHERE_MODEL_DIR="$VAD_ASR_ASSETS_DIR/$COHERE_MODEL_NAME"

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

prepare_streaming_assets() {
  mkdir -p "$STREAMING_ASSETS_DIR"
  cd "$STREAMING_ASSETS_DIR"

  if [ ! -d "$STREAMING_MODEL_DIR" ]; then
    download_file "$STREAMING_MODEL_URL" "$STREAMING_MODEL_ARCHIVE"
    tar xvf "$STREAMING_MODEL_ARCHIVE"
    rm -f "$STREAMING_MODEL_ARCHIVE"
  fi

  select_model_files

  rm -f encoder.onnx decoder.onnx joiner.onnx tokens.txt
  rm -f bpe.model
  cp "$STREAMING_MODEL_DIR/$MODEL_ENCODER" encoder.onnx
  cp "$STREAMING_MODEL_DIR/$MODEL_DECODER" decoder.onnx
  cp "$STREAMING_MODEL_DIR/$MODEL_JOINER" joiner.onnx
  cp "$STREAMING_MODEL_DIR/tokens.txt" tokens.txt
  cp "$STREAMING_MODEL_DIR/bpe.model" bpe.model

  echo "Using $MODEL_PRECISION streaming Korean model files:"
  echo "  encoder: $MODEL_ENCODER"
  echo "  decoder: $MODEL_DECODER"
  echo "  joiner:  $MODEL_JOINER"
  echo "  tokenizer: bpe.model"

  BUILD_SCRIPT="./build-wasm-simd-asr.sh"
  BUILD_OUTPUT_DIR="$SHERPA_DIR/build-wasm-simd-asr/install/bin/wasm/asr"
  MODEL_NAME="$STREAMING_MODEL_NAME"
  MODEL_URL="$STREAMING_MODEL_URL"
  MODEL_RUNTIME="sherpa-onnx WebAssembly ASR"
}

prepare_vad_asr_assets() {
  mkdir -p "$VAD_ASR_ASSETS_DIR"
  cd "$VAD_ASR_ASSETS_DIR"

  if [ ! -f "$SILERO_VAD_MODEL" ]; then
    download_file "$SILERO_VAD_URL" "$SILERO_VAD_MODEL"
  fi

  mkdir -p "$STREAMING_ASSETS_DIR"
  cd "$STREAMING_ASSETS_DIR"
  if [ ! -d "$STREAMING_MODEL_DIR" ]; then
    download_file "$STREAMING_MODEL_URL" "$STREAMING_MODEL_ARCHIVE"
    tar xvf "$STREAMING_MODEL_ARCHIVE"
    rm -f "$STREAMING_MODEL_ARCHIVE"
  fi

  cd "$VAD_ASR_ASSETS_DIR"

  rm -f transducer-encoder.onnx transducer-decoder.onnx transducer-joiner.onnx tokens.txt bpe.model silero_vad.onnx
  rm -f streaming-encoder.onnx streaming-decoder.onnx streaming-joiner.onnx streaming-tokens.txt streaming-bpe.model
  rm -f encoder.int8.onnx encoder.int8.onnx.data decoder.int8.onnx

  case "$OFFLINE_MODEL_FAMILY" in
    zipformer)
      if [ ! -d "$OFFLINE_MODEL_DIR" ]; then
        download_file "$OFFLINE_MODEL_URL" "$OFFLINE_MODEL_ARCHIVE"
        tar xvf "$OFFLINE_MODEL_ARCHIVE"
        rm -f "$OFFLINE_MODEL_ARCHIVE"
      fi

      select_model_files
      MODEL_PRECISION_LABEL="$MODEL_PRECISION"
      cp "$OFFLINE_MODEL_DIR/$MODEL_ENCODER" transducer-encoder.onnx
      cp "$OFFLINE_MODEL_DIR/$MODEL_DECODER" transducer-decoder.onnx
      cp "$OFFLINE_MODEL_DIR/$MODEL_JOINER" transducer-joiner.onnx
      cp "$OFFLINE_MODEL_DIR/tokens.txt" tokens.txt
      cp "$OFFLINE_MODEL_DIR/bpe.model" bpe.model
      MODEL_NAME="$OFFLINE_MODEL_NAME"
      MODEL_URL="$OFFLINE_MODEL_URL"
      TOKENIZER_MODEL="bpe.model"

      echo "Using $MODEL_PRECISION offline Korean Zipformer files with Silero VAD:"
      echo "  encoder: $MODEL_ENCODER"
      echo "  decoder: $MODEL_DECODER"
      echo "  joiner:  $MODEL_JOINER"
      echo "  tokenizer: bpe.model"
      ;;
    cohere)
      if [ ! -d "$COHERE_MODEL_DIR" ]; then
        download_file "$COHERE_MODEL_URL" "$COHERE_MODEL_ARCHIVE"
        tar xvf "$COHERE_MODEL_ARCHIVE"
        rm -f "$COHERE_MODEL_ARCHIVE"
      fi

      MODEL_PRECISION_LABEL="cohere-int8"
      MODEL_ENCODER="encoder.int8.onnx"
      MODEL_DECODER="decoder.int8.onnx"
      MODEL_JOINER="none"
      cp "$COHERE_MODEL_DIR/encoder.int8.onnx" encoder.int8.onnx
      cp "$COHERE_MODEL_DIR/encoder.int8.onnx.data" encoder.int8.onnx.data
      cp "$COHERE_MODEL_DIR/decoder.int8.onnx" decoder.int8.onnx
      cp "$COHERE_MODEL_DIR/tokens.txt" tokens.txt
      MODEL_NAME="$COHERE_MODEL_NAME"
      MODEL_URL="$COHERE_MODEL_URL"
      TOKENIZER_MODEL="none"

      echo "Using Cohere Transcribe 14-language int8 files with Silero VAD:"
      echo "  encoder: encoder.int8.onnx (+ encoder.int8.onnx.data)"
      echo "  decoder: decoder.int8.onnx"
      echo "  language: set at runtime with ?lang=ko or ?lang=en"
      ;;
    *)
      echo "Unsupported SHERPA_OFFLINE_MODEL_FAMILY: $OFFLINE_MODEL_FAMILY" >&2
      echo "Expected one of: zipformer, cohere" >&2
      exit 1
      ;;
  esac

  cp "$SILERO_VAD_MODEL" silero_vad.onnx
  cp "$STREAMING_MODEL_DIR/encoder-epoch-99-avg-1.int8.onnx" streaming-encoder.onnx
  cp "$STREAMING_MODEL_DIR/decoder-epoch-99-avg-1.onnx" streaming-decoder.onnx
  cp "$STREAMING_MODEL_DIR/joiner-epoch-99-avg-1.int8.onnx" streaming-joiner.onnx
  cp "$STREAMING_MODEL_DIR/tokens.txt" streaming-tokens.txt
  cp "$STREAMING_MODEL_DIR/bpe.model" streaming-bpe.model

  echo "Using int8 streaming Korean model files for realtime partials"
  echo "  tokenizer: streaming-bpe.model"

  BUILD_SCRIPT="./build-wasm-simd-vad-asr.sh"
  BUILD_OUTPUT_DIR="$SHERPA_DIR/build-wasm-simd-vad-asr/install/bin/wasm/vad-asr"
  PARTIAL_MODEL_NAME="$STREAMING_MODEL_NAME"
  PARTIAL_TOKENIZER_MODEL="streaming-bpe.model"
  MODEL_RUNTIME="sherpa-onnx WebAssembly VAD + offline ASR"
}

force_vad_asr_repack() {
  if [ "$FORCE_REPACK" != "1" ]; then
    return
  fi

  rm -f "$SHERPA_DIR/build-wasm-simd-vad-asr/bin/sherpa-onnx-wasm-main-vad-asr.data"
  rm -f "$SHERPA_DIR/build-wasm-simd-vad-asr/bin/sherpa-onnx-wasm-main-vad-asr.js"
  rm -f "$SHERPA_DIR/build-wasm-simd-vad-asr/install/bin/wasm/vad-asr/sherpa-onnx-wasm-main-vad-asr.data"
  rm -f "$SHERPA_DIR/build-wasm-simd-vad-asr/install/bin/wasm/vad-asr/sherpa-onnx-wasm-main-vad-asr.js"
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

case "$DEMO_MODE" in
  streaming)
    prepare_streaming_assets
    ;;
  vad-asr)
    prepare_vad_asr_assets
    ;;
  *)
    echo "Unsupported SHERPA_DEMO_MODE: $DEMO_MODE" >&2
    echo "Expected one of: vad-asr, streaming" >&2
    exit 1
    ;;
esac

cd "$SHERPA_DIR"
if [ "$DEMO_MODE" = "vad-asr" ]; then
  python3 "$ROOT_DIR/scripts/patch_sherpa_vad_asr_cmake.py" "$SHERPA_DIR/wasm/vad-asr/CMakeLists.txt"
  force_vad_asr_repack
fi
"$BUILD_SCRIPT"

rm -rf "$OUTPUT_DIR"
mkdir -p "$OUTPUT_DIR"
touch "$OUTPUT_DIR/.gitkeep"
cp -R "$BUILD_OUTPUT_DIR/." "$OUTPUT_DIR/"
if [ "$DEMO_MODE" = "streaming" ]; then
  python3 "$ROOT_DIR/scripts/patch_sherpa_app_asr.py" "$OUTPUT_DIR/app-asr.js"
elif [ "$DEMO_MODE" = "vad-asr" ]; then
  python3 "$ROOT_DIR/scripts/patch_sherpa_app_vad_asr.py" "$OUTPUT_DIR/app-vad-asr.js"
fi

cat >"$OUTPUT_DIR/MODEL.txt" <<EOF
Model: $MODEL_NAME
Source: $MODEL_URL
Language: Korean
Demo mode: $DEMO_MODE
Precision: $MODEL_PRECISION_LABEL
Encoder: $MODEL_ENCODER
Decoder: $MODEL_DECODER
Joiner: $MODEL_JOINER
Tokenizer: ${TOKENIZER_MODEL:-none}
Runtime: $MODEL_RUNTIME
Realtime partial model: ${PARTIAL_MODEL_NAME:-none}
Realtime partial tokenizer: ${PARTIAL_TOKENIZER_MODEL:-none}
EOF

echo
echo "sherpa-onnx Korean WASM demo is ready:"
echo "$OUTPUT_DIR"
echo
echo "Run:"
echo "  npm run start"
