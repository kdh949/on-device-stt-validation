#!/usr/bin/env python3
"""Patch the generated sherpa-onnx ASR browser demo for repeat recording."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "Codex patch: stable repeated recording after clear v4"

CLEAR_BLOCK = """clearBtn.onclick = function() {
  resetSession();
};

"""

RUNTIME_BLOCK = """Module.onRuntimeInitialized = function() {
  console.log('inited!');

  recognizer = createOnlineRecognizer(Module);
  console.log('recognizer is created!', recognizer);
  startBtn.disabled = !(mediaStream && recorder);
};

"""

STATE_BLOCK = """let recognizer = null;
let recognizer_stream = null;
let isRecording = false;
let isAudioGraphConnected = false;

// Codex patch: stable repeated recording after clear v4.
function renderResult() {
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;  // auto scroll
}

function ensureRecognizerStream() {
  if (recognizer_stream == null && recognizer != null) {
    recognizer_stream = recognizer.createStream();
  }
  return recognizer_stream != null;
}

function resetRecognizerStream() {
  if (recognizer_stream != null && recognizer != null) {
    try {
      recognizer.reset(recognizer_stream);
    } catch (e) {
      console.log('recognizer reset failed', e);
    }
  }
}

function connectAudioGraph() {
  if (isAudioGraphConnected) {
    return true;
  }

  if (mediaStream == null || recorder == null || audioCtx == null) {
    return false;
  }

  try {
    mediaStream.connect(recorder);
    recorder.connect(audioCtx.destination);
    isAudioGraphConnected = true;
    return true;
  } catch (e) {
    console.log('audio graph connect failed', e);
    isAudioGraphConnected = false;
    return false;
  }
}

function flushLastResult() {
  if (lastResult.length > 0) {
    resultList.push(lastResult);
    lastResult = '';
  }
}

function resetSession() {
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

RECORDER_BLOCK = """    console.log('recorder', recorder);
    startBtn.disabled = !recognizer;

    recorder.onaudioprocess = function(e) {
      if (!isRecording || !ensureRecognizerStream()) {
        return;
      }

      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
      samples = downsampleBuffer(samples, expectedSampleRate);

      recognizer_stream.acceptWaveform(expectedSampleRate, samples);
      while (recognizer.isReady(recognizer_stream)) {
        recognizer.decode(recognizer_stream);
      }

      let isEndpoint = recognizer.isEndpoint(recognizer_stream);

      let result = recognizer.getResult(recognizer_stream).text;

      if (recognizer.config.modelConfig.paraformer.encoder != '') {
        let tailPaddings = new Float32Array(expectedSampleRate);
        recognizer_stream.acceptWaveform(expectedSampleRate, tailPaddings);
        while (recognizer.isReady(recognizer_stream)) {
          recognizer.decode(recognizer_stream);
        }
        result = recognizer.getResult(recognizer_stream).text;
      }

      if (result.length > 0 && lastResult != result) {
        lastResult = result;
      }

      if (isEndpoint) {
        flushLastResult();
        resetRecognizerStream();
      }

      renderResult();

      let buf = new Int16Array(samples.length);
      for (var i = 0; i < samples.length; ++i) {
        let s = samples[i];
        if (s >= 1)
          s = 1;
        else if (s <= -1)
          s = -1;

        samples[i] = s;
        buf[i] = s * 32767;
      }

      leftchannel.push(buf);
      recordingLength += bufferSize;
    };

"""

START_BLOCK = """    startBtn.onclick = async function() {
      if (isRecording || !recognizer || !mediaStream || !recorder) {
        return;
      }

      if (audioCtx && audioCtx.state === 'suspended') {
        await audioCtx.resume();
      }

      if (!connectAudioGraph()) {
        return;
      }

      ensureRecognizerStream();
      resetRecognizerStream();
      lastResult = '';
      leftchannel = [];
      recordingLength = 0;

      isRecording = true;
      console.log('recorder started');

      stopBtn.disabled = false;
      startBtn.disabled = true;
    };

"""

STOP_BLOCK = """    stopBtn.onclick = function() {
      if (!isRecording) {
        return;
      }

      console.log('recorder stopped');

      isRecording = false;
      flushLastResult();
      resetRecognizerStream();
      renderResult();

      startBtn.style.background = '';
      startBtn.style.color = '';
      // mediaRecorder.requestData();

      stopBtn.disabled = true;
      startBtn.disabled = false;

      var clipName = new Date().toISOString();

      const clipContainer = document.createElement('article');
      const clipLabel = document.createElement('p');
      const audio = document.createElement('audio');
      const deleteButton = document.createElement('button');
      clipContainer.classList.add('clip');
      audio.setAttribute('controls', '');
      deleteButton.textContent = 'Delete';
      deleteButton.className = 'delete';

      clipLabel.textContent = clipName;

      clipContainer.appendChild(audio);

      clipContainer.appendChild(clipLabel);
      clipContainer.appendChild(deleteButton);
      soundClips.appendChild(clipContainer);

      audio.controls = true;
      let samples = flatten(leftchannel);
      const blob = toWav(samples);

      leftchannel = [];
      recordingLength = 0;
      const audioURL = window.URL.createObjectURL(blob);
      audio.src = audioURL;
      console.log('recorder stopped');

      deleteButton.onclick = function(e) {
        let evtTgt = e.target;
        evtTgt.parentNode.parentNode.removeChild(evtTgt.parentNode);
      };

      clipLabel.onclick = function() {
        const existingName = clipLabel.textContent;
        const newClipName = prompt('Enter a new name for your sound clip?');
        if (newClipName === null) {
          clipLabel.textContent = existingName;
        } else {
          clipLabel.textContent = newClipName;
        }
      };
    };

"""


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument("app_asr", type=Path)
    return parser.parse_args()


def replace_between(text: str, start: str, end: str, replacement: str) -> str:
    """Replace text from start marker up to, but not including, end marker."""
    start_index = text.find(start)
    if start_index == -1:
        raise RuntimeError(f"Start marker was not found:\n{start}")

    end_index = text.find(end, start_index)
    if end_index == -1:
        raise RuntimeError(f"End marker was not found:\n{end}")

    return text[:start_index] + replacement + text[end_index:]


def patch_app_asr(path: Path) -> bool:
    """Patch app-asr.js and return whether the file changed."""
    text = path.read_text(encoding="utf-8")
    if PATCH_MARKER in text:
        return False

    text = replace_between(
        text,
        "clearBtn.onclick = function() {",
        "function getDisplayResult() {",
        CLEAR_BLOCK,
    )
    text = replace_between(
        text,
        "Module.onRuntimeInitialized = function() {",
        "let audioCtx;",
        RUNTIME_BLOCK,
    )
    text = replace_between(
        text,
        "let recognizer = null;\nlet recognizer_stream = null;",
        "if (navigator.mediaDevices.getUserMedia) {",
        STATE_BLOCK,
    )
    text = replace_between(
        text,
        "    console.log('recorder', recorder);",
        "    startBtn.onclick",
        RECORDER_BLOCK,
    )
    text = replace_between(
        text,
        "    startBtn.onclick",
        "    stopBtn.onclick",
        START_BLOCK,
    )
    text = replace_between(
        text,
        "    stopBtn.onclick",
        "  };\n\n  let onError",
        STOP_BLOCK,
    )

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
