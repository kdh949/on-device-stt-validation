#!/usr/bin/env python3
"""Patch the generated sherpa-onnx ASR browser demo for repeat recording."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "Codex patch: accuracy first segment finalization v11"

CLEAR_BLOCK = """clearBtn.onclick = function() {
  resetSession();
};

"""

SET_STATUS_BLOCK = """Module.setStatus = function(status) {
  console.log(`status ${status}`);
  const statusElement = document.getElementById('status');
  if (status == 'Running...') {
    status = 'Model downloaded. Initializing recognizer...'
    if (typeof setMultipleStepStates === 'function') {
      setMultipleStepStates([
        ['model', 'done', 'downloaded'],
        ['runtime', 'active', 'initializing'],
      ]);
    }
  }

  const downloadMatch = status.match(/Downloading data... \\((\\d+)\\/(\\d+)\\)/);
  if (downloadMatch) {
    const downloaded = BigInt(downloadMatch[1]);
    const total = BigInt(downloadMatch[2]);
    const percent =
        total === 0 ? 0.00 : Number((downloaded * 10000n) / total) / 100;
    const downloadedMB = Number(downloaded) / (1024 * 1024);
    const totalMB = Number(total) / (1024 * 1024);
    status = `Downloading data... ${percent.toFixed(2)}% (${downloadedMB.toFixed(2)} MB/${
        totalMB.toFixed(2)} MB)`;
    if (typeof setStepState === 'function') {
      setStepState('model', 'active', `${percent.toFixed(2)}%`);
    }
    console.log(`here ${status}`)
  }

  statusElement.textContent = status;
  if (status === '') {
    statusElement.style.display = 'none';
    if (typeof setStepState === 'function') {
      setStepState('runtime', 'done', 'ready');
    }
    // statusElement.parentNode.removeChild(statusElement);

    document.querySelectorAll('.tab-content').forEach((tabContentElement) => {
      tabContentElement.classList.remove('loading');
    });
  } else {
    statusElement.style.display = 'block';
    document.querySelectorAll('.tab-content').forEach((tabContentElement) => {
      tabContentElement.classList.add('loading');
    });
  }
};

"""

RUNTIME_BLOCK = """Module.onRuntimeInitialized = function() {
  console.log('inited!');

  setMultipleStepStates([
    ['model', 'done', 'loaded'],
    ['runtime', 'done', 'initialized'],
    ['recognizer', 'active', 'creating'],
  ]);
  recognizer = createOnlineRecognizer(Module, createAccuracyRecognizerConfig());
  console.log('recognizer is created!', recognizer);
  window.sherpaCodexDebug = {
    patch: 'accuracy first segment finalization v11',
    recognizerConfig: recognizer.config,
  };
  setStepState('recognizer', 'done', 'ready');
  startBtn.disabled = !(mediaStream && recorder);
  refreshReadyPipeline();
  renderLatencyMetrics();
};

"""

STATE_BLOCK = """let recognizer = null;
let recognizer_stream = null;
let isRecording = false;
let isAudioGraphConnected = false;
let pendingAudioChunks = [];
let isDecodePumpScheduled = false;
let latencyElement = null;
let pipelineElement = null;
let pipelineFillElement = null;
let pipelineStatusElement = null;
let pipelineStepListElement = null;
let decodeCount = 0;
let totalDecodeMs = 0;
let lastDecodeMs = 0;
let maxDecodeMs = 0;
let lastAudioMs = 0;
let maxQueueLength = 0;
let droppedAudioChunks = 0;
let currentInputDb = -100;
let currentSilenceMs = 0;
let lastSpeechAt = 0;
let segmentCount = 0;
let partialUpdateCount = 0;
let emptyResultCount = 0;
let lastResultAgeMs = 0;
let lastPartialAt = 0;
let noiseFloorDb = -70;
let effectiveSpeechThresholdDb = -55;
let isSegmentActive = false;
let preSpeechChunks = [];
let activeSegmentChunks = [];
let pendingFinalSegments = [];
let isFinalDecodeScheduled = false;
let finalDecodeCount = 0;
let lastFinalDecodeMs = 0;
let maxFinalDecodeMs = 0;

