#!/usr/bin/env python3
"""Patch sherpa-onnx VAD+ASR WASM CMake exports for hybrid realtime ASR."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "# Codex patch: export online ASR functions for hybrid realtime"

TARGET_BLOCK = """  # non-streaming ASR
  SherpaOnnxAcceptWaveformOffline
"""

PATCHED_BLOCK = """  # online ASR for realtime partials
  # Codex patch: export online ASR functions for hybrid realtime
  SherpaOnnxCreateOnlineRecognizer
  SherpaOnnxCreateOnlineStream
  SherpaOnnxDecodeOnlineStream
  SherpaOnnxDestroyOnlineRecognizer
  SherpaOnnxDestroyOnlineRecognizerResult
  SherpaOnnxDestroyOnlineStream
  SherpaOnnxDestroyOnlineStreamResultJson
  SherpaOnnxGetOnlineStreamResult
  SherpaOnnxGetOnlineStreamResultAsJson
  SherpaOnnxIsOnlineStreamReady
  SherpaOnnxOnlineStreamAcceptWaveform
  SherpaOnnxOnlineStreamGetOption
  SherpaOnnxOnlineStreamInputFinished
  SherpaOnnxOnlineStreamIsEndpoint
  SherpaOnnxOnlineStreamReset
  SherpaOnnxOnlineStreamSetOption
  SherpaOnnxOfflineStreamGetOption
  SherpaOnnxOfflineStreamSetOption
  # non-streaming ASR
  SherpaOnnxAcceptWaveformOffline
"""


def patch(path: Path) -> None:
    text = path.read_text()
    if PATCH_MARKER in text:
        print(f"{path}: already patched")
        return

    if TARGET_BLOCK not in text:
        raise ValueError("Could not find VAD-ASR exported function block")

    path.write_text(text.replace(TARGET_BLOCK, PATCHED_BLOCK, 1))
    print(f"{path}: patched")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    patch(args.path)


if __name__ == "__main__":
    main()
