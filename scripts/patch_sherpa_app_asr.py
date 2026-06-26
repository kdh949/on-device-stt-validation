#!/usr/bin/env python3
"""Patch the generated sherpa-onnx ASR browser demo for repeat recording."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "Codex patch: stable repeated recording after clear v3"
LEGACY_PATCH_MARKERS = [
    "Codex patch: stable repeated recording after clear v2.",
    "Codex patch: stable repeated recording after clear.",
]

CLEAR_OLD = """clearBtn.onclick = function() {
  resultList = [];
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;  // auto scroll
};
"""

CLEAR_NEW = """clearBtn.onclick = function() {
  resetSession();
};
"""

RUNTIME_OLD = """Module.onRuntimeInitialized = function() {
  console.log('inited!');

  startBtn.disabled = false;

  recognizer = createOnlineRecognizer(Module);
  console.log('recognizer is created!', recognizer);
};
"""

RUNTIME_NEW = """Module.onRuntimeInitialized = function() {
  console.log('inited!');

  recognizer = createOnlineRecognizer(Module);
  console.log('recognizer is created!', recognizer);
  startBtn.disabled = false;
};
"""

STATE_OLD = """let recognizer = null;
let recognizer_stream = null;
"""

STATE_NEW = """let recognizer = null;
let recognizer_stream = null;
let isRecording = false;

// Codex patch: stable repeated recording after clear v3.
function renderResult() {
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;  // auto scroll
}

function disconnectAudioGraph() {
  if (recorder != null) {
    try {
      recorder.disconnect();
    } catch (e) {
      console.log('recorder disconnect skipped', e);
    }
  }

  if (mediaStream != null) {
    try {
      mediaStream.disconnect();
    } catch (e) {
      console.log('media stream disconnect skipped', e);
    }
  }
}

function resetRecognizerStream() {
  if (recognizer_stream != null) {
    try {
      recognizer_stream.free();
    } catch (e) {
      console.log('recognizer stream free skipped', e);
    }
  }
  recognizer_stream = null;
}

function flushRecognizerStream() {
  if (recognizer_stream == null || recognizer == null) {
    return;
  }

  try {
    recognizer_stream.inputFinished();
    while (recognizer.isReady(recognizer_stream)) {
      recognizer.decode(recognizer_stream);
    }
    const result = recognizer.getResult(recognizer_stream).text;
    if (result.length > 0 && lastResult != result) {
      lastResult = result;
    }
    flushLastResult();
  } catch (e) {
    console.log('recognizer flush failed', e);
  }
}

function flushLastResult() {
  if (lastResult.length > 0) {
    resultList.push(lastResult);
    lastResult = '';
  }
}