const maxPendingAudioChunks = 16;
const minSpeechThresholdDb = -55;
const speechMarginDb = 14;
const softSegmentSilenceMs = 800;
const maxPreSpeechMs = 320;
const finalTailPaddingMs = 800;
const finalLeftPaddingMs = 200;
const minSegmentAudioMs = 280;
const pipelineSteps = [
  {id: 'model', label: '모델'},
  {id: 'runtime', label: '런타임'},
  {id: 'mic', label: '마이크'},
  {id: 'recognizer', label: '인식기'},
  {id: 'recording', label: '녹음'},
  {id: 'audio', label: '오디오'},
  {id: 'queue', label: '큐'},
  {id: 'decoding', label: '디코딩'},
  {id: 'result', label: '결과'},
  {id: 'segment', label: '구간화'},
  {id: 'stopped', label: '중지'},
  {id: 'error', label: '오류'},
];
let pipelineState = createInitialPipelineState();

// Codex patch: accuracy first segment finalization v11.
function createInitialPipelineState() {
  const state = {};
  for (const step of pipelineSteps) {
    state[step.id] = {state: 'pending', detail: ''};
  }
  return state;
}

function ensurePipelineElement() {
  if (pipelineElement != null) {
    return pipelineElement;
  }

  const anchor = startBtn.parentNode.parentNode;
  pipelineElement = document.createElement('section');
  pipelineElement.id = 'pipelineProgress';
  pipelineElement.style.cssText =
      'margin: 0.9rem 0 1rem; text-align: left; border: 1px solid #dee2e6; ' +
      'border-radius: 8px; padding: 0.75rem; background: #ffffff;';

  const header = document.createElement('div');
  header.style.cssText =
      'display: flex; justify-content: space-between; gap: 1rem; ' +
      'align-items: baseline; margin-bottom: 0.55rem;';

  const title = document.createElement('strong');
  title.textContent = '처리 단계';
  title.style.cssText = 'font-size: 0.95rem; color: #212529;';

  pipelineStatusElement = document.createElement('span');
  pipelineStatusElement.id = 'pipelineStatusText';
  pipelineStatusElement.style.cssText =
      'font-size: 0.82rem; color: #495057; text-align: right;';

  header.appendChild(title);
  header.appendChild(pipelineStatusElement);

  const track = document.createElement('div');
  track.style.cssText =
      'height: 8px; background: #e9ecef; border-radius: 999px; overflow: hidden;';

  pipelineFillElement = document.createElement('div');
  pipelineFillElement.id = 'pipelineProgressFill';
  pipelineFillElement.style.cssText =
      'height: 100%; width: 0%; background: #2f9e44; transition: width 120ms linear;';
  track.appendChild(pipelineFillElement);

  pipelineStepListElement = document.createElement('div');
  pipelineStepListElement.id = 'pipelineStepList';
  pipelineStepListElement.style.cssText =
      'display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); ' +
      'gap: 0.4rem; margin-top: 0.65rem;';

  pipelineElement.appendChild(header);
  pipelineElement.appendChild(track);
  pipelineElement.appendChild(pipelineStepListElement);
  anchor.insertAdjacentElement('afterend', pipelineElement);
  renderPipeline();
  return pipelineElement;
}

function getStepStyle(state) {
  if (state == 'done') {
    return 'border-color: #51cf66; background: #ebfbee; color: #2b8a3e;';
  }
  if (state == 'active') {
    return 'border-color: #339af0; background: #e7f5ff; color: #1864ab;';
  }
  if (state == 'warn') {
    return 'border-color: #fcc419; background: #fff9db; color: #9a6700;';
  }
  if (state == 'error') {
    return 'border-color: #ff6b6b; background: #fff5f5; color: #c92a2a;';
  }
  return 'border-color: #dee2e6; background: #f8f9fa; color: #868e96;';
}

function getStateLabel(state) {
  if (state == 'done') {
    return '완료';
  }
  if (state == 'active') {
    return '진행';
  }
  if (state == 'warn') {
    return '주의';
  }
  if (state == 'error') {
    return '오류';
  }
  return '대기';
}

