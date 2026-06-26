#!/usr/bin/env python3
"""Patch the generated sherpa-onnx VAD+ASR browser demo for Korean ASR."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "Codex patch: Korean VAD-ASR transcript candidate selection v14"

DISPLAY_BLOCK = """function getDisplayResult() {
  let i = 0;
  let ans = '';
  for (let s in resultList) {
    if (resultList[s] == '') {
      continue;
    }

    if (resultList[s] == 'Speech detected') {
      ans += '' + i + ': ' + resultList[s];
      i += 1;
    } else {
      ans += ', ' + resultList[s] + '\\n';
    }
  }

  if (lastResult.length > 0) {
    ans += '' + i + ': ' + lastResult + '\\n';
  }
  return ans;
}

"""

PATCHED_DISPLAY_BLOCK = """function getDisplayResult() {
  let i = 0;
  let ans = '';
  for (const item of resultList) {
    const text = (item || '').trim();
    if (text == '') {
      continue;
    }

    ans += '' + i + ': ' + text + '\\n';
    i += 1;
  }

  if (livePartialText.length > 0) {
    if (ans.length > 0 && !ans.endsWith('\\n')) {
      ans += '\\n';
    }
    ans += '' + i + ': 실시간: ' + livePartialText + '\\n';
    i += 1;
  }

  if (lastResult.length > 0) {
    if (ans.length > 0 && !ans.endsWith('\\n')) {
      ans += '\\n';
    }
    ans += '' + i + ': ' + lastResult + '\\n';
  }
  return ans;
}

