#!/usr/bin/env python3
"""Patch the generated sherpa-onnx VAD+ASR browser demo for Korean ASR."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "Codex patch: Korean VAD-ASR hybrid realtime tuning v2"

STATE_BLOCK = """let vad = null;
let buffer = null;
let recognizer = null;
let printed = false;

"""

PATCHED_STATE_BLOCK = """let vad = null;
let buffer = null;
let recognizer = null;
let onlineRecognizer = null;
let onlineStream = null;
let printed = false;
let decodeQueue = [];
let isDecodeQueueRunning = false;
let decodeCount = 0;
let totalDecodeMs = 0;
let lastPartialText = '';
let lastPartialRenderAt = 0;

const tailPaddingSamples = Math.round(0.35 * expectedSampleRate);
const minDecodeSamples = Math.round(0.45 * expectedSampleRate);
const maxDecodeQueue = 8;

// Codex patch: Korean VAD-ASR hybrid realtime tuning v2.
function getWorkerThreadCount() {
  const hardwareConcurrency = navigator.hardwareConcurrency || 2;
  return Math.max(1, Math.min(4, hardwareConcurrency - 1));
}

function renderResults() {
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;
}

function createKoreanVad(Module) {
  return createVad(Module, {
    sileroVad: {
      model: './silero_vad.onnx',
      threshold: 0.42,
      minSilenceDuration: 0.75,
      minSpeechDuration: 0.18,
      maxSpeechDuration: 25,
      windowSize: 512,
    },
    tenVad: {
      model: '',
      threshold: 0.50,
      minSilenceDuration: 0.50,
      minSpeechDuration: 0.25,
      maxSpeechDuration: 20,
      windowSize: 256,
    },
    sampleRate: expectedSampleRate,
    numThreads: 1,
    provider: 'cpu',
    debug: 0,
    bufferSizeInSeconds: 45,
  });
}

function createKoreanOnlineRecognizer(Module) {
  return createOnlineRecognizer(Module, {
    featConfig: {
      sampleRate: expectedSampleRate,
      featureDim: 80,
    },
    modelConfig: {
      transducer: {
        encoder: './streaming-encoder.onnx',
        decoder: './streaming-decoder.onnx',
        joiner: './streaming-joiner.onnx',
      },
      tokens: './streaming-tokens.txt',
      numThreads: 1,
      provider: 'cpu',
      debug: 0,
      modelType: 'transducer',
      modelingUnit: 'cjkchar',
      bpeVocab: '',
    },
    decodingMethod: 'greedy_search',
    maxActivePaths: 4,
    enableEndpoint: 0,
    rule1MinTrailingSilence: 2.4,
    rule2MinTrailingSilence: 1.2,
    rule3MinUtteranceLength: 20,
    hotwordsFile: '',
    hotwordsScore: 1.5,
    ctcFstDecoderConfig: {
      graph: '',
      maxActive: 3000,
    },
    ruleFsts: '',
    ruleFars: '',
  });
}

function resetOnlineStream() {
  lastPartialText = '';
  if (onlineRecognizer && onlineStream) {
    onlineRecognizer.reset(onlineStream);
  }
}

function acceptOnlineSamples(samples) {
  if (!onlineRecognizer || !onlineStream) {
    return;
  }

  onlineStream.acceptWaveform(expectedSampleRate, samples);

  let decoded = false;
  let decodeLoops = 0;
  while (onlineRecognizer.isReady(onlineStream) && decodeLoops < 6) {
    onlineRecognizer.decode(onlineStream);
    decoded = true;
    decodeLoops += 1;
  }

  const now = performance.now();
  if (!decoded || now - lastPartialRenderAt < 80) {
    return;
  }

  const result = onlineRecognizer.getResult(onlineStream);
  const text = result.text || '';
  if (text !== '' && text !== lastPartialText) {
    lastPartialText = text;
    lastResult = `실시간: ${text}`;
    renderResults();
  }
  lastPartialRenderAt = now;
}

function copySegmentSamples(segment) {
  const source = segment.samples;
  const targetLength = Math.max(source.length + tailPaddingSamples, minDecodeSamples);
  const samples = new Float32Array(targetLength);
  samples.set(source);
  return samples;
}