function renderPipeline() {
  ensurePipelineElement();

  const doneCount =
      pipelineSteps.filter((step) => pipelineState[step.id].state == 'done').length;
  const activeCount =
      pipelineSteps.filter((step) => pipelineState[step.id].state == 'active').length;
  const effectiveCount = doneCount + activeCount * 0.35;
  const progress =
      Math.min(100, Math.round((effectiveCount / Math.max(pipelineSteps.length - 1, 1)) * 100));
  pipelineFillElement.style.width = `${progress}%`;

  const errorSteps = pipelineSteps.filter(
      (step) => pipelineState[step.id].state == 'error');
  const activeSteps = pipelineSteps.filter(
      (step) => pipelineState[step.id].state == 'active' ||
          pipelineState[step.id].state == 'warn');

  if (errorSteps.length > 0) {
    pipelineStatusElement.textContent =
        `막힘: ${errorSteps.map((step) => step.label).join(', ')}`;
  } else if (activeSteps.length > 0) {
    pipelineStatusElement.textContent =
        `진행 중: ${activeSteps.map((step) => step.label).join(', ')}`;
  } else if (doneCount > 0) {
    pipelineStatusElement.textContent = '대기 중';
  } else {
    pipelineStatusElement.textContent = '초기화 중';
  }

  pipelineStepListElement.replaceChildren();
  for (const step of pipelineSteps) {
    const stepState = pipelineState[step.id];
    const item = document.createElement('div');
    item.dataset.stepId = step.id;
    item.dataset.stepState = stepState.state;
    item.style.cssText =
        'min-height: 54px; border: 1px solid; border-radius: 6px; padding: 0.45rem; ' +
        'display: flex; flex-direction: column; justify-content: center; gap: 0.2rem; ' +
        'font-size: 0.78rem; ' + getStepStyle(stepState.state);

    const label = document.createElement('strong');
    label.textContent = step.label;
    label.style.cssText = 'font-size: 0.82rem;';

    const stateLabel = document.createElement('span');
    const detail = stepState.detail ? ` · ${stepState.detail}` : '';
    stateLabel.textContent = `${getStateLabel(stepState.state)}${detail}`;
    stateLabel.style.cssText = 'line-height: 1.25;';

    item.appendChild(label);
    item.appendChild(stateLabel);
    pipelineStepListElement.appendChild(item);
  }
}

function setStepState(stepId, state, detail = '') {
  if (!pipelineState[stepId]) {
    return;
  }

  pipelineState[stepId] = {state, detail};
  renderPipeline();
}

function setMultipleStepStates(updates) {
  for (const update of updates) {
    const [stepId, state, detail = ''] = update;
    if (!pipelineState[stepId]) {
      continue;
    }
    pipelineState[stepId] = {state, detail};
  }
  renderPipeline();
}

function refreshReadyPipeline() {
  const updates = [];
  if (mediaStream && recorder) {
    updates.push(['mic', 'done', 'ready']);
  }
  if (recognizer) {
    updates.push(['recognizer', 'done', 'ready']);
  }
  if (updates.length > 0) {
    setMultipleStepStates(updates);
  }
}

function resetPipelineForReady() {
  pipelineState = createInitialPipelineState();
  setMultipleStepStates([
    ['model', 'done', 'loaded'],
    ['runtime', 'done', 'initialized'],
    ['mic', mediaStream && recorder ? 'done' : 'active', mediaStream && recorder ? 'ready' : 'permission'],
    ['recognizer', recognizer ? 'done' : 'active', recognizer ? 'ready' : 'creating'],
  ]);
}

function renderResult() {
  textArea.value = getDisplayResult();
  textArea.scrollTop = textArea.scrollHeight;  // auto scroll
}

function getRecognizerThreadCount() {
  const hardwareConcurrency = navigator.hardwareConcurrency || 1;
  return Math.max(1, Math.min(4, Math.floor(hardwareConcurrency / 2) || 1));
}

function createAccuracyRecognizerConfig() {
  return {
    featConfig: {
      sampleRate: expectedSampleRate,
      featureDim: 80,
    },
    modelConfig: {
      transducer: {
        encoder: './encoder.onnx',
        decoder: './decoder.onnx',
        joiner: './joiner.onnx',
      },
      paraformer: {
        encoder: '',
        decoder: '',
      },
      zipformer2Ctc: {
        model: '',
      },
      nemoCtc: {
        model: '',
      },
      toneCtc: {
        model: '',
      },
      tokens: './tokens.txt',
      numThreads: getRecognizerThreadCount(),
      provider: 'cpu',
      debug: 0,
      modelType: '',
      modelingUnit: 'cjkchar',
      bpeVocab: '',
    },
    decodingMethod: 'modified_beam_search',
    maxActivePaths: 4,
    enableEndpoint: 1,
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
  };
}