"""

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
let livePartialText = '';
let livePartialUpdatedAt = 0;
let partialDecodeCount = 0;
let partialEmptyCount = 0;
let liveSpeechChunks = [];
let liveSpeechSampleCount = 0;
let liveOfflineDecodeRunning = false;
let liveOfflineDecodePending = false;
let liveOfflineDecodeCount = 0;
let liveOfflineEmptyCount = 0;
let lastLiveOfflineDecodeAt = 0;
let liveSpeechGeneration = 0;
let liveSpeechClearAfterDecode = false;
let preSpeechChunks = [];
let preSpeechSampleCount = 0;
let liveInputActive = false;
let liveInputSilenceFrames = 0;
let liveInputFrameCount = 0;
let liveInputSpeechFrameCount = 0;
let recorderState = 'initializing';
let recognizerState = 'initializing';
let offlineDecoderMode = 'initializing';
let audioProcessFrameCount = 0;
let mediaTrackState = 'not requested';
let runtimeReady = false;
let microphoneReady = false;
let layerStatusElement = null;
let lastLayerStatusRenderAt = 0;
let droppedDecodeSegments = 0;
let lowConfidenceRedecodeCount = 0;
let emptyFinalCount = 0;
let finalSegmentCount = 0;
let vadResetCount = 0;
let decodeErrorCount = 0;
let audioPreprocessStats = {
  noiseFloorRms: 0.006,
  inputRms: 0,
  outputRms: 0,
  inputPeak: 0,
  outputPeak: 0,
  peak: 0,
  gain: 1,
};

const leftPaddingSamples = Math.round(0.35 * expectedSampleRate);
const tailPaddingSamples = Math.round(0.90 * expectedSampleRate);
const minDecodeSamples = Math.round(1.20 * expectedSampleRate);
const redecodePaddingSamples = Math.round(0.60 * expectedSampleRate);
const maxDecodeQueue = 10;
const partialRenderIntervalMs = 70;
const partialDecodeLoopsPerChunk = 10;
const minLiveOfflinePartialSamples = Math.round(0.90 * expectedSampleRate);
const liveOfflinePartialIntervalMs = 650;
const liveOfflinePartialMaxSamples = Math.round(7.0 * expectedSampleRate);
const livePartialRightPaddingSamples = Math.round(0.50 * expectedSampleRate);
const liveInputMinRms = 0.004;
const liveInputMinPeak = 0.025;
const liveInputSilenceHoldFrames = 12;

const preSpeechMaxSamples = Math.round(0.80 * expectedSampleRate);
const finalLiveMinExtraSamples = Math.round(0.20 * expectedSampleRate);

// Codex patch: Korean VAD-ASR transcript candidate selection v14.
function getWorkerThreadCount() {
  const hardwareConcurrency = navigator.hardwareConcurrency || 2;
  return Math.max(1, Math.min(4, hardwareConcurrency - 1));
}

function updateStartAvailability() {
  if (recorderState.startsWith('recording')) {
    startBtn.disabled = true;
    stopBtn.disabled = false;
    return;
  }
  startBtn.disabled = !(runtimeReady && microphoneReady);
  stopBtn.disabled = true;
}

function renderResults() {
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;
  renderLayerStatus(false);
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function rmsToDb(rms) {
  return 20 * Math.log10(Math.max(rms, 0.00001));
}

function measureAudio(samples) {
  if (samples.length === 0) {
    return {mean: 0, rms: 0, peak: 0};
  }

  let sum = 0;
  let peak = 0;
  for (let i = 0; i < samples.length; ++i) {
    const sample = samples[i];
    sum += sample;
    peak = Math.max(peak, Math.abs(sample));
  }

  const mean = sum / samples.length;
  let centeredSum = 0;
  for (let i = 0; i < samples.length; ++i) {
    const centered = samples[i] - mean;
    centeredSum += centered * centered;
  }

  return {
    mean,
    rms: Math.sqrt(centeredSum / samples.length),
    peak,
  };
}

function preprocessSamples(input) {
  const stats = measureAudio(input);
  const currentNoiseFloor = audioPreprocessStats.noiseFloorRms;
  const isLikelySilence =
      stats.rms < Math.max(0.0025, currentNoiseFloor * 1.35);

  if (isLikelySilence) {
    audioPreprocessStats.noiseFloorRms =
        0.96 * currentNoiseFloor + 0.04 * Math.max(stats.rms, 0.001);
  } else {
    audioPreprocessStats.noiseFloorRms =
        0.995 * currentNoiseFloor + 0.005 * Math.min(stats.rms, 0.03);
  }

  let gain = isLikelySilence ? 1.0 : clamp(0.035 / Math.max(stats.rms, 0.006), 1.0, 1.8);
  if (stats.peak > 0 && stats.peak * gain > 0.98) {
    gain = Math.max(0.75, 0.98 / stats.peak);
  }

  const output = new Float32Array(input.length);
  let outputPeak = 0;
  let outputSum = 0;
  for (let i = 0; i < input.length; ++i) {
    let sample = (input[i] - stats.mean) * gain;
    sample = clamp(sample, -0.98, 0.98);
    output[i] = sample;
    outputPeak = Math.max(outputPeak, Math.abs(sample));
    outputSum += sample * sample;
  }

  audioPreprocessStats.inputRms = stats.rms;
  audioPreprocessStats.outputRms =
      output.length === 0 ? 0 : Math.sqrt(outputSum / output.length);
  audioPreprocessStats.inputPeak = stats.peak;
  audioPreprocessStats.outputPeak = outputPeak;
  audioPreprocessStats.peak = outputPeak;
  audioPreprocessStats.gain = gain;
  return output;
}

function ensureLayerStatusElement() {
  if (layerStatusElement != null) {
    return layerStatusElement;
  }

  layerStatusElement = document.createElement('div');
  layerStatusElement.id = 'accuracyLayerStatus';
  layerStatusElement.style.cssText =
      'margin: 0.6rem 0 0; padding: 0.65rem 0.75rem; border: 1px solid #dee2e6; ' +
      'border-radius: 8px; background: #f8f9fa; color: #495057; text-align: left; ' +
      'font-size: 0.88rem; line-height: 1.45;';

  const host = textArea.parentNode;
  if (host) {
    host.appendChild(layerStatusElement);
  }
  return layerStatusElement;
}

function renderLayerStatus(force, detail = '') {
  const now = performance.now();
  if (!force && now - lastLayerStatusRenderAt < 180) {
    return;
  }

  const element = ensureLayerStatusElement();
  if (!element) {
    return;
  }

  const avgDecodeMs = decodeCount === 0 ? 0 : totalDecodeMs / decodeCount;
  const inputDb = rmsToDb(audioPreprocessStats.inputRms);
  const outputDb = rmsToDb(audioPreprocessStats.outputRms);
  const peakDb = rmsToDb(audioPreprocessStats.inputPeak);
  const noiseDb = rmsToDb(audioPreprocessStats.noiseFloorRms);
  const preSpeechSeconds = preSpeechSampleCount / expectedSampleRate;
  const liveSpeechSeconds = liveSpeechSampleCount / expectedSampleRate;
  const stateText = detail.length > 0 ? `${detail} · ` : '';
  element.textContent =
      `${stateText}lang ${getRecognitionLanguage()} · 전처리 ${inputDb.toFixed(0)}→${outputDb.toFixed(0)} dB ` +
      `(peak ${peakDb.toFixed(0)} dB, noise ${noiseDb.toFixed(0)} dB, gain ${audioPreprocessStats.gain.toFixed(2)}x), ` +
      `recognizer ${recognizerState}, decoder ${offlineDecoderMode}, ` +
      `queue ${decodeQueue.length}, final ${decodeCount}, ` +
      `avg decode ${avgDecodeMs.toFixed(0)} ms, retry ${lowConfidenceRedecodeCount}, ` +
      `empty ${emptyFinalCount}, stream ${partialDecodeCount}/${partialEmptyCount}, ` +
      `live ${liveOfflineDecodeCount}/${liveOfflineEmptyCount}, ` +
      `segments ${finalSegmentCount}, resets ${vadResetCount}, errors ${decodeErrorCount}, ` +
      `input ${liveInputSpeechFrameCount}/${liveInputFrameCount}, ` +
      `speechbuf pre ${preSpeechSeconds.toFixed(1)}s/live ${liveSpeechSeconds.toFixed(1)}s, ` +
      `rec ${recorderState}, audioFrames ${audioProcessFrameCount}, track ${mediaTrackState}, ` +
      `dropped ${droppedDecodeSegments}`;
  lastLayerStatusRenderAt = now;
}

function normalizeKoreanTranscript(text) {
  return (text || '')
      .replace(/\\s+/g, ' ')
      .replace(/\\s+([,.?!:;])/g, '$1')
      .trim();
}

function getRecognitionLanguage() {
  const params = new URLSearchParams(window.location.search);
  const queryLanguage = params.get('lang');
  const storedLanguage = localStorage.getItem('sherpa-ko-language');
  const language = queryLanguage || storedLanguage || 'ko';
  const supportedLanguages =
      new Set(['ar', 'de', 'el', 'en', 'es', 'fr', 'it', 'ja', 'ko', 'nl', 'pl', 'pt', 'vi', 'zh']);
  return supportedLanguages.has(language) ? language : 'ko';
}

window.setSherpaRecognitionLanguage = function(language) {
  localStorage.setItem('sherpa-ko-language', language);
  console.info(`sherpa recognition language set to ${language}. Reload the page.`);
};

function getCompactText(text) {
  return normalizeKoreanTranscript(text).replace(/\\s/g, '');
}

function isDecodeStatusText(text) {
  return text.startsWith('final 디코딩') ||
      text.startsWith('보정 재시도') ||
      text.startsWith('인식 대기');
}

function padSamples(samples, leftSamples, rightSamples) {
  const targetLength =
      Math.max(samples.length + leftSamples + rightSamples, minDecodeSamples);
  const output = new Float32Array(targetLength);
  output.set(samples, leftSamples);
  return output;
}

function scoreTranscriptCandidate(text, durationSeconds) {
  const normalized = normalizeKoreanTranscript(text);
  const compact = getCompactText(normalized);
  if (compact.length === 0) {
    return 0;
  }

  const hangulCount = (compact.match(/[가-힣]/g) || []).length;
  const alphaCount = (compact.match(/[A-Za-z]/g) || []).length;
  const charsPerSecond = compact.length / Math.max(durationSeconds, 0.1);
  let score = compact.length + hangulCount * 1.2 + alphaCount * 0.4;
  if (durationSeconds > 2.0 && compact.length <= 2) {
    score -= 8;
  }
  if (durationSeconds > 3.0 && compact.length < 4) {
    score -= 6;
  }
  if (durationSeconds > 4.0 && compact.length < 6) {
    score -= 4;
  }
  if (durationSeconds > 2.5 && charsPerSecond < 0.8) {
    score -= 6;
  }
  if (durationSeconds > 3.0 && charsPerSecond < 0.45) {
    score -= 8;
  }
  if (/([가-힣A-Za-z])\\1{4,}/.test(compact)) {
    score -= 8;
  }
  if (charsPerSecond > 18) {
    score -= 5;
  }
  return score;
}

function isLowConfidenceResult(text, durationSeconds) {
  const compact = getCompactText(text);
  if (durationSeconds > 0.7 && compact.length <= 1) {
    return true;
  }
  if (durationSeconds > 1.2 && compact.length < 3) {
    return true;
  }
  if (/([가-힣A-Za-z])\\1{4,}/.test(compact)) {
    return true;
  }
  const charsPerSecond = compact.length / Math.max(durationSeconds, 0.1);
  return charsPerSecond > 18;
}

function decodeOfflineSamples(samples) {
  const startedAt = performance.now();
  const stream = recognizer.createStream();
  stream.acceptWaveform(expectedSampleRate, samples);
  recognizer.decode(stream);
  const recognitionResult = recognizer.getResult(stream);
  if (typeof stream.free === 'function') {
    stream.free();
  }

  return {
    text: normalizeKoreanTranscript(recognitionResult.text || ''),
    rawText: recognitionResult.text || '',
    decodeMs: performance.now() - startedAt,
  };
}

function chooseBetterResult(primary, fallback, durationSeconds) {
  const primaryScore = scoreTranscriptCandidate(primary.text, durationSeconds);
  const fallbackScore = scoreTranscriptCandidate(fallback.text, durationSeconds);
  return fallbackScore > primaryScore ? fallback : primary;
}

function makeTranscriptCandidate(text, source, durationSeconds) {
  const normalized = normalizeKoreanTranscript(text);
  return {
    text: normalized,
    source,
    score: scoreTranscriptCandidate(normalized, durationSeconds),
  };
}

function chooseBestTranscript(decoded, item, durationSeconds) {
  const candidates = [
    makeTranscriptCandidate(decoded.text, 'offline-final', durationSeconds),
  ];
  const queuedLivePartial = normalizeKoreanTranscript(item.livePartialText || '');
  const queuedOnlinePartial =
      normalizeKoreanTranscript(item.onlinePartialText || '');

  if (queuedLivePartial !== '') {
    candidates.push(
        makeTranscriptCandidate(queuedLivePartial, 'live-partial', durationSeconds));
  }
  if (queuedOnlinePartial !== '' && queuedOnlinePartial !== queuedLivePartial) {
    candidates.push(
        makeTranscriptCandidate(queuedOnlinePartial, 'online-partial', durationSeconds));
  }

  let best = candidates[0];
  for (const candidate of candidates.slice(1)) {
    if (candidate.score > best.score) {
      best = candidate;
    }
  }

  const offline = candidates[0];
  if (offline.text === '') {
    return best;
  }
  if (best.source !== 'offline-final' &&
      (isLowConfidenceResult(offline.text, durationSeconds) ||
       best.score > offline.score + 3)) {
    return best;
  }
  return offline;
}

function createKoreanVad(Module) {
  return createVad(Module, {
    sileroVad: {
      model: './silero_vad.onnx',
      threshold: 0.26,
      minSilenceDuration: 1.05,
      minSpeechDuration: 0.28,
      maxSpeechDuration: 25,
      windowSize: 512,
    },
    tenVad: {
      model: '',
      threshold: 0.42,
      minSilenceDuration: 0.90,
      minSpeechDuration: 0.28,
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
      modelType: 'zipformer',
      modelingUnit: 'bpe',
      bpeVocab: './streaming-bpe.model',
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

function resetVadWindowAfterFinal(reason) {
  printed = false;
  if (vad) {
    vad.reset();
  }
  if (buffer) {
    buffer.reset();
  }
  vadResetCount += 1;
  renderLayerStatus(true, reason);
}

function acceptOnlineSamples(samples) {
  if (!onlineRecognizer || !onlineStream) {
    return;
  }

  onlineStream.acceptWaveform(expectedSampleRate, samples);

  let decoded = false;
  let decodeLoops = 0;
  while (onlineRecognizer.isReady(onlineStream) &&
         decodeLoops < partialDecodeLoopsPerChunk) {
    onlineRecognizer.decode(onlineStream);
    decoded = true;
    decodeLoops += 1;
  }
  partialDecodeCount += decodeLoops;

  const now = performance.now();
  if (!decoded || now - lastPartialRenderAt < partialRenderIntervalMs) {
    return;
  }

  const result = onlineRecognizer.getResult(onlineStream);
  const text = normalizeKoreanTranscript(result.text || '');
  if (text !== '' && text !== lastPartialText) {
    lastPartialText = text;
    livePartialText = text;
    livePartialUpdatedAt = now;
    renderResults();
    renderLayerStatus(true, 'partial ready');
  } else if (text === '') {
    partialEmptyCount += 1;
  }
  lastPartialRenderAt = now;
}

function resetLiveSpeechBuffer() {
  liveSpeechChunks = [];
  liveSpeechSampleCount = 0;
  preSpeechChunks = [];
  preSpeechSampleCount = 0;
  liveOfflineDecodePending = false;
  liveSpeechClearAfterDecode = false;
  liveSpeechGeneration += 1;
}

function clearLiveSpeechSamples() {
  liveSpeechChunks = [];
  liveSpeechSampleCount = 0;
  liveOfflineDecodePending = false;
  liveSpeechClearAfterDecode = false;
}

function clearPreSpeechSamples() {
  preSpeechChunks = [];
  preSpeechSampleCount = 0;
}

function collectLiveSpeechSamples() {
  const output = new Float32Array(liveSpeechSampleCount);
  let offset = 0;
  for (const chunk of liveSpeechChunks) {
    output.set(chunk, offset);
    offset += chunk.length;
  }
  return output;
}

function trimLiveSpeechBuffer() {
  while (liveSpeechSampleCount > liveOfflinePartialMaxSamples &&
         liveSpeechChunks.length > 1) {
    const removed = liveSpeechChunks.shift();
    liveSpeechSampleCount -= removed.length;
  }
}

function appendPreSpeechSamples(samples) {
  if (samples.length === 0) {
    return;
  }

  preSpeechChunks.push(new Float32Array(samples));
  preSpeechSampleCount += samples.length;
  while (preSpeechSampleCount > preSpeechMaxSamples &&
         preSpeechChunks.length > 1) {
    const removed = preSpeechChunks.shift();
    preSpeechSampleCount -= removed.length;
  }
}

function movePreSpeechIntoLiveSpeech() {
  if (preSpeechSampleCount === 0) {
    return;
  }

  const preChunks = preSpeechChunks.map(chunk => new Float32Array(chunk));
  liveSpeechChunks = preChunks.concat(liveSpeechChunks);
  liveSpeechSampleCount += preSpeechSampleCount;
  clearPreSpeechSamples();
  trimLiveSpeechBuffer();
}

function appendLiveSpeechSamples(samples) {
  if (!recognizer || samples.length === 0) {
    return;
  }

  liveSpeechChunks.push(new Float32Array(samples));
  liveSpeechSampleCount += samples.length;
  trimLiveSpeechBuffer();
  scheduleLiveOfflinePartial(false);
}

function acceptLiveInputSamples(rawSamples, asrSamples) {
  if (rawSamples.length === 0 || asrSamples.length === 0) {
    return;
  }

  liveInputFrameCount += 1;
  const stats = measureAudio(rawSamples);
  const isSpeechLike = stats.rms >= liveInputMinRms || stats.peak >= liveInputMinPeak;

  if (isSpeechLike) {
    liveInputSpeechFrameCount += 1;
    if (!recognizer) {
      lastResult = `offline recognizer ${recognizerState}: 입력은 감지됐지만 디코더가 준비되지 않았습니다`;
      renderResults();
      renderLayerStatus(true, 'recognizer not ready');
      return;
    }
    if (!liveInputActive) {
      movePreSpeechIntoLiveSpeech();
    }
    liveInputActive = true;
    liveInputSilenceFrames = 0;
    appendLiveSpeechSamples(asrSamples);
    if (lastResult === '' || isDecodeStatusText(lastResult)) {
      lastResult = '오디오 입력 감지: 한글 디코딩 중';
      renderResults();
    }
    return;
  }

  if (!liveInputActive) {
    appendPreSpeechSamples(asrSamples);
    return;
  }

  liveInputSilenceFrames += 1;
  if (liveInputSilenceFrames <= liveInputSilenceHoldFrames) {
    appendLiveSpeechSamples(asrSamples);
    return;
  }

  if (liveSpeechSampleCount >= minLiveOfflinePartialSamples) {
    liveSpeechClearAfterDecode = true;
    scheduleLiveOfflinePartial(true);
  } else {
    clearLiveSpeechSamples();
  }
  liveInputActive = false;
  liveInputSilenceFrames = 0;
  if (lastResult === '오디오 입력 감지: 한글 디코딩 중') {
    lastResult = '';
    renderResults();
  }
}

function scheduleLiveOfflinePartial(force) {
  if (!recognizer) {
    return;
  }
  if (liveSpeechSampleCount < minLiveOfflinePartialSamples) {
    return;
  }

  const now = performance.now();
  if (!force && now - lastLiveOfflineDecodeAt < liveOfflinePartialIntervalMs) {
    return;
  }
  if (liveOfflineDecodeRunning) {
    liveOfflineDecodePending = liveOfflineDecodePending || force;
    return;
  }

  liveOfflineDecodeRunning = true;
  liveOfflineDecodePending = false;
  lastLiveOfflineDecodeAt = now;
  const inputSamples = collectLiveSpeechSamples();
  const decodeGeneration = liveSpeechGeneration;

  setTimeout(() => {
    try {
      if (decodeGeneration !== liveSpeechGeneration) {
        return;
      }
      const decodeSamples = padSamples(
          inputSamples,
          Math.min(leftPaddingSamples, Math.round(0.12 * expectedSampleRate)),
          livePartialRightPaddingSamples);
      const decoded = decodeOfflineSamples(decodeSamples);
      const text = decoded.text;
      liveOfflineDecodeCount += 1;

      if (text !== '' && text !== livePartialText) {
        livePartialText = text;
        livePartialUpdatedAt = performance.now();
        renderResults();
        renderLayerStatus(true, `live partial ${decoded.decodeMs.toFixed(0)} ms`);
      } else if (text === '') {
        liveOfflineEmptyCount += 1;
        renderLayerStatus(true, 'live partial empty');
      }
    } catch (error) {
      console.error('live offline partial decode failed', error);
      renderLayerStatus(true, 'live partial error');
    } finally {
      liveOfflineDecodeRunning = false;
      if (liveOfflineDecodePending) {
        scheduleLiveOfflinePartial(true);
      } else if (liveSpeechClearAfterDecode) {
        clearLiveSpeechSamples();
      }
    }
  }, 0);
}

function copySegmentSamples(segment) {
  return padSamples(segment.samples, leftPaddingSamples, tailPaddingSamples);
}

function chooseFinalDecodeSamples(vadSamples) {
  const liveSamples = collectLiveSpeechSamples();
  const liveHasRealContext =
      liveSamples.length >= Math.max(minDecodeSamples, vadSamples.length + finalLiveMinExtraSamples) ||
      liveSamples.length > vadSamples.length * 1.15;

  if (liveHasRealContext) {
    return {
      samples: liveSamples,
      sourceKind: 'live-buffer',
      liveDurationSeconds: liveSamples.length / expectedSampleRate,
      vadDurationSeconds: vadSamples.length / expectedSampleRate,
    };
  }

  return {
    samples: vadSamples,
    sourceKind: 'vad-segment',
    liveDurationSeconds: liveSamples.length / expectedSampleRate,
    vadDurationSeconds: vadSamples.length / expectedSampleRate,
  };
}

function enqueueSegmentForDecode(segment) {
  if (!recognizer) {
    return;
  }

  if (decodeQueue.length >= maxDecodeQueue) {
    decodeQueue.shift();
    droppedDecodeSegments += 1;
  }

  const vadSamples = new Float32Array(segment.samples);
  const finalInput = chooseFinalDecodeSamples(vadSamples);
  const sourceSamples = finalInput.samples;
  const queuedLivePartialText = livePartialText;
  const queuedOnlinePartialText = lastPartialText;
  finalSegmentCount += 1;
  resetOnlineStream();
  decodeQueue.push({
    samples: padSamples(sourceSamples, leftPaddingSamples, tailPaddingSamples),
    sourceSamples,
    sourceKind: finalInput.sourceKind,
    liveDurationSeconds: finalInput.liveDurationSeconds,
    vadDurationSeconds: finalInput.vadDurationSeconds,
    rawDurationSeconds: sourceSamples.length / expectedSampleRate,
    livePartialText: queuedLivePartialText,
    onlinePartialText: queuedOnlinePartialText,
    queuedAt: performance.now(),
  });
  resetLiveSpeechBuffer();
  liveInputActive = false;
  liveInputSilenceFrames = 0;
  lastResult = `final 디코딩 대기 (${decodeQueue.length})`;
  renderResults();
  renderLayerStatus(true, 'final queued');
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
    if (isDecodeStatusText(lastResult)) {
      lastResult = '';
      renderResults();
    }
    return;
  }

  try {
    const startedAt = performance.now();
    let decoded = decodeOfflineSamples(item.samples);
    let usedRedecode = false;

    const duration =
        item.rawDurationSeconds || item.sourceSamples.length / expectedSampleRate;
    if (isLowConfidenceResult(decoded.text, duration)) {
      usedRedecode = true;
      lowConfidenceRedecodeCount += 1;
      lastResult = `보정 재시도 (${lowConfidenceRedecodeCount})`;
      renderResults();
      renderLayerStatus(true, 'low confidence retry');
      const redecodeSamples = padSamples(
          item.sourceSamples,
          leftPaddingSamples + redecodePaddingSamples,
          tailPaddingSamples + redecodePaddingSamples);
      const fallback = decodeOfflineSamples(redecodeSamples);
      decoded = chooseBetterResult(decoded, fallback, duration);
    }

    const decodeMs = performance.now() - startedAt;
    decodeCount += 1;
    totalDecodeMs += decodeMs;

    const transcriptChoice = chooseBestTranscript(decoded, item, duration);
    let text = transcriptChoice.text;
    const transcriptSource = transcriptChoice.source;
    const usedLivePartialFallback = transcriptSource !== 'offline-final';
    if (text === '') {
      emptyFinalCount += 1;
    }
    const queuedMs = startedAt - item.queuedAt;
    const realtimeRatio = decodeMs / Math.max(duration * 1000, 1);
    let line = `Duration: ${duration.toFixed(3)} seconds`;
    if (item.sourceKind) {
      line += `. Source: ${item.sourceKind}`;
      if (typeof item.vadDurationSeconds === 'number' &&
          typeof item.liveDurationSeconds === 'number') {
        line += ` (vad ${item.vadDurationSeconds.toFixed(2)}s, live ${item.liveDurationSeconds.toFixed(2)}s)`;
      }
    }
    if (text !== '') {
      line += `. Result: ${text}`;
    }
    line += `. Transcript: ${transcriptSource}`;
    line += `. Decode: ${decodeMs.toFixed(0)} ms`;
    line += `. RT: ${realtimeRatio.toFixed(2)}x`;
    line += `. Wait: ${queuedMs.toFixed(0)} ms`;
    if (usedRedecode) {
      line += `. Retry: yes`;
    }
    if (usedLivePartialFallback) {
      line += `. Fallback: ${transcriptSource}`;
    }

    resultList.push(line);
    renderAudioClip(item.samples, line);
    resetOnlineStream();
    livePartialText = '';
    livePartialUpdatedAt = 0;
    lastResult = decodeQueue.length > 0 ? `final 디코딩 대기 (${decodeQueue.length})` : '';
    renderResults();
    renderLayerStatus(true, text === '' ? 'empty final' : 'final ready');
  } catch (error) {
    decodeErrorCount += 1;
    console.error('final decode failed', error);
    lastResult = `final 디코딩 오류 (${decodeErrorCount})`;
    renderResults();
    renderLayerStatus(true, 'final decode error');
  }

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
  livePartialText = '';
  livePartialUpdatedAt = 0;
  partialDecodeCount = 0;
  partialEmptyCount = 0;
  resetLiveSpeechBuffer();
  liveOfflineDecodeRunning = false;
  liveOfflineDecodeCount = 0;
  liveOfflineEmptyCount = 0;
  lastLiveOfflineDecodeAt = 0;
  liveInputActive = false;
  liveInputSilenceFrames = 0;
  liveInputFrameCount = 0;
  liveInputSpeechFrameCount = 0;
  audioProcessFrameCount = 0;
  decodeQueue = [];
  lowConfidenceRedecodeCount = 0;
  emptyFinalCount = 0;
  finalSegmentCount = 0;
  vadResetCount = 0;
  decodeErrorCount = 0;
  droppedDecodeSegments = 0;
  resetOnlineStream();
  soundClips.innerHTML = '';
  renderResults();
  renderLayerStatus(true, 'cleared');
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
      numThreads: 1,
      modelingUnit: fileExists('bpe.model') == 1 ? 'bpe' : 'cjkchar',
      bpeVocab: fileExists('bpe.model') == 1 ? './bpe.model' : '',
    },
  };
"""