function resetSession() {
  disconnectAudioGraph();
  isRecording = false;
  resetRecognizerStream();
  lastResult = '';
  resultList = [];
  leftchannel = [];
  recordingLength = 0;
  stopBtn.disabled = true;
  startBtn.disabled = !recognizer;
  renderResult();
}
"""

RECORDER_READY_OLD = """    console.log('recorder', recorder);

    recorder.onaudioprocess = function(e) {
"""

RECORDER_READY_NEW = """    console.log('recorder', recorder);
    startBtn.disabled = !recognizer;

    recorder.onaudioprocess = function(e) {
      if (!isRecording || recognizer == null || recognizer_stream == null) {
        return;
      }

"""

STREAM_CREATE_OLD = """      if (recognizer_stream == null) {
        recognizer_stream = recognizer.createStream();
      }

"""

STREAM_CREATE_NEW = ""

ENDPOINT_OLD = """      if (isEndpoint) {
        if (lastResult.length > 0) {
          resultList.push(lastResult);
          lastResult = '';
        }
        recognizer.reset(recognizer_stream);
      }
"""

ENDPOINT_NEW = """      if (isEndpoint) {
        flushLastResult();
        resetRecognizerStream();
        if (isRecording) {
          recognizer_stream = recognizer.createStream();
        }
      }
"""

START_OLD = """    startBtn.onclick = function() {
      mediaStream.connect(recorder);
      recorder.connect(audioCtx.destination);

      console.log('recorder started');

      stopBtn.disabled = false;
      startBtn.disabled = true;
    };
"""

START_NEW = """    startBtn.onclick = async function() {
      if (isRecording || !recognizer || !mediaStream || !recorder) {
        return;
      }

      if (audioCtx && audioCtx.state === 'suspended') {
        await audioCtx.resume();
      }

      disconnectAudioGraph();
      resetRecognizerStream();
      recognizer_stream = recognizer.createStream();
      mediaStream.connect(recorder);
      recorder.connect(audioCtx.destination);

      isRecording = true;
      console.log('recorder started');

      stopBtn.disabled = false;
      startBtn.disabled = true;
    };
"""

STOP_HEAD_OLD = """    stopBtn.onclick = function() {
      console.log('recorder stopped');

      // stopBtn recording
      recorder.disconnect(audioCtx.destination);
      mediaStream.disconnect(recorder);

      startBtn.style.background = '';
      startBtn.style.color = '';
      // mediaRecorder.requestData();

      stopBtn.disabled = true;
      startBtn.disabled = false;
"""

STOP_HEAD_NEW = """    stopBtn.onclick = function() {
      if (!isRecording) {
        return;
      }

      console.log('recorder stopped');

      disconnectAudioGraph();
      isRecording = false;
      flushRecognizerStream();
      resetRecognizerStream();
      renderResult();

      startBtn.style.background = '';
      startBtn.style.color = '';
      // mediaRecorder.requestData();

      stopBtn.disabled = true;
      startBtn.disabled = false;
"""

BUFFER_RESET_OLD = """      leftchannel = [];
      const audioURL = window.URL.createObjectURL(blob);
"""

BUFFER_RESET_NEW = """      leftchannel = [];
      recordingLength = 0;
      const audioURL = window.URL.createObjectURL(blob);
"""


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument("app_asr", type=Path)
    return parser.parse_args()


def replace_once(text: str, old: str, new: str) -> str:
    """Replace a required generated-code snippet exactly once."""
    if old not in text:
        raise RuntimeError(f"Expected generated snippet was not found:\n{old}")
    return text.replace(old, new, 1)


def replace_if_present(text: str, old: str, new: str) -> str:
    """Replace a generated-code snippet when it exists."""
    if old not in text:
        return text
    return text.replace(old, new, 1)


def patch_app_asr(path: Path) -> bool:
    """Patch app-asr.js and return whether the file changed."""
    text = path.read_text(encoding="utf-8")
    if PATCH_MARKER in text:
        return False

    legacy_marker = next(
        (marker for marker in LEGACY_PATCH_MARKERS if marker in text),
        None,
    )
    if legacy_marker is not None:
        text = replace_once(text, legacy_marker, f"{PATCH_MARKER}.")
        text = replace_once(
            text,
            """function resetRecognizerStream() {
  if (recognizer_stream != null && recognizer != null) {
    try {
      recognizer.reset(recognizer_stream);
    } catch (e) {
      console.log('recognizer reset failed', e);
    }
  }
  recognizer_stream = null;
}

""",
            """function resetRecognizerStream() {
  if (recognizer_stream != null) {
    try {
      recognizer_stream.free();
    } catch (e) {
      console.log('recognizer stream free skipped', e);
    }
  }
  recognizer_stream = null;
}

function flushRecognizerStream() {
  if (recognizer_stream == null || recognizer == null) {
    return;
  }

  try {
    recognizer_stream.inputFinished();
    while (recognizer.isReady(recognizer_stream)) {
      recognizer.decode(recognizer_stream);
    }
    const result = recognizer.getResult(recognizer_stream).text;
    if (result.length > 0 && lastResult != result) {
      lastResult = result;
    }
    flushLastResult();
  } catch (e) {
    console.log('recognizer flush failed', e);
  }
}

""",
        )
        text = replace_if_present(
            text,
            "  startBtn.disabled = !(recorder && mediaStream);\n};",
            "  startBtn.disabled = false;\n};",
        )
        text = replace_if_present(
            text,
            "  startBtn.disabled = !(recognizer && recorder && mediaStream);\n"
            "  renderResult();",
            "  startBtn.disabled = !recognizer;\n  renderResult();",
        )
        text = replace_once(
            text,
            """    recorder.onaudioprocess = function(e) {
      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
""",
            """    recorder.onaudioprocess = function(e) {
      if (!isRecording || recognizer == null || recognizer_stream == null) {
        return;
      }

      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
""",
        )
        text = replace_once(text, STREAM_CREATE_OLD, STREAM_CREATE_NEW)
        text = replace_once(text, ENDPOINT_OLD, ENDPOINT_NEW)
        text = replace_once(
            text,
            """      disconnectAudioGraph();
      if (recognizer_stream == null) {
        recognizer_stream = recognizer.createStream();
      }
      mediaStream.connect(recorder);
""",
            """      disconnectAudioGraph();
      resetRecognizerStream();
      recognizer_stream = recognizer.createStream();
      mediaStream.connect(recorder);
""",
        )
        text = replace_once(
            text,
            """      disconnectAudioGraph();
      isRecording = false;
      flushLastResult();
      resetRecognizerStream();
      renderResult();
""",
            """      disconnectAudioGraph();
      isRecording = false;
      flushRecognizerStream();
      resetRecognizerStream();
      renderResult();
""",
        )
        path.write_text(text, encoding="utf-8")
        return True

    replacements = [
        (CLEAR_OLD, CLEAR_NEW),
        (RUNTIME_OLD, RUNTIME_NEW),
        (STATE_OLD, STATE_NEW),
        (RECORDER_READY_OLD, RECORDER_READY_NEW),
        (STREAM_CREATE_OLD, STREAM_CREATE_NEW),
        (ENDPOINT_OLD, ENDPOINT_NEW),
        (START_OLD, START_NEW),
        (STOP_HEAD_OLD, STOP_HEAD_NEW),
        (BUFFER_RESET_OLD, BUFFER_RESET_NEW),
    ]
    for old, new in replacements:
        text = replace_once(text, old, new)

    path.write_text(text, encoding="utf-8")
    return True


def main() -> None:
    """Apply the generated app patch."""
    args = parse_args()
    changed = patch_app_asr(args.app_asr)
    status = "patched" if changed else "already patched"
    print(f"{args.app_asr}: {status}")


if __name__ == "__main__":
    main()