function ensureLatencyElement() {
  if (latencyElement != null) {
    return latencyElement;
  }

  latencyElement = document.createElement('div');
  latencyElement.id = 'latencyMetrics';
  latencyElement.style.cssText =
      'margin-top: 0.75rem; text-align: left; font-size: 0.85rem; ' +
      'color: #495057; background: #f1f3f5; border-radius: 6px; ' +
      'padding: 0.5rem 0.75rem;';
  ensurePipelineElement().insertAdjacentElement('afterend', latencyElement);
  return latencyElement;
}

function renderLatencyMetrics() {
  const element = ensureLatencyElement();
  const avgDecodeMs = decodeCount == 0 ? 0 : totalDecodeMs / decodeCount;
  const realtimeRatio =
      lastAudioMs == 0 ? 0 : lastDecodeMs / Math.max(lastAudioMs, 1);
  lastResultAgeMs = lastPartialAt == 0 ? 0 : performance.now() - lastPartialAt;
  element.textContent =
      `Decode ${lastDecodeMs.toFixed(0)} ms ` +
      `(avg ${avgDecodeMs.toFixed(0)} / max ${maxDecodeMs.toFixed(0)}), ` +
      `audio ${lastAudioMs.toFixed(0)} ms, ` +
      `RT ${realtimeRatio.toFixed(2)}x, ` +
      `queue ${pendingAudioChunks.length}/${maxQueueLength}, ` +
      `dropped ${droppedAudioChunks}, ` +
      `level ${currentInputDb.toFixed(0)} dB, ` +
      `silence ${currentSilenceMs.toFixed(0)} ms, ` +
      `segments ${segmentCount}, ` +
      `partials ${partialUpdateCount}, ` +
      `empty ${emptyResultCount}, ` +
      `last partial ${lastResultAgeMs.toFixed(0)} ms, ` +
      `noise ${noiseFloorDb.toFixed(0)} dB, ` +
      `threshold ${effectiveSpeechThresholdDb.toFixed(0)} dB, ` +
      `final ${lastFinalDecodeMs.toFixed(0)} ms/${finalDecodeCount}, ` +
      `final queue ${pendingFinalSegments.length}`;
}