INIT_OFFLINE_START_BLOCK = """function initOfflineRecognizer() {
  let config = {
"""

PATCHED_INIT_OFFLINE_START_BLOCK = """function initOfflineRecognizer() {
  recognizerState = 'loading';
  renderLayerStatus(true, 'offline recognizer loading');
  let config = null;
  try {
  config = {
"""

INIT_OFFLINE_END_BLOCK = """  recognizer = new OfflineRecognizer(config, Module);
}
"""

PATCHED_INIT_OFFLINE_END_BLOCK = """  recognizer = new OfflineRecognizer(config, Module);
  recognizerState = 'ready';
  offlineDecoderMode = config.decodingMethod || 'default';
  renderLayerStatus(true, 'offline recognizer ready');
  } catch (error) {
    console.warn('offline recognizer init failed', error);
    if (config && config.decodingMethod !== 'greedy_search') {
      try {
        config.decodingMethod = 'greedy_search';
        config.maxActivePaths = 4;
        recognizer = new OfflineRecognizer(config, Module);
        recognizerState = 'ready';
        offlineDecoderMode = 'greedy_search fallback';
        renderLayerStatus(true, 'offline recognizer fallback ready');
        return;
      } catch (fallbackError) {
        console.error('offline recognizer fallback init failed', fallbackError);
        error = fallbackError;
      }
    }
    recognizer = null;
    recognizerState = 'error';
    offlineDecoderMode = 'error';
    lastResult = `offline recognizer 초기화 실패: ${error?.message || error}`;
    renderResults();
    renderLayerStatus(true, 'offline recognizer error');
  }
}
"""