function enqueueSegmentForDecode(segment) {
  if (!recognizer) {
    return;
  }

  if (decodeQueue.length >= maxDecodeQueue) {
    decodeQueue.shift();
  }

  resetOnlineStream();
  decodeQueue.push({
    samples: copySegmentSamples(segment),
    queuedAt: performance.now(),
  });
  lastResult = `인식 대기 (${decodeQueue.length})`;
  renderResults();
  scheduleDecodePump();
}

function scheduleDecodePump() {
  if (isDecodeQueueRunning) {
    return;
  }

  isDecodeQueueRunning = true;
  setTimeout(pumpDecodeQueue, 0);
}

function pumpDecodeQueue() {
  const item = decodeQueue.shift();
  if (!item) {
    isDecodeQueueRunning = false;
    if (lastResult.startsWith('인식 대기')) {
      lastResult = '';
      renderResults();
    }
    return;
  }

  const startedAt = performance.now();
  const stream = recognizer.createStream();
  stream.acceptWaveform(expectedSampleRate, item.samples);
  recognizer.decode(stream);
  const recognitionResult = recognizer.getResult(stream);
  stream.free();

  const decodeMs = performance.now() - startedAt;
  decodeCount += 1;
  totalDecodeMs += decodeMs;

  const duration = item.samples.length / expectedSampleRate;
  const text = recognitionResult.text || '';
  let line = `Duration: ${duration.toFixed(3)} seconds`;
  if (text !== '') {
    line += `. Result: ${text}`;
  }
  line += `. Decode: ${decodeMs.toFixed(0)} ms`;

  resultList.push(line);
  renderAudioClip(item.samples, line);
  resetOnlineStream();
  lastResult = decodeQueue.length > 0 ? `인식 대기 (${decodeQueue.length})` : '';
  renderResults();

  setTimeout(pumpDecodeQueue, 0);
}

function renderAudioClip(samples, label) {
  const buf = new Int16Array(samples.length);
  for (let i = 0; i < samples.length; ++i) {
    let s = samples[i];
    if (s >= 1) {
      s = 1;
    } else if (s <= -1) {
      s = -1;
    }

    buf[i] = s * 32767;
  }

  const clipContainer = document.createElement('article');
  const clipLabel = document.createElement('p');
  const audio = document.createElement('audio');
  const deleteButton = document.createElement('button');

  clipContainer.classList.add('clip');
  audio.setAttribute('controls', '');
  deleteButton.textContent = 'Delete';
  deleteButton.className = 'delete';
  clipLabel.textContent = `${new Date().toISOString()}--${label}`;

  clipContainer.appendChild(audio);
  clipContainer.appendChild(clipLabel);
  clipContainer.appendChild(deleteButton);
  soundClips.appendChild(clipContainer);

  audio.controls = true;
  audio.src = window.URL.createObjectURL(toWav(buf));

  deleteButton.onclick = function(e) {
    const evtTgt = e.target;
    evtTgt.parentNode.parentNode.removeChild(evtTgt.parentNode);
  };
}

"""

CLEAR_BLOCK = """clearBtn.onclick = function() {
  resultList = [];
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;  // auto scroll
};

"""

PATCHED_CLEAR_BLOCK = """clearBtn.onclick = function() {
  resultList = [];
  lastResult = '';
  decodeQueue = [];
  resetOnlineStream();
  soundClips.innerHTML = '';
  renderResults();
};

"""

RECOGNIZER_CONFIG_BLOCK = """  let config = {
    modelConfig: {
      debug: 1,
      tokens: './tokens.txt',
    },
  };
"""

PATCHED_RECOGNIZER_CONFIG_BLOCK = """  let config = {
    decodingMethod: 'modified_beam_search',
    maxActivePaths: 8,
    modelConfig: {
      debug: 0,
      tokens: './tokens.txt',
      numThreads: getWorkerThreadCount(),
    },
  };
"""

VAD_INIT_BLOCK = """  vad = createVad(Module);
  console.log('vad is created!', vad);
"""

PATCHED_VAD_INIT_BLOCK = """  vad = createKoreanVad(Module);
  console.log('vad is created!', vad);

  onlineRecognizer = createKoreanOnlineRecognizer(Module);
  onlineStream = onlineRecognizer.createStream();
  console.log('online recognizer is created!', onlineRecognizer);