function resetLatencyState() {
  pendingAudioChunks = [];
  isDecodePumpScheduled = false;
  decodeCount = 0;
  totalDecodeMs = 0;
  lastDecodeMs = 0;
  maxDecodeMs = 0;
  lastAudioMs = 0;
  maxQueueLength = 0;
  droppedAudioChunks = 0;
  currentInputDb = -100;
  currentSilenceMs = 0;
  lastSpeechAt = 0;
  segmentCount = 0;
  partialUpdateCount = 0;
  emptyResultCount = 0;
  lastResultAgeMs = 0;
  lastPartialAt = 0;
  noiseFloorDb = -70;
  effectiveSpeechThresholdDb = -55;
  isSegmentActive = false;
  preSpeechChunks = [];
  activeSegmentChunks = [];
  pendingFinalSegments = [];
  isFinalDecodeScheduled = false;
  finalDecodeCount = 0;
  lastFinalDecodeMs = 0;
  maxFinalDecodeMs = 0;
  renderLatencyMetrics();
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

function calculateAudioDb(samples) {
  let squareSum = 0;
  for (let i = 0; i < samples.length; ++i) {
    squareSum += samples[i] * samples[i];
  }

  const rms = Math.sqrt(squareSum / Math.max(samples.length, 1));
  return 20 * Math.log10(Math.max(rms, 0.00001));
}

function getChunksDurationMs(chunks) {
  const sampleCount = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
  return sampleCount / expectedSampleRate * 1000;
}

function appendLimitedPreSpeech(samples) {
  preSpeechChunks.push(new Float32Array(samples));
  while (getChunksDurationMs(preSpeechChunks) > maxPreSpeechMs) {
    preSpeechChunks.shift();
  }
}

function flattenFloat32Chunks(chunks) {
  const totalLength = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
  const samples = new Float32Array(totalLength);
  let offset = 0;
  for (const chunk of chunks) {
    samples.set(chunk, offset);
    offset += chunk.length;
  }
  return samples;
}

function makeSilence(durationMs) {
  return new Float32Array(Math.round(expectedSampleRate * durationMs / 1000));
}

function updateAudioActivity(samples) {
  currentInputDb = calculateAudioDb(samples);
  const now = performance.now();
  effectiveSpeechThresholdDb =
      Math.max(minSpeechThresholdDb, noiseFloorDb + speechMarginDb);
  const isSpeech = currentInputDb >= effectiveSpeechThresholdDb;

  if (isSpeech) {
    lastSpeechAt = now;
    currentSilenceMs = 0;
    setStepState(
        'audio',
        'active',
        `${currentInputDb.toFixed(0)} dB / threshold ${effectiveSpeechThresholdDb.toFixed(0)}`);
    return true;
  }

  if (!isSegmentActive) {
    noiseFloorDb = noiseFloorDb * 0.96 + currentInputDb * 0.04;
  }
  currentSilenceMs = lastSpeechAt == 0 ? 0 : now - lastSpeechAt;
  const state = currentSilenceMs >= softSegmentSilenceMs ? 'done' : 'active';
  setStepState(
      'audio',
      state,
      `${currentInputDb.toFixed(0)} dB / silence ${currentSilenceMs.toFixed(0)} ms`);
  return false;
}

function updateLiveResult(reason) {
  const result = recognizer.getResult(recognizer_stream).text;
  if (result.length == 0) {
    emptyResultCount += 1;
    setStepState('result', 'pending', `empty ${emptyResultCount}`);
    return result;
  }

  lastResultAgeMs = 0;
  lastPartialAt = performance.now();
  if (lastResult != result) {
    lastResult = result;
    partialUpdateCount += 1;
    setMultipleStepStates([
      ['result', 'active', `${reason} #${partialUpdateCount}`],
      ['segment', 'active', 'collecting'],
    ]);
    renderResult();
  }
  return result;
}

function decodeFinalSegment(samples) {
  if (samples.length < expectedSampleRate * minSegmentAudioMs / 1000) {
    return '';
  }

  const stream = recognizer.createStream();
  const startedAt = performance.now();
  stream.acceptWaveform(expectedSampleRate, makeSilence(finalLeftPaddingMs));
  stream.acceptWaveform(expectedSampleRate, samples);
  stream.acceptWaveform(expectedSampleRate, makeSilence(finalTailPaddingMs));
  if (typeof stream.inputFinished === 'function') {
    stream.inputFinished();
  }

  while (recognizer.isReady(stream)) {
    recognizer.decode(stream);
  }

  const text = recognizer.getResult(stream).text;
  lastFinalDecodeMs = performance.now() - startedAt;
  maxFinalDecodeMs = Math.max(maxFinalDecodeMs, lastFinalDecodeMs);
  finalDecodeCount += 1;
  if (typeof stream.free === 'function') {
    stream.free();
  }
  return text;
}

function commitFinalText(text, fallbackText, reason) {
  const finalText = text.trim().length > 0 ? text.trim() : fallbackText.trim();
  if (finalText.length > 0) {
    resultList.push(finalText);
  }

  lastResult = '';
  segmentCount += 1;
  lastResultAgeMs = 0;
  lastPartialAt = 0;
  setMultipleStepStates([
    ['result', finalText.length > 0 ? 'done' : 'pending', reason],
    ['segment', 'done', `${reason} #${segmentCount}`],
    ['recognizer', 'done', 'ready'],
  ]);
  renderResult();
}

function scheduleFinalDecode() {
  if (isFinalDecodeScheduled) {
    return;
  }

  isFinalDecodeScheduled = true;
  setTimeout(processFinalDecodeQueue, 0);
}

function processFinalDecodeQueue() {
  isFinalDecodeScheduled = false;
  const segment = pendingFinalSegments.shift();
  if (segment == null) {
    renderLatencyMetrics();
    return;
  }

  setStepState('segment', 'active', `finalizing ${segment.reason}`);
  const finalText = decodeFinalSegment(segment.samples);
  commitFinalText(finalText, segment.fallbackText, segment.reason);

  if (pendingFinalSegments.length > 0) {
    scheduleFinalDecode();
  }
  renderLatencyMetrics();
}

function queueFinalSegment(reason) {
  const segmentSamples = flattenFloat32Chunks(activeSegmentChunks);
  const fallbackText = lastResult;
  activeSegmentChunks = [];
  preSpeechChunks = [];
  isSegmentActive = false;
  resetRecognizerStream();
  pendingFinalSegments.push({samples: segmentSamples, fallbackText, reason});
  setStepState('segment', 'active', `queued ${reason}`);
  scheduleFinalDecode();
  renderLatencyMetrics();
}

function finalizeOpenSegment(reason) {
  if (activeSegmentChunks.length > 0) {
    queueFinalSegment(reason);
    return;
  }

  if (lastResult.length > 0) {
    commitFinalText('', lastResult, reason);
  }
}

function collectSegmentSamples(samples, isSpeech) {
  const copy = new Float32Array(samples);
  if (isSpeech) {
    if (!isSegmentActive) {
      activeSegmentChunks = preSpeechChunks.splice(0);
      isSegmentActive = true;
      setStepState('segment', 'active', 'speech started');
    }
    activeSegmentChunks.push(copy);
    return;
  }

  if (isSegmentActive) {
    activeSegmentChunks.push(copy);
    if (currentSilenceMs >= softSegmentSilenceMs) {
      queueFinalSegment('local vad');
    }
    return;
  }

  appendLimitedPreSpeech(samples);
}

function queueAudioSamples(samples) {
  pendingAudioChunks.push(samples);
  if (pendingAudioChunks.length > maxPendingAudioChunks) {
    pendingAudioChunks.shift();
    droppedAudioChunks += 1;
    setStepState('queue', 'warn', `dropped ${droppedAudioChunks}`);
  }
  maxQueueLength = Math.max(maxQueueLength, pendingAudioChunks.length);
  if (droppedAudioChunks == 0) {
    setStepState('queue', 'active', `${pendingAudioChunks.length} chunk`);
  }
  scheduleDecodePump();
  renderLatencyMetrics();
}

function drainAudioSamples() {
  if (pendingAudioChunks.length == 0) {
    return null;
  }

  return pendingAudioChunks.shift();
}

function scheduleDecodePump() {
  if (isDecodePumpScheduled) {
    return;
  }

  isDecodePumpScheduled = true;
  setTimeout(processDecodeQueue, 0);
}

function processDecodeQueue() {
  isDecodePumpScheduled = false;

  if (!isRecording || !ensureRecognizerStream()) {
    pendingAudioChunks = [];
    setMultipleStepStates([
      ['queue', 'pending', ''],
      ['decoding', 'pending', ''],
    ]);
    renderLatencyMetrics();
    return;
  }

  const samples = drainAudioSamples();
  if (samples == null) {
    setStepState('queue', 'pending', 'empty');
    renderLatencyMetrics();
    return;
  }

  const startedAt = performance.now();
  setMultipleStepStates([
    ['queue', pendingAudioChunks.length > 0 ? 'active' : 'done', `${pendingAudioChunks.length} left`],
    ['decoding', 'active', `${Math.round(samples.length / expectedSampleRate * 1000)} ms audio`],
  ]);
  processSamples(samples);
  lastDecodeMs = performance.now() - startedAt;
  lastAudioMs = samples.length / expectedSampleRate * 1000;
  decodeCount += 1;
  totalDecodeMs += lastDecodeMs;
  maxDecodeMs = Math.max(maxDecodeMs, lastDecodeMs);
  const realtimeRatio =
      lastAudioMs == 0 ? 0 : lastDecodeMs / Math.max(lastAudioMs, 1);
  setStepState(
      'decoding',
      realtimeRatio > 1 ? 'warn' : 'done',
      `${lastDecodeMs.toFixed(0)} ms / RT ${realtimeRatio.toFixed(2)}x`);
  renderLatencyMetrics();

  if (isRecording && pendingAudioChunks.length > 0) {
    scheduleDecodePump();
  } else if (isRecording) {
    setStepState('queue', 'pending', 'waiting');
  }
}

function processSamples(samples) {
  recognizer_stream.acceptWaveform(expectedSampleRate, samples);
  let decodeLoops = 0;
  while (recognizer.isReady(recognizer_stream)) {
    recognizer.decode(recognizer_stream);
    decodeLoops += 1;
    if (decodeLoops % 2 == 0) {
      updateLiveResult('live');
    }
  }

  let isEndpoint = recognizer.isEndpoint(recognizer_stream);
  let result = updateLiveResult('live');

  if (recognizer.config.modelConfig.paraformer.encoder != '') {
    let tailPaddings = new Float32Array(expectedSampleRate);
    recognizer_stream.acceptWaveform(expectedSampleRate, tailPaddings);
    while (recognizer.isReady(recognizer_stream)) {
      recognizer.decode(recognizer_stream);
    }
    result = updateLiveResult('tail');
  }

  if (isEndpoint) {
    if (isSegmentActive && activeSegmentChunks.length > 0) {
      queueFinalSegment('endpoint');
    } else if (result.length > 0) {
      commitFinalText('', result, 'endpoint fallback');
      resetRecognizerStream();
    } else {
      resetRecognizerStream();
      setStepState('segment', 'done', 'endpoint empty');
    }
  }

  renderResult();
}

function recordSamples(samples) {
  const isSpeech = updateAudioActivity(samples);
  collectSegmentSamples(samples, isSpeech);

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
  recordingLength += samples.length;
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
  resetLatencyState();
  resetPipelineForReady();
  renderResult();
}

setMultipleStepStates([
  ['model', 'active', 'loading'],
  ['mic', 'active', 'permission'],
]);

"""

RECORDER_BLOCK = """    console.log('recorder', recorder);
    startBtn.disabled = !recognizer;
    setMultipleStepStates([
      ['mic', 'done', 'ready'],
      ['audio', 'pending', 'waiting'],
    ]);
    refreshReadyPipeline();
    renderLatencyMetrics();

    recorder.onaudioprocess = function(e) {
      if (!isRecording) {
        return;
      }

      let samples = new Float32Array(e.inputBuffer.getChannelData(0))
      samples = downsampleBuffer(samples, expectedSampleRate);

      recordSamples(samples);
      queueAudioSamples(samples);
    };

"""

START_BLOCK = """    startBtn.onclick = async function() {
      if (isRecording || !recognizer || !mediaStream || !recorder) {
        setMultipleStepStates([
          ['recognizer', recognizer ? 'done' : 'active', recognizer ? 'ready' : 'waiting'],
          ['mic', mediaStream && recorder ? 'done' : 'active', mediaStream && recorder ? 'ready' : 'waiting'],
        ]);
        return;
      }

      if (audioCtx && audioCtx.state === 'suspended') {
        setStepState('audio', 'active', 'resuming context');
        await audioCtx.resume();
      }

      if (!connectAudioGraph()) {
        setMultipleStepStates([
          ['audio', 'error', 'graph connect failed'],
          ['error', 'active', 'audio graph'],
        ]);
        return;
      }

      ensureRecognizerStream();
      resetRecognizerStream();
      lastResult = '';
      leftchannel = [];
      recordingLength = 0;
      resetLatencyState();
      setMultipleStepStates([
        ['recording', 'active', 'listening'],
        ['audio', 'active', 'waiting input'],
        ['queue', 'pending', 'waiting'],
        ['decoding', 'pending', 'waiting'],
        ['result', 'pending', 'waiting'],
        ['segment', 'pending', 'endpoint optional'],
        ['stopped', 'pending', ''],
        ['error', 'pending', ''],
      ]);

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
      pendingAudioChunks = [];
      finalizeOpenSegment('stop');
      resetRecognizerStream();
      renderResult();
      renderLatencyMetrics();
      setMultipleStepStates([
        ['recording', 'done', 'stopped'],
        ['audio', 'done', 'flushed'],
        ['queue', 'pending', 'cleared'],
        ['decoding', 'done', 'idle'],
        ['segment', 'done', 'stopped'],
        ['stopped', 'done', 'saved wav'],
      ]);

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

ERROR_BLOCK = """  let onError = function(err) {
    console.log('The following error occurred: ' + err);
    setMultipleStepStates([
      ['mic', 'error', err && err.name ? err.name : 'permission failed'],
      ['error', 'active', 'microphone'],
    ]);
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
        "Module.setStatus = function(status) {",
        "Module.onRuntimeInitialized",
        SET_STATUS_BLOCK,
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
    text = text.replace("    var bufferSize = 4096;", "    var bufferSize = 2048;")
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
    text = replace_between(
        text,
        "  let onError = function(err) {",
        "  navigator.mediaDevices.getUserMedia",
        ERROR_BLOCK,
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