COHERE_MODEL_BLOCK = """  if (fileExists('sense-voice.onnx') == 1) {
"""

PATCHED_COHERE_MODEL_BLOCK = """  if (fileExists('encoder.int8.onnx') == 1 &&
      fileExists('decoder.int8.onnx') == 1 &&
      fileExists('encoder.int8.onnx.data') == 1) {
    config.decodingMethod = 'greedy_search';
    config.maxActivePaths = 4;
    config.modelConfig.cohereTranscribe = {
      encoder: './encoder.int8.onnx',
      decoder: './decoder.int8.onnx',
      language: getRecognitionLanguage(),
      usePunct: 1,
      useItn: 1,
    };
  } else if (fileExists('sense-voice.onnx') == 1) {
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

RUNTIME_READY_BLOCK = """  startBtn.disabled = false;
"""

PATCHED_RUNTIME_READY_BLOCK = """  runtimeReady = true;
  updateStartAvailability();
  renderLayerStatus(true, 'runtime ready');
"""

CONSTRAINTS_BLOCK = """  const constraints = {audio: true};
"""

PATCHED_CONSTRAINTS_BLOCK = """  const constraints = {
    audio: {
      channelCount: 1,
      sampleRate: expectedSampleRate,
      sampleSize: 16,
      echoCancellation: false,
      noiseSuppression: false,
      autoGainControl: false,
    },
  };