"""

CONSTRAINTS_BLOCK = """  const constraints = {audio: true};
"""

PATCHED_CONSTRAINTS_BLOCK = """  const constraints = {
    audio: {
      channelCount: 1,
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
    },
  };
"""

DECODE_BLOCK = """        while (!vad.isEmpty()) {
          const segment = vad.front();
          const duration = segment.samples.length / expectedSampleRate;
          let durationStr = `Duration: ${duration.toFixed(3)} seconds`;
          vad.pop();

          // non-streaming asr
          const stream = recognizer.createStream();
          stream.acceptWaveform(expectedSampleRate, segment.samples);
          recognizer.decode(stream);
          let recognitionResult = recognizer.getResult(stream);
          console.log(recognitionResult);
          let text = recognitionResult.text;
          stream.free();
          console.log(text);

          if (text != '') {
            durationStr += `. Result: ${text}`;
          }

          resultList.push(durationStr);

          // now save the segment to a wav file
          let buf = new Int16Array(segment.samples.length);
          for (var i = 0; i < segment.samples.length; ++i) {
            let s = segment.samples[i];
            if (s >= 1)
              s = 1;
            else if (s <= -1)
              s = -1;

            buf[i] = s * 32767;
          }

          let clipName = new Date().toISOString() + '--' + durationStr;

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
          const blob = toWav(buf);

          leftchannel = [];
          const audioURL = window.URL.createObjectURL(blob);
          audio.src = audioURL;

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
        }
"""

PATCHED_DECODE_BLOCK = """        while (!vad.isEmpty()) {
          const segment = vad.front();
          enqueueSegmentForDecode(segment);
          vad.pop();
        }
"""

STOP_BLOCK = """    stopBtn.onclick = function() {
      vad.reset();
      buffer.reset();
      console.log('recorder stopped');
"""

PATCHED_STOP_BLOCK = """    stopBtn.onclick = function() {
      vad.reset();
      buffer.reset();
      decodeQueue = [];
      lastResult = '';
      resetOnlineStream();
      console.log('recorder stopped');
"""

AUDIO_SAMPLES_BLOCK = """      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
      samples = downsampleBuffer(samples, expectedSampleRate);
      buffer.push(samples);
"""

PATCHED_AUDIO_SAMPLES_BLOCK = """      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
      samples = downsampleBuffer(samples, expectedSampleRate);
      acceptOnlineSamples(samples);
      buffer.push(samples);
"""

RENDER_BLOCK = """      textArea.value = getDisplayResult();
      textArea.scrollTop = textArea.scrollHeight;  // auto scroll
"""

PATCHED_RENDER_BLOCK = """      renderResults();
"""


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise ValueError(f"Could not find patch target: {label}")
    return text.replace(old, new, 1)


def patch(path: Path) -> None:
    text = path.read_text()
    if PATCH_MARKER in text:
        print(f"{path}: already patched")
        return

    text = replace_once(text, STATE_BLOCK, PATCHED_STATE_BLOCK, "state block")
    text = replace_once(text, CLEAR_BLOCK, PATCHED_CLEAR_BLOCK, "clear block")
    text = replace_once(
        text,
        RECOGNIZER_CONFIG_BLOCK,
        PATCHED_RECOGNIZER_CONFIG_BLOCK,
        "recognizer config",
    )
    text = replace_once(text, VAD_INIT_BLOCK, PATCHED_VAD_INIT_BLOCK, "vad init")
    text = replace_once(text, CONSTRAINTS_BLOCK, PATCHED_CONSTRAINTS_BLOCK, "constraints")
    text = replace_once(text, AUDIO_SAMPLES_BLOCK, PATCHED_AUDIO_SAMPLES_BLOCK, "audio samples")
    text = replace_once(text, DECODE_BLOCK, PATCHED_DECODE_BLOCK, "decode block")
    text = replace_once(text, STOP_BLOCK, PATCHED_STOP_BLOCK, "stop block")
    text = text.replace(RENDER_BLOCK, PATCHED_RENDER_BLOCK)

    path.write_text(text)
    print(f"{path}: patched")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    patch(args.path)


if __name__ == "__main__":
    main()