"""

MIC_READY_BLOCK = """    console.log(audioCtx);
    recordSampleRate = audioCtx.sampleRate;
    console.log('sample rate ' + recordSampleRate);

    // creates an audio node from the microphone incoming stream
"""

PATCHED_MIC_READY_BLOCK = """    console.log(audioCtx);
    recordSampleRate = audioCtx.sampleRate;
    console.log('sample rate ' + recordSampleRate);
    mediaTrackState = stream.getAudioTracks()[0]?.readyState || 'unknown';
    microphoneReady = mediaTrackState === 'live';
    recorderState = `ready (${audioCtx.state})`;
    updateStartAvailability();
    renderLayerStatus(true, 'microphone ready');

    // creates an audio node from the microphone incoming stream
"""

MIC_ERROR_BLOCK = """  let onError = function(err) {
    console.log('The following error occurred: ' + err);
  };
"""

PATCHED_MIC_ERROR_BLOCK = """  let onError = function(err) {
    microphoneReady = false;
    recorderState = 'microphone error';
    mediaTrackState = 'error';
    lastResult = `마이크 오류: ${err.name || err}`;
    updateStartAvailability();
    renderResults();
    renderLayerStatus(true, 'microphone error');
    console.log('The following error occurred: ' + err);
  };
"""

VAD_DETECTED_BLOCK = """        if (vad.isDetected() && !printed) {
          printed = true;
          lastResult = 'Speech detected';
        }

        if (!vad.isDetected()) {
          printed = false;
          if (lastResult != '') {
            resultList.push(lastResult);
          }
          lastResult = '';
        }
"""

PATCHED_VAD_DETECTED_BLOCK = """        if (vad.isDetected()) {
          if (!printed) {
            printed = true;
            if (lastResult === '') {
              lastResult = '음성 감지: 한글 디코딩 중';
            }
            renderLayerStatus(true, 'speech detected');
          }
        }

        if (!vad.isDetected()) {
          if (printed) {
            scheduleLiveOfflinePartial(true);
          }
          printed = false;
          if (lastResult == '음성 감지: 한글 디코딩 중') {
            lastResult = '';
          }
        }
"""

START_BLOCK = """    startBtn.onclick = function() {
      mediaStream.connect(recorder);
      recorder.connect(audioCtx.destination);

      console.log('recorder started');

      stopBtn.disabled = false;
      startBtn.disabled = true;
    };
"""

PATCHED_START_BLOCK = """    startBtn.onclick = async function() {
      if (audioCtx && audioCtx.state !== 'running') {
        await audioCtx.resume();
      }

      mediaStream.connect(recorder);
      recorder.connect(audioCtx.destination);
      recorderState = `recording (${audioCtx.state})`;
      mediaTrackState = stream.getAudioTracks()[0]?.readyState || 'unknown';
      audioProcessFrameCount = 0;
      updateStartAvailability();
      renderLayerStatus(true, 'recording started');

      console.log('recorder started');

      updateStartAvailability();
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

PATCHED_DECODE_BLOCK = """        let queuedFinalSegment = false;
        while (!vad.isEmpty()) {
          const segment = vad.front();
          enqueueSegmentForDecode(segment);
          queuedFinalSegment = true;
          vad.pop();
        }
        if (queuedFinalSegment) {
          resetVadWindowAfterFinal('ready for next utterance');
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
      livePartialText = '';
      livePartialUpdatedAt = 0;
      resetLiveSpeechBuffer();
      liveInputActive = false;
      liveInputSilenceFrames = 0;
      recorderState = 'stopped';
      mediaTrackState = stream.getAudioTracks()[0]?.readyState || 'unknown';
      resetOnlineStream();
      renderLayerStatus(true, 'stopped');
      console.log('recorder stopped');
"""

STOP_BUTTONS_BLOCK = """      stopBtn.disabled = true;
      startBtn.disabled = false;
"""

PATCHED_STOP_BUTTONS_BLOCK = """      updateStartAvailability();
"""

AUDIO_SAMPLES_BLOCK = """      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
      samples = downsampleBuffer(samples, expectedSampleRate);
      buffer.push(samples);
"""

PATCHED_AUDIO_SAMPLES_BLOCK = """      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
      audioProcessFrameCount += 1;
      mediaTrackState = stream.getAudioTracks()[0]?.readyState || 'unknown';
      samples = downsampleBuffer(samples, expectedSampleRate);
      const rawSamples = samples;
      const asrSamples = preprocessSamples(rawSamples);
      acceptOnlineSamples(asrSamples);
      acceptLiveInputSamples(rawSamples, asrSamples);
      buffer.push(asrSamples);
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

    text = replace_once(text, DISPLAY_BLOCK, PATCHED_DISPLAY_BLOCK, "display block")
    text = replace_once(text, STATE_BLOCK, PATCHED_STATE_BLOCK, "state block")
    text = replace_once(text, CLEAR_BLOCK, PATCHED_CLEAR_BLOCK, "clear block")
    text = replace_once(
        text,
        RECOGNIZER_CONFIG_BLOCK,
        PATCHED_RECOGNIZER_CONFIG_BLOCK,
        "recognizer config",
    )
    text = replace_once(
        text,
        INIT_OFFLINE_START_BLOCK,
        PATCHED_INIT_OFFLINE_START_BLOCK,
        "offline recognizer start",
    )
    text = replace_once(
        text,
        INIT_OFFLINE_END_BLOCK,
        PATCHED_INIT_OFFLINE_END_BLOCK,
        "offline recognizer end",
    )
    text = replace_once(text, COHERE_MODEL_BLOCK, PATCHED_COHERE_MODEL_BLOCK, "cohere model")
    text = replace_once(text, RUNTIME_READY_BLOCK, PATCHED_RUNTIME_READY_BLOCK, "runtime ready")
    text = replace_once(text, VAD_INIT_BLOCK, PATCHED_VAD_INIT_BLOCK, "vad init")
    text = replace_once(text, CONSTRAINTS_BLOCK, PATCHED_CONSTRAINTS_BLOCK, "constraints")
    text = replace_once(text, MIC_READY_BLOCK, PATCHED_MIC_READY_BLOCK, "microphone ready")
    text = replace_once(text, MIC_ERROR_BLOCK, PATCHED_MIC_ERROR_BLOCK, "microphone error")
    text = replace_once(text, AUDIO_SAMPLES_BLOCK, PATCHED_AUDIO_SAMPLES_BLOCK, "audio samples")
    text = replace_once(text, VAD_DETECTED_BLOCK, PATCHED_VAD_DETECTED_BLOCK, "vad detected")
    text = replace_once(text, START_BLOCK, PATCHED_START_BLOCK, "start block")
    text = replace_once(text, DECODE_BLOCK, PATCHED_DECODE_BLOCK, "decode block")
    text = replace_once(text, STOP_BLOCK, PATCHED_STOP_BLOCK, "stop block")
    text = replace_once(text, STOP_BUTTONS_BLOCK, PATCHED_STOP_BUTTONS_BLOCK, "stop buttons")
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
