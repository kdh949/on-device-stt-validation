#!/usr/bin/env python3
"""Patch the generated sherpa-onnx VAD+ASR browser demo for Korean ASR."""

from __future__ import annotations

import argparse
from pathlib import Path


PATCH_MARKER = "Codex patch: Korean VAD-ASR quantitative tuning v15"
OLD_PATCH_MARKERS = [
    "Codex patch: Korean VAD-ASR transcript candidate selection v14",
]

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

let experimentPanelElement = null;
let evaluationPanelElement = null;
let evaluationSummaryElement = null;
let referenceTranscriptInput = null;
let evaluationCaseInput = null;
let evaluationNotesInput = null;
let expectedKeywordsInput = null;
let expectedCommandSelect = null;
let commandPhrasesInput = null;
let evaluationLog = [];
let decoderInitDiagnostics = [];
let decoderFallbackActive = false;
let audioWorkletNode = null;
let audioWorkletReady = false;
let audioWorkletModuleUrl = '';
let inputPipelineState = 'scriptProcessor';
let inputPipelineFrameCount = 0;
let inputPipelineDroppedFrames = 0;
let inputPipelineMaxQueueDepth = 0;
let inputPipelineJitterTotalMs = 0;
let inputPipelineJitterMaxMs = 0;
let inputPipelineJitterCount = 0;
let lastInputChunkAt = 0;
let audioAllocationCount = 0;
let pendingRuntimeRecreate = false;
let currentUtteranceSpeechStartAt = 0;
let currentUtteranceFirstPartialAt = 0;
let currentUtteranceFirstPartialText = '';
let lastUtterancePartialLatencyMs = null;

const tuningStorageKey = 'sherpa-ko-vad-asr-tuning-v15';
const evaluationStorageKey = 'sherpa-ko-vad-asr-evaluation-v15';
const defaultCommandPhrasesText = [
  'next_slide: 다음 슬라이드, 다음, 넘겨, 앞으로, 다음 장',
  'previous_slide: 이전 슬라이드, 이전, 뒤로, 전 슬라이드',
  'start_slideshow: 발표 시작, 슬라이드쇼 시작, 시작해',
  'end_slideshow: 발표 종료, 슬라이드쇼 종료, 끝내, 종료',
].join('\\n');
const metricDefinitions = Object.freeze({
  cer: {
    label: 'CER',
    unit: '%',
    description: '문자 오류율. 정답 대비 삽입/삭제/치환 비율을 봅니다.',
    purpose: '전체 최종 인식 정확도를 비교합니다.',
    goodValue: '좋은 한국어 명령/짧은 문장 모델은 조용한 환경에서 보통 5-10% 이하가 목표입니다.',
  },
  normalizedCer: {
    label: 'norm CER',
    unit: '%',
    description: '공백 차이를 줄인 문자 오류율입니다.',
    purpose: '한국어 띄어쓰기 영향이 줄어든 순수 문자 정확도를 봅니다.',
    goodValue: '좋은 모델은 CER보다 낮고 3-8% 이하가 목표입니다.',
  },
  decodeMs: {
    label: 'decode',
    unit: 'ms',
    description: 'final decoding에 걸린 시간입니다.',
    purpose: '최종 결과가 실시간 사용에 충분히 빠른지 확인합니다.',
    goodValue: '짧은 명령은 300-800ms 이하, 긴 문장도 RT 1.0x 미만이면 좋습니다.',
  },
  realtimeRatio: {
    label: 'RT',
    unit: 'x',
    description: '오디오 길이 대비 decode 시간입니다.',
    purpose: '실시간보다 빠르게 처리되는지 확인합니다.',
    goodValue: '1.0x 미만이면 실시간보다 빠르며, 좋은 모델은 0.3-0.8x 범위가 안정적입니다.',
  },
  fallback: {
    label: 'fallback',
    unit: 'count',
    description: 'offline final 대신 partial 후보를 채택한 횟수입니다.',
    purpose: 'final 결과 품질이 불안정한 정도를 봅니다.',
    goodValue: '좋은 모델은 0-10% 수준이 바람직합니다.',
  },
  dropped: {
    label: 'dropped',
    unit: 'count',
    description: 'queue overflow나 입력 파이프라인 drop 수입니다.',
    purpose: '오디오 처리 안정성을 확인합니다.',
    goodValue: '장시간 테스트에서도 0이 좋습니다.',
  },
  truePartialLatencyMs: {
    label: 'partial latency',
    unit: 'ms',
    description: '발화 시작부터 첫 partial 표시까지의 시간입니다.',
    purpose: '사용자가 시스템이 듣고 있다고 느끼는 반응 속도를 봅니다.',
    goodValue: '300-700ms 이하가 좋고, 1초 초과는 개선 대상입니다.',
  },
  keywordRecall: {
    label: 'keyword recall',
    unit: '%',
    description: '기대 키워드 중 인식된 비율입니다.',
    purpose: '제품명, 사람 이름, 도메인 단어 보존 성능을 봅니다.',
    goodValue: '좋은 값은 90-95% 이상입니다.',
  },
  slideControlAccuracy: {
    label: 'slide acc',
    unit: '%',
    description: '슬라이드 제어 명령의 정답률입니다.',
    purpose: '실제 프레젠테이션 조작 가능성을 봅니다.',
    goodValue: '좋은 값은 95% 이상입니다.',
  },
  commandFalsePositiveRate: {
    label: 'cmd FPR',
    unit: '%',
    description: '명령이 아닌 발화/소음에서 명령으로 오인한 비율입니다.',
    purpose: '원치 않는 슬라이드 조작 위험을 봅니다.',
    goodValue: '좋은 값은 1-2% 이하이며, 중요한 제어는 0%에 가까워야 합니다.',
  },
});
const baselineTuning = Object.freeze({
  vadThreshold: 0.26,
  vadMinSilenceDuration: 1.05,
  vadMinSpeechDuration: 0.28,
  vadMaxSpeechDuration: 25,
  tenVadThreshold: 0.42,
  tenVadMinSilenceDuration: 0.90,
  tenVadMinSpeechDuration: 0.28,
  tenVadMaxSpeechDuration: 20,
  leftPaddingSeconds: 0.35,
  tailPaddingSeconds: 0.90,
  minDecodeSeconds: 1.20,
  redecodePaddingSeconds: 0.60,
  maxDecodeQueue: 10,
  partialRenderIntervalMs: 70,
  partialDecodeLoopsPerChunk: 10,
  minLiveOfflinePartialSeconds: 0.90,
  liveOfflinePartialIntervalMs: 650,
  liveOfflinePartialMaxSeconds: 7.0,
  livePartialRightPaddingSeconds: 0.50,
  liveInputMinRms: 0.004,
  liveInputMinPeak: 0.025,
  liveInputSilenceHoldFrames: 12,
  preSpeechMaxSeconds: 0.80,
  finalLiveMinExtraSeconds: 0.20,
  browserDsp: 'on',
  inputPipeline: 'scriptProcessor',
  vadThreads: 1,
  onlineThreads: 1,
  offlineThreads: 1,
  decoderMethod: 'modified_beam_search',
  offlineMaxActivePaths: 8,
  onlineMaxActivePaths: 4,
  hotwords: '',
  hotwordsScore: 1.5,
});

let tuning = {...baselineTuning};
let leftPaddingSamples = 0;
let tailPaddingSamples = 0;
let minDecodeSamples = 0;
let redecodePaddingSamples = 0;
let maxDecodeQueue = 0;
let partialRenderIntervalMs = 0;
let partialDecodeLoopsPerChunk = 0;
let minLiveOfflinePartialSamples = 0;
let liveOfflinePartialIntervalMs = 0;
let liveOfflinePartialMaxSamples = 0;
let livePartialRightPaddingSamples = 0;
let liveInputMinRms = 0;
let liveInputMinPeak = 0;
let liveInputSilenceHoldFrames = 0;
let preSpeechMaxSamples = 0;
let finalLiveMinExtraSamples = 0;

const tuningFields = [
  {key: 'vadThreshold', label: 'VAD threshold', type: 'number', min: 0.01, max: 0.95, step: 0.01, restart: true},
  {key: 'vadMinSilenceDuration', label: 'VAD silence s', type: 'number', min: 0.10, max: 3.00, step: 0.05, restart: true},
  {key: 'vadMinSpeechDuration', label: 'VAD speech s', type: 'number', min: 0.05, max: 2.00, step: 0.05, restart: true},
  {key: 'vadMaxSpeechDuration', label: 'VAD max s', type: 'number', min: 3, max: 60, step: 1, restart: true},
  {key: 'leftPaddingSeconds', label: 'Left pad s', type: 'number', min: 0, max: 2.0, step: 0.05},
  {key: 'tailPaddingSeconds', label: 'Tail pad s', type: 'number', min: 0, max: 3.0, step: 0.05},
  {key: 'minDecodeSeconds', label: 'Min decode s', type: 'number', min: 0.1, max: 5.0, step: 0.05},
  {key: 'redecodePaddingSeconds', label: 'Retry pad s', type: 'number', min: 0, max: 3.0, step: 0.05},
  {key: 'maxDecodeQueue', label: 'Decode queue', type: 'number', min: 1, max: 40, step: 1},
  {key: 'partialRenderIntervalMs', label: 'Partial render ms', type: 'number', min: 20, max: 1200, step: 10},
  {key: 'partialDecodeLoopsPerChunk', label: 'Partial loops', type: 'number', min: 1, max: 40, step: 1},
  {key: 'liveOfflinePartialIntervalMs', label: 'Live partial ms', type: 'number', min: 100, max: 3000, step: 50},
  {key: 'liveOfflinePartialMaxSeconds', label: 'Live buffer max s', type: 'number', min: 1, max: 30, step: 0.5},
  {key: 'liveInputMinRms', label: 'Input RMS', type: 'number', min: 0.0005, max: 0.05, step: 0.0005},
  {key: 'liveInputMinPeak', label: 'Input peak', type: 'number', min: 0.001, max: 0.20, step: 0.001},
  {key: 'liveInputSilenceHoldFrames', label: 'Silence frames', type: 'number', min: 1, max: 80, step: 1},
  {key: 'browserDsp', label: 'Browser DSP', type: 'select', options: ['on', 'off']},
  {key: 'inputPipeline', label: 'Input pipeline', type: 'select', options: ['scriptProcessor', 'audioWorklet'], restart: true},
  {key: 'vadThreads', label: 'VAD threads', type: 'number', min: 1, max: 4, step: 1, restart: true},
  {key: 'onlineThreads', label: 'Online threads', type: 'number', min: 1, max: 4, step: 1, restart: true},
  {key: 'offlineThreads', label: 'Offline threads', type: 'number', min: 1, max: 4, step: 1, restart: true},
  {key: 'decoderMethod', label: 'Decoder', type: 'select', options: ['modified_beam_search', 'greedy_search'], restart: true},
  {key: 'offlineMaxActivePaths', label: 'Offline paths', type: 'number', min: 1, max: 32, step: 1, restart: true},
  {key: 'onlineMaxActivePaths', label: 'Online paths', type: 'number', min: 1, max: 16, step: 1, restart: true},
  {key: 'hotwordsScore', label: 'Hotword score', type: 'number', min: 0, max: 20, step: 0.5, restart: true},
];

// Codex patch: Korean VAD-ASR quantitative tuning v15.
function applyDerivedTuningValues() {
  leftPaddingSamples = Math.round(tuning.leftPaddingSeconds * expectedSampleRate);
  tailPaddingSamples = Math.round(tuning.tailPaddingSeconds * expectedSampleRate);
  minDecodeSamples = Math.round(tuning.minDecodeSeconds * expectedSampleRate);
  redecodePaddingSamples = Math.round(tuning.redecodePaddingSeconds * expectedSampleRate);
  maxDecodeQueue = Math.round(tuning.maxDecodeQueue);
  partialRenderIntervalMs = Math.round(tuning.partialRenderIntervalMs);
  partialDecodeLoopsPerChunk = Math.round(tuning.partialDecodeLoopsPerChunk);
  minLiveOfflinePartialSamples =
      Math.round(tuning.minLiveOfflinePartialSeconds * expectedSampleRate);
  liveOfflinePartialIntervalMs = Math.round(tuning.liveOfflinePartialIntervalMs);
  liveOfflinePartialMaxSamples =
      Math.round(tuning.liveOfflinePartialMaxSeconds * expectedSampleRate);
  livePartialRightPaddingSamples =
      Math.round(tuning.livePartialRightPaddingSeconds * expectedSampleRate);
  liveInputMinRms = tuning.liveInputMinRms;
  liveInputMinPeak = tuning.liveInputMinPeak;
  liveInputSilenceHoldFrames = Math.round(tuning.liveInputSilenceHoldFrames);
  preSpeechMaxSamples = Math.round(tuning.preSpeechMaxSeconds * expectedSampleRate);
  finalLiveMinExtraSamples =
      Math.round(tuning.finalLiveMinExtraSeconds * expectedSampleRate);
}

function safeLoadJson(storageKey, fallback) {
  try {
    const raw = localStorage.getItem(storageKey);
    return raw ? JSON.parse(raw) : fallback;
  } catch (error) {
    console.warn(`failed to load ${storageKey}`, error);
    return fallback;
  }
}

function safeSaveJson(storageKey, value) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(value));
  } catch (error) {
    console.warn(`failed to save ${storageKey}`, error);
  }
}

function coerceTuningValue(field, value) {
  if (field.type === 'select') {
    return field.options.includes(value) ? value : baselineTuning[field.key];
  }

  const parsed = Number(value);
  const fallback = baselineTuning[field.key];
  if (!Number.isFinite(parsed)) {
    return fallback;
  }
  return clamp(parsed, field.min, field.max);
}

function loadTuning() {
  const stored = safeLoadJson(tuningStorageKey, {});
  tuning = {...baselineTuning, ...stored};
  const params = new URLSearchParams(window.location.search);
  const aliases = {
    browserDsp: ['browser-dsp'],
    inputPipeline: ['input-pipeline'],
  };

  for (const field of tuningFields) {
    const keys = [field.key].concat(aliases[field.key] || []);
    for (const key of keys) {
      if (params.has(key)) {
        tuning[field.key] = coerceTuningValue(field, params.get(key));
      }
    }
  }

  if (params.has('hotwords')) {
    tuning.hotwords = params.get('hotwords') || '';
  }
  applyDerivedTuningValues();
}

function saveTuning() {
  safeSaveJson(tuningStorageKey, tuning);
}

function resetTuningToBaseline() {
  tuning = {...baselineTuning};
  applyDerivedTuningValues();
  saveTuning();
  syncTuningPanelFromState();
  renderLayerStatus(true, 'baseline tuning restored');
}

function buildTuningSnapshot() {
  return {
    ...tuning,
    decoderMode: offlineDecoderMode,
    decoderFallback: decoderFallbackActive,
    sampleRate: expectedSampleRate,
    inputPipelineState,
  };
}

loadTuning();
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

function makePanel(titleText) {
  const section = document.createElement('section');
  section.style.cssText =
      'margin: 0.75rem 0; padding: 0.75rem; border: 1px solid #dee2e6; ' +
      'border-radius: 8px; background: #ffffff; text-align: left;';

  const title = document.createElement('strong');
  title.textContent = titleText;
  title.style.cssText = 'display: block; margin-bottom: 0.55rem; color: #212529;';
  section.appendChild(title);
  return section;
}

function makeSmallButton(label) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = label;
  button.style.cssText =
      'margin: 0.25rem 0.35rem 0.25rem 0; padding: 0.35rem 0.55rem; ' +
      'border: 1px solid #ced4da; border-radius: 6px; background: #f8f9fa; color: #212529;';
  return button;
}

function makeFieldLabel(text) {
  const label = document.createElement('label');
  label.style.cssText =
      'display: flex; flex-direction: column; gap: 0.2rem; font-size: 0.78rem; ' +
      'color: #495057;';
  const span = document.createElement('span');
  span.textContent = text;
  label.appendChild(span);
  return label;
}

function makeMetricTooltipText(metricKey) {
  const metric = metricDefinitions[metricKey];
  if (!metric) {
    return '';
  }
  return `성능 지표 설명: ${metric.description}\\n평가 목적: ${metric.purpose}\\n좋은 품질 기준: ${metric.goodValue}`;
}

function makeMetricInfoIcon(metricKey) {
  const tooltip = makeMetricTooltipText(metricKey);
  return (
    `<span style="position:relative; display:inline-block;">` +
    `<button type="button" aria-label="${escapeHtml(metricDefinitions[metricKey].label)} 설명" ` +
    `onmouseover="this.nextElementSibling.style.display='block'" ` +
    `onmouseout="this.nextElementSibling.style.display='none'" ` +
    `onfocus="this.nextElementSibling.style.display='block'" ` +
    `onblur="this.nextElementSibling.style.display='none'" ` +
    `style="margin-left:0.25rem; width:1.1rem; height:1.1rem; ` +
    `border:1px solid #adb5bd; border-radius:999px; background:#f8f9fa; color:#495057; ` +
    `font-size:0.72rem; line-height:1; cursor:help; padding:0;">i</button>` +
    `<span role="tooltip" style="display:none; position:absolute; z-index:20; left:1.35rem; top:-0.35rem; ` +
    `min-width:220px; max-width:300px; white-space:pre-line; text-align:left; padding:0.5rem; ` +
    `border:1px solid #ced4da; border-radius:6px; background:#212529; color:#fff; ` +
    `box-shadow:0 4px 12px rgba(0,0,0,0.18); font-size:0.72rem; line-height:1.35;">` +
    `${escapeHtml(tooltip)}</span></span>`
  );
}

function makeMetricHeader(metricKey) {
  const metric = metricDefinitions[metricKey];
  if (!metric) {
    return escapeHtml(metricKey);
  }
  return `${escapeHtml(metric.label)}${makeMetricInfoIcon(metricKey)}`;
}

function createTuningInput(field) {
  const label = makeFieldLabel(field.label);
  let input;
  if (field.type === 'select') {
    input = document.createElement('select');
    for (const option of field.options) {
      const item = document.createElement('option');
      item.value = option;
      item.textContent = option;
      input.appendChild(item);
    }
  } else {
    input = document.createElement('input');
    input.type = 'number';
    input.min = field.min;
    input.max = field.max;
    input.step = field.step;
  }
  input.dataset.tuningKey = field.key;
  input.value = tuning[field.key];
  input.style.cssText =
      'min-width: 0; width: 100%; box-sizing: border-box; padding: 0.35rem; ' +
      'border: 1px solid #ced4da; border-radius: 6px;';
  label.appendChild(input);
  return label;
}

function syncTuningPanelFromState() {
  if (!experimentPanelElement) {
    return;
  }
  experimentPanelElement.querySelectorAll('[data-tuning-key]').forEach((input) => {
    const key = input.dataset.tuningKey;
    input.value = tuning[key];
  });
  const hotwords = experimentPanelElement.querySelector('[data-hotwords-input]');
  if (hotwords) {
    hotwords.value = tuning.hotwords || '';
  }
}

function readTuningPanelIntoState() {
  if (!experimentPanelElement) {
    return;
  }
  for (const field of tuningFields) {
    const input = experimentPanelElement.querySelector(`[data-tuning-key="${field.key}"]`);
    if (!input) {
      continue;
    }
    tuning[field.key] = coerceTuningValue(field, input.value);
  }
  const hotwords = experimentPanelElement.querySelector('[data-hotwords-input]');
  tuning.hotwords = hotwords ? hotwords.value : '';
  applyDerivedTuningValues();
  saveTuning();
}

function getShareableTuningUrl() {
  const url = new URL(window.location.href);
  for (const field of tuningFields) {
    url.searchParams.set(field.key, String(tuning[field.key]));
  }
  url.searchParams.set('browser-dsp', tuning.browserDsp);
  url.searchParams.set('input-pipeline', tuning.inputPipeline);
  if ((tuning.hotwords || '').trim() !== '') {
    url.searchParams.set('hotwords', tuning.hotwords);
  } else {
    url.searchParams.delete('hotwords');
  }
  return url.toString();
}

function applyTuningFromPanel() {
  readTuningPanelIntoState();
  pendingRuntimeRecreate = tuningFields.some((field) => field.restart);
  if (recorderState.startsWith('recording')) {
    renderLayerStatus(true, 'tuning saved; restart recording to recreate recognizers');
    return;
  }
  recreateRuntimeComponents('tuning applied');
}

function createPresetButton(label, preset) {
  const button = makeSmallButton(label);
  button.onclick = function() {
    tuning = {...tuning, ...preset};
    applyDerivedTuningValues();
    saveTuning();
    syncTuningPanelFromState();
    recreateRuntimeComponents(`${label} preset`);
  };
  return button;
}

function ensureExperimentPanel() {
  if (experimentPanelElement) {
    return experimentPanelElement;
  }

  experimentPanelElement = makePanel('실험 설정');
  const grid = document.createElement('div');
  grid.style.cssText =
      'display: grid; grid-template-columns: repeat(auto-fit, minmax(132px, 1fr)); ' +
      'gap: 0.55rem;';
  for (const field of tuningFields) {
    grid.appendChild(createTuningInput(field));
  }

  const hotwordLabel = makeFieldLabel('Hotwords');
  const hotwordInput = document.createElement('textarea');
  hotwordInput.dataset.hotwordsInput = '1';
  hotwordInput.value = tuning.hotwords || '';
  hotwordInput.rows = 3;
  hotwordInput.placeholder = '한 줄에 하나씩 입력';
  hotwordInput.style.cssText =
      'width: 100%; box-sizing: border-box; padding: 0.35rem; border: 1px solid #ced4da; ' +
      'border-radius: 6px; resize: vertical;';
  hotwordLabel.appendChild(hotwordInput);
  grid.appendChild(hotwordLabel);

  const actions = document.createElement('div');
  actions.style.cssText = 'margin-top: 0.65rem;';
  const applyButton = makeSmallButton('Apply');
  applyButton.onclick = applyTuningFromPanel;
  const resetButton = makeSmallButton('Reset baseline');
  resetButton.onclick = function() {
    resetTuningToBaseline();
    recreateRuntimeComponents('baseline restored');
  };
  const desktopButton = createPresetButton('Desktop threads', {
    offlineThreads: 2,
    onlineThreads: 1,
    vadThreads: 1,
  });
  const copyButton = makeSmallButton('Copy URL');
  copyButton.onclick = async function() {
    readTuningPanelIntoState();
    const url = getShareableTuningUrl();
    try {
      await navigator.clipboard.writeText(url);
      renderLayerStatus(true, 'tuning URL copied');
    } catch (error) {
      console.info(url);
      renderLayerStatus(true, 'tuning URL logged');
    }
  };
  actions.appendChild(applyButton);
  actions.appendChild(resetButton);
  actions.appendChild(desktopButton);
  actions.appendChild(copyButton);

  experimentPanelElement.appendChild(grid);
  experimentPanelElement.appendChild(actions);
  const host = textArea.parentNode;
  if (host) {
    host.appendChild(experimentPanelElement);
  }
  return experimentPanelElement;
}

function normalizeForCer(text) {
  return normalizeKoreanTranscript(text)
      .toLocaleLowerCase()
      .replace(/\\s+/g, ' ')
      .trim();
}

function normalizeCompactForCer(text) {
  return normalizeForCer(text).replace(/\\s/g, '');
}

function levenshteinDistance(a, b) {
  const source = Array.from(a);
  const target = Array.from(b);
  const previous = new Array(target.length + 1);
  const current = new Array(target.length + 1);
  for (let j = 0; j <= target.length; ++j) {
    previous[j] = j;
  }
  for (let i = 1; i <= source.length; ++i) {
    current[0] = i;
    for (let j = 1; j <= target.length; ++j) {
      const cost = source[i - 1] === target[j - 1] ? 0 : 1;
      current[j] = Math.min(
          previous[j] + 1,
          current[j - 1] + 1,
          previous[j - 1] + cost);
    }
    for (let j = 0; j <= target.length; ++j) {
      previous[j] = current[j];
    }
  }
  return previous[target.length];
}

function calculateCer(referenceText, hypothesisText) {
  const reference = normalizeForCer(referenceText);
  const hypothesis = normalizeForCer(hypothesisText);
  const compactReference = normalizeCompactForCer(referenceText);
  const compactHypothesis = normalizeCompactForCer(hypothesisText);
  const editDistance = levenshteinDistance(reference, hypothesis);
  const normalizedEditDistance = levenshteinDistance(compactReference, compactHypothesis);
  return {
    reference,
    hypothesis,
    editDistance,
    cer: reference.length === 0 ? null : editDistance / reference.length,
    normalizedEditDistance,
    normalizedCer:
        compactReference.length === 0 ? null : normalizedEditDistance / compactReference.length,
  };
}

function normalizeForMatch(text) {
  return normalizeKoreanTranscript(text)
      .toLocaleLowerCase()
      .replace(/[\\s"'`.,!?;:()[\\]{}<>\\/\\\\|_-]+/g, '');
}

function parseExpectedKeywords(text) {
  return (text || '')
      .split(/[\\n,]+/)
      .map((keyword) => keyword.trim())
      .filter((keyword) => keyword.length > 0);
}

function parseCommandPhrases(text) {
  const map = {
    none: [],
    next_slide: [],
    previous_slide: [],
    start_slideshow: [],
    end_slideshow: [],
  };
  for (const line of (text || '').split('\\n')) {
    const parts = line.split(':');
    if (parts.length < 2) {
      continue;
    }
    const command = parts.shift().trim();
    if (!map[command]) {
      continue;
    }
    map[command] = parts.join(':')
        .split(',')
        .map((phrase) => phrase.trim())
        .filter((phrase) => phrase.length > 0);
  }
  return map;
}

function calculateKeywordMetrics(expectedKeywords, ...texts) {
  const uniqueKeywords = Array.from(new Set(expectedKeywords.map((keyword) => keyword.trim())))
      .filter((keyword) => keyword.length > 0);
  if (uniqueKeywords.length === 0) {
    return {
      expectedKeywords: [],
      matchedKeywords: [],
      missedKeywords: [],
      keywordRecall: null,
    };
  }

  const haystack = normalizeForMatch(texts.filter(Boolean).join(' '));
  const matchedKeywords = [];
  const missedKeywords = [];
  for (const keyword of uniqueKeywords) {
    if (haystack.includes(normalizeForMatch(keyword))) {
      matchedKeywords.push(keyword);
    } else {
      missedKeywords.push(keyword);
    }
  }

  return {
    expectedKeywords: uniqueKeywords,
    matchedKeywords,
    missedKeywords,
    keywordRecall: matchedKeywords.length / uniqueKeywords.length,
  };
}

function predictCommand(text, commandPhraseMap) {
  const normalizedText = normalizeForMatch(text);
  if (normalizedText === '') {
    return 'none';
  }

  for (const command of ['next_slide', 'previous_slide', 'start_slideshow', 'end_slideshow']) {
    const phrases = commandPhraseMap[command] || [];
    for (const phrase of phrases) {
      const normalizedPhrase = normalizeForMatch(phrase);
      if (normalizedPhrase !== '' && normalizedText.includes(normalizedPhrase)) {
        return command;
      }
    }
  }
  return 'none';
}

function calculateCommandMetrics(expectedCommand, predictedCommand) {
  const effectiveExpected = expectedCommand || 'none';
  if (effectiveExpected === 'none') {
    const falsePositive = predictedCommand !== 'none';
    return {
      expectedCommand: effectiveExpected,
      predictedCommand,
      commandCorrect: predictedCommand === 'none',
      commandFalsePositive: falsePositive,
      slideControlAccuracy: null,
      commandFalsePositiveRate: falsePositive ? 1 : 0,
    };
  }

  const commandCorrect = predictedCommand === effectiveExpected;
  return {
    expectedCommand: effectiveExpected,
    predictedCommand,
    commandCorrect,
    commandFalsePositive: false,
    slideControlAccuracy: commandCorrect ? 1 : 0,
    commandFalsePositiveRate: null,
  };
}

function getEvaluationContext() {
  const commandPhrasesText =
      commandPhrasesInput ? commandPhrasesInput.value : defaultCommandPhrasesText;
  return {
    testCase: evaluationCaseInput ? evaluationCaseInput.value.trim() : '',
    notes: evaluationNotesInput ? evaluationNotesInput.value.trim() : '',
    reference: referenceTranscriptInput ? referenceTranscriptInput.value : '',
    expectedKeywords:
        expectedKeywordsInput ? parseExpectedKeywords(expectedKeywordsInput.value) : [],
    expectedCommand: expectedCommandSelect ? expectedCommandSelect.value : 'none',
    commandPhraseMap: parseCommandPhrases(commandPhrasesText),
  };
}

function getDeviceInfo() {
  return {
    userAgent: navigator.userAgent,
    hardwareConcurrency: navigator.hardwareConcurrency || null,
    platform: navigator.platform || '',
    language: navigator.language || '',
  };
}

function recordEvaluationEvent(event) {
  const context = getEvaluationContext();
  const metrics = calculateCer(context.reference, event.text || '');
  const keywordMetrics = calculateKeywordMetrics(
      context.expectedKeywords,
      event.text || '',
      event.livePartialText || '',
      event.onlinePartialText || '',
      event.firstPartialText || '');
  const predictedCommand = predictCommand(event.text || '', context.commandPhraseMap);
  const commandMetrics = calculateCommandMetrics(context.expectedCommand, predictedCommand);
  const entry = {
    id: `${Date.now()}-${evaluationLog.length + 1}`,
    timestamp: new Date().toISOString(),
    ...context,
    ...event,
    metrics: {
      ...metrics,
      ...keywordMetrics,
      ...commandMetrics,
      truePartialLatencyMs:
          Number.isFinite(event.truePartialLatencyMs) ? event.truePartialLatencyMs : null,
    },
    tuning: buildTuningSnapshot(),
    device: getDeviceInfo(),
  };
  evaluationLog.push(entry);
  safeSaveJson(evaluationStorageKey, evaluationLog.slice(-500));
  renderEvaluationSummary();
  return entry;
}

function formatPercent(value) {
  return value == null ? '-' : `${(value * 100).toFixed(1)}%`;
}

function formatMs(value) {
  return value == null || !Number.isFinite(value) ? '-' : `${value.toFixed(0)} ms`;
}

function average(values) {
  const filtered = values.filter((value) => Number.isFinite(value));
  if (filtered.length === 0) {
    return null;
  }
  return filtered.reduce((sum, value) => sum + value, 0) / filtered.length;
}

function renderEvaluationSummary() {
  if (!evaluationSummaryElement) {
    return;
  }

  const finals = evaluationLog.filter(
      (entry) => entry && entry.eventType === 'final' && entry.metrics);
  const groups = new Map();
  for (const entry of finals) {
    const key = entry.testCase || entry.metrics.reference || 'untitled';
    if (!groups.has(key)) {
      groups.set(key, []);
    }
    groups.get(key).push(entry);
  }

  const rows = [];
  for (const [key, entries] of groups.entries()) {
    rows.push({
      key,
      count: entries.length,
      cer: average(entries.map((entry) => entry.metrics.cer)),
      normalizedCer: average(entries.map((entry) => entry.metrics.normalizedCer)),
      decodeMs: average(entries.map((entry) => entry.decodeMs)),
      realtimeRatio: average(entries.map((entry) => entry.realtimeRatio)),
      fallbackCount: entries.filter((entry) => entry.usedLivePartialFallback).length,
      decoderFallbackCount: entries.filter((entry) => entry.decoderFallback).length,
      dropped: entries.length === 0 ? 0 : entries[entries.length - 1].droppedDecodeSegments,
      truePartialLatencyMs:
          average(entries.map((entry) => entry.metrics.truePartialLatencyMs)),
      keywordRecall: average(entries.map((entry) => entry.metrics.keywordRecall)),
      slideControlAccuracy:
          average(entries.map((entry) => entry.metrics.slideControlAccuracy)),
      commandFalsePositiveRate:
          average(entries.map((entry) => entry.metrics.commandFalsePositiveRate)),
    });
  }

  const header =
      '<table style="width:100%; border-collapse: collapse; font-size:0.78rem;">' +
      '<thead><tr><th>case/ref</th><th>n</th>' +
      `<th>${makeMetricHeader('cer')}</th>` +
      `<th>${makeMetricHeader('normalizedCer')}</th>` +
      `<th>${makeMetricHeader('decodeMs')}</th>` +
      `<th>${makeMetricHeader('realtimeRatio')}</th>` +
      `<th>${makeMetricHeader('fallback')}</th>` +
      `<th>${makeMetricHeader('dropped')}</th>` +
      `<th>${makeMetricHeader('truePartialLatencyMs')}</th>` +
      `<th>${makeMetricHeader('keywordRecall')}</th>` +
      `<th>${makeMetricHeader('slideControlAccuracy')}</th>` +
      `<th>${makeMetricHeader('commandFalsePositiveRate')}</th>` +
      '</tr></thead><tbody>';
  const body = rows.length === 0 ?
      '<tr><td colspan="12">아직 final 평가 로그가 없습니다.</td></tr>' :
      rows.map((row) => (
        `<tr><td>${escapeHtml(row.key)}</td><td>${row.count}</td>` +
        `<td>${formatPercent(row.cer)}</td><td>${formatPercent(row.normalizedCer)}</td>` +
        `<td>${formatMs(row.decodeMs)}</td>` +
        `<td>${row.realtimeRatio == null ? '-' : row.realtimeRatio.toFixed(2) + 'x'}</td>` +
        `<td>${row.fallbackCount}/${row.decoderFallbackCount}</td><td>${row.dropped}</td>` +
        `<td>${formatMs(row.truePartialLatencyMs)}</td>` +
        `<td>${formatPercent(row.keywordRecall)}</td>` +
        `<td>${formatPercent(row.slideControlAccuracy)}</td>` +
        `<td>${formatPercent(row.commandFalsePositiveRate)}</td></tr>`
      )).join('');
  evaluationSummaryElement.innerHTML = header + body + '</tbody></table>';
}

function escapeHtml(text) {
  return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
}

function flattenEvaluationForCsv(entry) {
  return {
    timestamp: entry.timestamp,
    testCase: entry.testCase,
    reference: entry.metrics.reference,
    hypothesis: entry.metrics.hypothesis,
    cer: entry.metrics.cer,
    normalizedCer: entry.metrics.normalizedCer,
    editDistance: entry.metrics.editDistance,
    normalizedEditDistance: entry.metrics.normalizedEditDistance,
    truePartialLatencyMs: entry.metrics.truePartialLatencyMs,
    keywordRecall: entry.metrics.keywordRecall,
    matchedKeywords: (entry.metrics.matchedKeywords || []).join('|'),
    missedKeywords: (entry.metrics.missedKeywords || []).join('|'),
    expectedCommand: entry.metrics.expectedCommand,
    predictedCommand: entry.metrics.predictedCommand,
    commandCorrect: entry.metrics.commandCorrect,
    commandFalsePositive: entry.metrics.commandFalsePositive,
    slideControlAccuracy: entry.metrics.slideControlAccuracy,
    commandFalsePositiveRate: entry.metrics.commandFalsePositiveRate,
    decodeMs: entry.decodeMs,
    realtimeRatio: entry.realtimeRatio,
    transcriptSource: entry.transcriptSource,
    sourceKind: entry.sourceKind,
    decoderFallback: entry.decoderFallback,
    usedLivePartialFallback: entry.usedLivePartialFallback,
    browserDsp: entry.tuning.browserDsp,
    inputPipeline: entry.tuning.inputPipeline,
    offlineThreads: entry.tuning.offlineThreads,
    onlineThreads: entry.tuning.onlineThreads,
    vadThreads: entry.tuning.vadThreads,
    decoderMethod: entry.tuning.decoderMethod,
    notes: entry.notes,
  };
}

function csvEscape(value) {
  if (value == null) {
    return '';
  }
  const text = String(value);
  if (/[",\\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

function downloadText(filename, mimeType, text) {
  const blob = new Blob([text], {type: mimeType});
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function exportEvaluationJson() {
  downloadText(
      `sherpa-ko-eval-${new Date().toISOString()}.json`,
      'application/json',
      JSON.stringify(evaluationLog, null, 2));
}

function exportEvaluationCsv() {
  const rows = evaluationLog.map(flattenEvaluationForCsv);
  const columns = [
    'timestamp', 'testCase', 'reference', 'hypothesis', 'cer', 'normalizedCer',
    'editDistance', 'normalizedEditDistance', 'truePartialLatencyMs', 'keywordRecall',
    'matchedKeywords', 'missedKeywords', 'expectedCommand', 'predictedCommand',
    'commandCorrect', 'commandFalsePositive', 'slideControlAccuracy',
    'commandFalsePositiveRate', 'decodeMs', 'realtimeRatio',
    'transcriptSource', 'sourceKind', 'decoderFallback', 'usedLivePartialFallback',
    'browserDsp', 'inputPipeline', 'offlineThreads', 'onlineThreads', 'vadThreads',
    'decoderMethod', 'notes',
  ];
  const csv = [
    columns.join(','),
    ...rows.map((row) => columns.map((column) => csvEscape(row[column])).join(',')),
  ].join('\\n');
  downloadText(`sherpa-ko-eval-${new Date().toISOString()}.csv`, 'text/csv', csv);
}

function ensureEvaluationPanel() {
  if (evaluationPanelElement) {
    return evaluationPanelElement;
  }

  const storedLog = safeLoadJson(evaluationStorageKey, []);
  evaluationLog = Array.isArray(storedLog) ? storedLog.filter((entry) => entry && entry.metrics) : [];
  evaluationPanelElement = makePanel('평가');
  const grid = document.createElement('div');
  grid.style.cssText =
      'display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.55rem;';

  const caseLabel = makeFieldLabel('Test case');
  evaluationCaseInput = document.createElement('input');
  evaluationCaseInput.type = 'text';
  evaluationCaseInput.placeholder = 'short-command-baseline';
  evaluationCaseInput.style.cssText =
      'padding: 0.35rem; border: 1px solid #ced4da; border-radius: 6px;';
  caseLabel.appendChild(evaluationCaseInput);
  grid.appendChild(caseLabel);

  const noteLabel = makeFieldLabel('Notes');
  evaluationNotesInput = document.createElement('input');
  evaluationNotesInput.type = 'text';
  evaluationNotesInput.placeholder = 'room/noise/device';
  evaluationNotesInput.style.cssText =
      'padding: 0.35rem; border: 1px solid #ced4da; border-radius: 6px;';
  noteLabel.appendChild(evaluationNotesInput);
  grid.appendChild(noteLabel);

  const refLabel = makeFieldLabel('Reference transcript');
  referenceTranscriptInput = document.createElement('textarea');
  referenceTranscriptInput.rows = 3;
  referenceTranscriptInput.placeholder = '정답 문장을 입력하면 final 결과마다 CER를 계산합니다.';
  referenceTranscriptInput.style.cssText =
      'width: 100%; box-sizing: border-box; padding: 0.35rem; border: 1px solid #ced4da; ' +
      'border-radius: 6px; resize: vertical;';
  refLabel.appendChild(referenceTranscriptInput);

  const keywordLabel = makeFieldLabel('Expected keywords');
  expectedKeywordsInput = document.createElement('textarea');
  expectedKeywordsInput.rows = 2;
  expectedKeywordsInput.placeholder = '제품명, 사람 이름, 도메인 단어를 쉼표 또는 줄바꿈으로 입력';
  expectedKeywordsInput.style.cssText =
      'width: 100%; box-sizing: border-box; padding: 0.35rem; border: 1px solid #ced4da; ' +
      'border-radius: 6px; resize: vertical;';
  keywordLabel.appendChild(expectedKeywordsInput);

  const commandLabel = makeFieldLabel('Expected command');
  expectedCommandSelect = document.createElement('select');
  for (const command of ['none', 'next_slide', 'previous_slide', 'start_slideshow', 'end_slideshow']) {
    const option = document.createElement('option');
    option.value = command;
    option.textContent = command;
    expectedCommandSelect.appendChild(option);
  }
  expectedCommandSelect.style.cssText =
      'padding: 0.35rem; border: 1px solid #ced4da; border-radius: 6px;';
  commandLabel.appendChild(expectedCommandSelect);
  grid.appendChild(commandLabel);

  const commandPhrasesLabel = makeFieldLabel('Command phrases');
  commandPhrasesInput = document.createElement('textarea');
  commandPhrasesInput.rows = 4;
  commandPhrasesInput.value = defaultCommandPhrasesText;
  commandPhrasesInput.style.cssText =
      'width: 100%; box-sizing: border-box; padding: 0.35rem; border: 1px solid #ced4da; ' +
      'border-radius: 6px; resize: vertical;';
  commandPhrasesLabel.appendChild(commandPhrasesInput);

  const actions = document.createElement('div');
  actions.style.cssText = 'margin: 0.65rem 0;';
  const jsonButton = makeSmallButton('Export JSON');
  jsonButton.onclick = exportEvaluationJson;
  const csvButton = makeSmallButton('Export CSV');
  csvButton.onclick = exportEvaluationCsv;
  const clearButton = makeSmallButton('Clear eval log');
  clearButton.onclick = function() {
    evaluationLog = [];
    safeSaveJson(evaluationStorageKey, evaluationLog);
    renderEvaluationSummary();
  };
  actions.appendChild(jsonButton);
  actions.appendChild(csvButton);
  actions.appendChild(clearButton);

  evaluationSummaryElement = document.createElement('div');
  evaluationSummaryElement.style.cssText =
      'max-height: 220px; overflow: auto; border-top: 1px solid #e9ecef; padding-top: 0.55rem;';

  evaluationPanelElement.appendChild(grid);
  evaluationPanelElement.appendChild(refLabel);
  evaluationPanelElement.appendChild(keywordLabel);
  evaluationPanelElement.appendChild(commandPhrasesLabel);
  evaluationPanelElement.appendChild(actions);
  evaluationPanelElement.appendChild(evaluationSummaryElement);
  const host = textArea.parentNode;
  if (host) {
    host.appendChild(evaluationPanelElement);
  }
  renderEvaluationSummary();
  return evaluationPanelElement;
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

  if (tuning.browserDsp === 'off') {
    const passthrough = new Float32Array(input);
    audioPreprocessStats.inputRms = stats.rms;
    audioPreprocessStats.outputRms = stats.rms;
    audioPreprocessStats.inputPeak = stats.peak;
    audioPreprocessStats.outputPeak = stats.peak;
    audioPreprocessStats.peak = stats.peak;
    audioPreprocessStats.gain = 1;
    return passthrough;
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

  ensureExperimentPanel();
  ensureEvaluationPanel();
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
      `dsp ${tuning.browserDsp}, pipeline ${inputPipelineState}, ` +
      `threads off/on/vad ${tuning.offlineThreads}/${tuning.onlineThreads}/${tuning.vadThreads}, ` +
      `queue ${decodeQueue.length}, final ${decodeCount}, ` +
      `avg decode ${avgDecodeMs.toFixed(0)} ms, retry ${lowConfidenceRedecodeCount}, ` +
      `empty ${emptyFinalCount}, stream ${partialDecodeCount}/${partialEmptyCount}, ` +
      `live ${liveOfflineDecodeCount}/${liveOfflineEmptyCount}, ` +
      `segments ${finalSegmentCount}, resets ${vadResetCount}, errors ${decodeErrorCount}, ` +
      `input ${liveInputSpeechFrameCount}/${liveInputFrameCount}, ` +
      `jitter avg ${inputPipelineJitterCount === 0 ? 0 : (inputPipelineJitterTotalMs / inputPipelineJitterCount).toFixed(1)} ms ` +
      `/ max ${inputPipelineJitterMaxMs.toFixed(1)} ms, alloc ${audioAllocationCount}, ` +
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

function getThreadSetting(key) {
  return Math.max(1, Math.min(4, Math.round(Number(tuning[key]) || 1)));
}

function getOfflineThreadCount() {
  return getThreadSetting('offlineThreads');
}

function getOnlineThreadCount() {
  return getThreadSetting('onlineThreads');
}

function getVadThreadCount() {
  return getThreadSetting('vadThreads');
}

function getDecoderMethod() {
  return tuning.decoderMethod === 'greedy_search' ? 'greedy_search' : 'modified_beam_search';
}

function getOfflineMaxActivePaths() {
  return Math.max(1, Math.min(32, Math.round(Number(tuning.offlineMaxActivePaths) || 8)));
}

function getOnlineMaxActivePaths() {
  return Math.max(1, Math.min(16, Math.round(Number(tuning.onlineMaxActivePaths) || 4)));
}

function getHotwordsHash() {
  const text = (tuning.hotwords || '').trim();
  let hash = 0;
  for (let i = 0; i < text.length; ++i) {
    hash = ((hash << 5) - hash + text.charCodeAt(i)) | 0;
  }
  return hash.toString(16);
}

function syncHotwordsFile(Module) {
  const hotwords = (tuning.hotwords || '')
      .split('\\n')
      .map((line) => line.trim())
      .filter((line) => line.length > 0);
  if (hotwords.length === 0 || !Module || !Module.FS) {
    return '';
  }

  const path = '/sherpa-ko-hotwords.txt';
  try {
    Module.FS.writeFile(path, hotwords.join('\\n') + '\\n');
    return path;
  } catch (error) {
    console.warn('failed to write hotwords file', error);
    return '';
  }
}

function collectModelFileDiagnostics() {
  const names = [
    'transducer-encoder.onnx',
    'transducer-decoder.onnx',
    'transducer-joiner.onnx',
    'tokens.txt',
    'bpe.model',
    'encoder.int8.onnx',
    'decoder.int8.onnx',
    'encoder.int8.onnx.data',
  ];
  const files = {};
  for (const name of names) {
    try {
      files[name] = fileExists(name) == 1;
    } catch (error) {
      files[name] = `error: ${error?.message || error}`;
    }
  }
  return files;
}

function recordDecoderInitDiagnostic(config, error, phase) {
  const diagnostic = {
    timestamp: new Date().toISOString(),
    phase,
    message: error?.message || String(error),
    config,
    files: collectModelFileDiagnostics(),
    tuning: buildTuningSnapshot(),
  };
  decoderInitDiagnostics.push(diagnostic);
  console.warn('offline recognizer init diagnostic', diagnostic);
  recordEvaluationEvent({
    eventType: 'decoder-init',
    text: '',
    decoderFallback: phase === 'fallback',
    decoderError: diagnostic.message,
  });
}

function recreateRuntimeComponents(reason) {
  if (!runtimeReady || typeof Module === 'undefined') {
    pendingRuntimeRecreate = true;
    return;
  }
  if (recorderState.startsWith('recording')) {
    pendingRuntimeRecreate = true;
    renderLayerStatus(true, `${reason}: pending until stop`);
    return;
  }

  try {
    if (vad) {
      vad.reset();
    }
    if (buffer) {
      buffer.reset();
    }
    vad = createKoreanVad(Module);
    onlineRecognizer = createKoreanOnlineRecognizer(Module);
    onlineStream = onlineRecognizer.createStream();
    initOfflineRecognizer();
    pendingRuntimeRecreate = false;
    renderLayerStatus(true, reason);
  } catch (error) {
    console.error('runtime component recreate failed', error);
    renderLayerStatus(true, 'runtime recreate failed');
  }
}

function createKoreanVad(Module) {
  return createVad(Module, {
    sileroVad: {
      model: './silero_vad.onnx',
      threshold: tuning.vadThreshold,
      minSilenceDuration: tuning.vadMinSilenceDuration,
      minSpeechDuration: tuning.vadMinSpeechDuration,
      maxSpeechDuration: tuning.vadMaxSpeechDuration,
      windowSize: 512,
    },
    tenVad: {
      model: '',
      threshold: tuning.tenVadThreshold,
      minSilenceDuration: tuning.tenVadMinSilenceDuration,
      minSpeechDuration: tuning.tenVadMinSpeechDuration,
      maxSpeechDuration: tuning.tenVadMaxSpeechDuration,
      windowSize: 256,
    },
    sampleRate: expectedSampleRate,
    numThreads: getVadThreadCount(),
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
      numThreads: getOnlineThreadCount(),
      provider: 'cpu',
      debug: 0,
      modelType: 'zipformer',
      modelingUnit: 'bpe',
      bpeVocab: './streaming-bpe.model',
    },
    decodingMethod: 'greedy_search',
    maxActivePaths: getOnlineMaxActivePaths(),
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

function resetPartialLatencyTracking() {
  currentUtteranceSpeechStartAt = 0;
  currentUtteranceFirstPartialAt = 0;
  currentUtteranceFirstPartialText = '';
  lastUtterancePartialLatencyMs = null;
}

function markSpeechStart(now = performance.now()) {
  if (currentUtteranceSpeechStartAt === 0) {
    currentUtteranceSpeechStartAt = now;
    currentUtteranceFirstPartialAt = 0;
    currentUtteranceFirstPartialText = '';
    lastUtterancePartialLatencyMs = null;
  }
}

function markFirstPartial(text, now = performance.now()) {
  if (currentUtteranceSpeechStartAt === 0 || currentUtteranceFirstPartialAt !== 0) {
    return;
  }
  currentUtteranceFirstPartialAt = now;
  currentUtteranceFirstPartialText = text;
  lastUtterancePartialLatencyMs = now - currentUtteranceSpeechStartAt;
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
    markFirstPartial(text, now);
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
    if (!liveInputActive) {
      markSpeechStart();
    }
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

function resetInputPipelineMetrics() {
  inputPipelineFrameCount = 0;
  inputPipelineDroppedFrames = 0;
  inputPipelineMaxQueueDepth = 0;
  inputPipelineJitterTotalMs = 0;
  inputPipelineJitterMaxMs = 0;
  inputPipelineJitterCount = 0;
  lastInputChunkAt = 0;
  audioAllocationCount = 0;
}

function recordInputPipelineMetrics(samples, source) {
  const now = performance.now();
  if (lastInputChunkAt > 0) {
    const sampleRate = audioCtx ? audioCtx.sampleRate : expectedSampleRate;
    const expectedMs = samples.length / Math.max(sampleRate, 1) * 1000;
    const jitterMs = Math.abs(now - lastInputChunkAt - expectedMs);
    inputPipelineJitterTotalMs += jitterMs;
    inputPipelineJitterMaxMs = Math.max(inputPipelineJitterMaxMs, jitterMs);
    inputPipelineJitterCount += 1;
  }
  lastInputChunkAt = now;
  inputPipelineFrameCount += 1;
  inputPipelineState = source;
  inputPipelineMaxQueueDepth = Math.max(
      inputPipelineMaxQueueDepth,
      decodeQueue.length + (liveOfflineDecodeRunning ? 1 : 0));
}

function processInputSamples(inputSamples, source, trackState = '') {
  if (!recorderState.startsWith('recording')) {
    return;
  }
  if (source === 'scriptProcessor' && inputPipelineState !== 'scriptProcessor') {
    return;
  }

  audioAllocationCount += 1;
  recordInputPipelineMetrics(inputSamples, source);
  let samples = new Float32Array(inputSamples);
  audioProcessFrameCount += 1;
  if (trackState !== '') {
    mediaTrackState = trackState;
  }
  samples = downsampleBuffer(samples, expectedSampleRate);
  const rawSamples = samples;
  const asrSamples = preprocessSamples(rawSamples);
  acceptOnlineSamples(asrSamples);
  acceptLiveInputSamples(rawSamples, asrSamples);
  buffer.push(asrSamples);
}

function getAudioWorkletCode() {
  return `
class SherpaKoInputProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.chunkSize = 2048;
    this.capacity = this.chunkSize * 8;
    this.ring = new Float32Array(this.capacity);
    this.readIndex = 0;
    this.writeIndex = 0;
    this.available = 0;
    this.dropped = 0;
  }
  pushSample(value) {
    if (this.available >= this.capacity) {
      this.readIndex = (this.readIndex + 1) % this.capacity;
      this.available -= 1;
      this.dropped += 1;
    }
    this.ring[this.writeIndex] = value;
    this.writeIndex = (this.writeIndex + 1) % this.capacity;
    this.available += 1;
  }
  popChunk() {
    const out = new Float32Array(this.chunkSize);
    for (let i = 0; i < this.chunkSize; ++i) {
      out[i] = this.ring[this.readIndex];
      this.readIndex = (this.readIndex + 1) % this.capacity;
    }
    this.available -= this.chunkSize;
    return out;
  }
  process(inputs) {
    const input = inputs[0];
    if (!input || input.length === 0 || !input[0]) {
      return true;
    }
    const channel = input[0];
    for (let i = 0; i < channel.length; ++i) {
      this.pushSample(channel[i]);
    }
    while (this.available >= this.chunkSize) {
      const out = this.popChunk();
      this.port.postMessage({samples: out, dropped: this.dropped}, [out.buffer]);
      this.dropped = 0;
    }
    return true;
  }
}
registerProcessor('sherpa-ko-input-processor', SherpaKoInputProcessor);
`;
}

async function ensureAudioWorkletNode() {
  if (!audioCtx || !audioCtx.audioWorklet) {
    return false;
  }
  if (audioWorkletNode) {
    return true;
  }

  try {
    const blob = new Blob([getAudioWorkletCode()], {type: 'text/javascript'});
    audioWorkletModuleUrl = URL.createObjectURL(blob);
    await audioCtx.audioWorklet.addModule(audioWorkletModuleUrl);
    audioWorkletNode = new AudioWorkletNode(audioCtx, 'sherpa-ko-input-processor');
    audioWorkletNode.port.onmessage = function(event) {
      if (event.data && event.data.dropped) {
        inputPipelineDroppedFrames += event.data.dropped;
      }
      if (event.data && event.data.samples) {
        processInputSamples(new Float32Array(event.data.samples), 'audioWorklet');
      }
    };
    audioWorkletReady = true;
    return true;
  } catch (error) {
    console.warn('AudioWorklet setup failed; falling back to ScriptProcessor', error);
    audioWorkletReady = false;
    inputPipelineDroppedFrames += 1;
    return false;
  }
}

async function connectInputPipeline(sourceNode) {
  resetInputPipelineMetrics();
  inputPipelineState = tuning.inputPipeline;
  try {
    sourceNode.connect(recorder);
    recorder.connect(audioCtx.destination);
  } catch (error) {
    console.warn('ScriptProcessor connect failed', error);
  }

  if (tuning.inputPipeline !== 'audioWorklet') {
    inputPipelineState = 'scriptProcessor';
    return;
  }

  const ready = await ensureAudioWorkletNode();
  if (!ready) {
    inputPipelineState = 'scriptProcessor';
    return;
  }

  try {
    sourceNode.connect(audioWorkletNode);
    audioWorkletNode.connect(audioCtx.destination);
    inputPipelineState = 'audioWorklet';
  } catch (error) {
    console.warn('AudioWorklet connect failed; falling back to ScriptProcessor', error);
    inputPipelineState = 'scriptProcessor';
  }
}

function disconnectInputPipeline(sourceNode) {
  if (audioWorkletNode) {
    try {
      sourceNode.disconnect(audioWorkletNode);
    } catch (error) {
      console.warn('AudioWorklet source disconnect skipped', error);
    }
    try {
      audioWorkletNode.disconnect();
    } catch (error) {
      console.warn('AudioWorklet node disconnect skipped', error);
    }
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
        markFirstPartial(text, livePartialUpdatedAt);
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
    truePartialLatencyMs: lastUtterancePartialLatencyMs,
    firstPartialText: currentUtteranceFirstPartialText,
    speechStartAt: currentUtteranceSpeechStartAt,
    firstPartialAt: currentUtteranceFirstPartialAt,
    queuedAt: performance.now(),
  });
  resetLiveSpeechBuffer();
  resetPartialLatencyTracking();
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
    if (Number.isFinite(item.truePartialLatencyMs)) {
      line += `. PartialLatency: ${item.truePartialLatencyMs.toFixed(0)} ms`;
    }
    line += `. DSP: ${tuning.browserDsp}`;
    line += `. Pipeline: ${inputPipelineState}`;
    if (decoderFallbackActive) {
      line += `. DecoderFallback: yes`;
    }
    if (usedRedecode) {
      line += `. Retry: yes`;
    }
    if (usedLivePartialFallback) {
      line += `. Fallback: ${transcriptSource}`;
    }

    resultList.push(line);
    recordEvaluationEvent({
      eventType: 'final',
      text,
      durationSeconds: duration,
      truePartialLatencyMs: item.truePartialLatencyMs,
      livePartialText: item.livePartialText,
      onlinePartialText: item.onlinePartialText,
      firstPartialText: item.firstPartialText,
      decodeMs,
      realtimeRatio,
      queuedMs,
      sourceKind: item.sourceKind,
      transcriptSource,
      usedRedecode,
      usedLivePartialFallback,
      decoderFallback: decoderFallbackActive,
      droppedDecodeSegments,
      decodeQueueLength: decodeQueue.length,
      inputPipelineFrameCount,
      inputPipelineDroppedFrames,
      inputPipelineMaxQueueDepth,
      inputPipelineJitterAvgMs:
          inputPipelineJitterCount === 0 ? 0 : inputPipelineJitterTotalMs / inputPipelineJitterCount,
      inputPipelineJitterMaxMs,
      audioAllocationCount,
      audioStats: {...audioPreprocessStats},
      hotwordsHash: getHotwordsHash(),
    });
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
  resetPartialLatencyTracking();
  audioProcessFrameCount = 0;
  decodeQueue = [];
  lowConfidenceRedecodeCount = 0;
  emptyFinalCount = 0;
  finalSegmentCount = 0;
  vadResetCount = 0;
  decodeErrorCount = 0;
  droppedDecodeSegments = 0;
  resetInputPipelineMetrics();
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

PATCHED_RECOGNIZER_CONFIG_BLOCK = """  const hotwordsFile = syncHotwordsFile(Module);
  config = {
    decodingMethod: getDecoderMethod(),
    maxActivePaths: getOfflineMaxActivePaths(),
    hotwordsFile,
    hotwordsScore: tuning.hotwordsScore,
    modelConfig: {
      debug: 0,
      tokens: './tokens.txt',
      numThreads: getOfflineThreadCount(),
      modelType: fileExists('bpe.model') == 1 ? 'zipformer' : '',
      modelingUnit: fileExists('bpe.model') == 1 ? 'bpe' : 'cjkchar',
      bpeVocab: fileExists('bpe.model') == 1 ? './bpe.model' : '',
    },
  };
"""

INIT_OFFLINE_START_BLOCK = """function initOfflineRecognizer() {
"""

PATCHED_INIT_OFFLINE_START_BLOCK = """function initOfflineRecognizer() {
  recognizerState = 'loading';
  renderLayerStatus(true, 'offline recognizer loading');
  let config = null;
  try {
"""

INIT_OFFLINE_END_BLOCK = """  recognizer = new OfflineRecognizer(config, Module);
}
"""

PATCHED_INIT_OFFLINE_END_BLOCK = """  recognizer = new OfflineRecognizer(config, Module);
  recognizerState = 'ready';
  offlineDecoderMode = config.decodingMethod || 'default';
  decoderFallbackActive = false;
  renderLayerStatus(true, 'offline recognizer ready');
  } catch (error) {
    console.warn('offline recognizer init failed', error);
    recordDecoderInitDiagnostic(config, error, 'primary');
    if (config && config.decodingMethod !== 'greedy_search') {
      try {
        config.decodingMethod = 'greedy_search';
        config.maxActivePaths = 4;
        recognizer = new OfflineRecognizer(config, Module);
        recognizerState = 'ready';
        offlineDecoderMode = 'greedy_search fallback';
        decoderFallbackActive = true;
        recordDecoderInitDiagnostic(config, error, 'fallback');
        renderLayerStatus(true, 'offline recognizer fallback ready');
        return;
      } catch (fallbackError) {
        console.error('offline recognizer fallback init failed', fallbackError);
        recordDecoderInitDiagnostic(config, fallbackError, 'fallback-failed');
        error = fallbackError;
      }
    }
    recognizer = null;
    recognizerState = 'error';
    offlineDecoderMode = 'error';
    decoderFallbackActive = false;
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

      if (pendingRuntimeRecreate) {
        recreateRuntimeComponents('pending tuning applied');
      }
      await connectInputPipeline(mediaStream);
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
      resetPartialLatencyTracking();
      disconnectInputPipeline(mediaStream);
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
      processInputSamples(
          samples,
          'scriptProcessor',
          stream.getAudioTracks()[0]?.readyState || 'unknown');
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
    for old_marker in OLD_PATCH_MARKERS:
        if old_marker in text:
            raise ValueError(
                f"{path} was generated with an older patch. Run npm run setup to regenerate it."
            )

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


def self_test() -> None:
    required_state_tokens = [
        "baselineTuning",
        "ensureExperimentPanel",
        "ensureEvaluationPanel",
        "recordEvaluationEvent",
        "calculateCer",
        "getAudioWorkletCode",
        "processInputSamples",
        "syncHotwordsFile",
        "recordDecoderInitDiagnostic",
        "decoderFallbackActive",
        "browserDsp",
        "inputPipeline",
        "metricDefinitions",
        "makeMetricHeader",
        "makeMetricInfoIcon",
        "expectedKeywordsInput",
        "expectedCommandSelect",
        "commandPhrasesInput",
        "calculateKeywordMetrics",
        "calculateCommandMetrics",
        "predictCommand",
        "truePartialLatencyMs",
        "markFirstPartial",
        "slideControlAccuracy",
        "commandFalsePositiveRate",
    ]
    required_config_tokens = [
        "getDecoderMethod()",
        "getOfflineThreadCount()",
        "getOfflineMaxActivePaths()",
        "syncHotwordsFile(Module)",
        "hotwordsScore",
    ]
    required_audio_tokens = [
        "processInputSamples(",
        "scriptProcessor",
    ]

    missing = [
        token for token in required_state_tokens if token not in PATCHED_STATE_BLOCK
    ]
    missing.extend(
        token for token in required_config_tokens
        if token not in PATCHED_RECOGNIZER_CONFIG_BLOCK
    )
    missing.extend(
        token for token in required_audio_tokens if token not in PATCHED_AUDIO_SAMPLES_BLOCK
    )
    if missing:
        raise AssertionError(f"Missing VAD-ASR v15 patch tokens: {', '.join(missing)}")

    fixture = (
        DISPLAY_BLOCK
        + STATE_BLOCK
        + CLEAR_BLOCK
        + INIT_OFFLINE_START_BLOCK
        + RECOGNIZER_CONFIG_BLOCK
        + COHERE_MODEL_BLOCK
        + INIT_OFFLINE_END_BLOCK
        + RUNTIME_READY_BLOCK
        + VAD_INIT_BLOCK
        + CONSTRAINTS_BLOCK
        + MIC_READY_BLOCK
        + MIC_ERROR_BLOCK
        + AUDIO_SAMPLES_BLOCK
        + VAD_DETECTED_BLOCK
        + START_BLOCK
        + DECODE_BLOCK
        + STOP_BLOCK
        + STOP_BUTTONS_BLOCK
        + RENDER_BLOCK
    )
    patched = replace_once(fixture, DISPLAY_BLOCK, PATCHED_DISPLAY_BLOCK, "display block")
    patched = replace_once(patched, STATE_BLOCK, PATCHED_STATE_BLOCK, "state block")
    patched = replace_once(patched, CLEAR_BLOCK, PATCHED_CLEAR_BLOCK, "clear block")
    patched = replace_once(
        patched,
        RECOGNIZER_CONFIG_BLOCK,
        PATCHED_RECOGNIZER_CONFIG_BLOCK,
        "recognizer config",
    )
    patched = replace_once(
        patched,
        INIT_OFFLINE_START_BLOCK,
        PATCHED_INIT_OFFLINE_START_BLOCK,
        "offline recognizer start",
    )
    patched = replace_once(
        patched,
        INIT_OFFLINE_END_BLOCK,
        PATCHED_INIT_OFFLINE_END_BLOCK,
        "offline recognizer end",
    )
    patched = replace_once(patched, COHERE_MODEL_BLOCK, PATCHED_COHERE_MODEL_BLOCK, "cohere model")
    patched = replace_once(patched, RUNTIME_READY_BLOCK, PATCHED_RUNTIME_READY_BLOCK, "runtime ready")
    patched = replace_once(patched, VAD_INIT_BLOCK, PATCHED_VAD_INIT_BLOCK, "vad init")
    patched = replace_once(patched, CONSTRAINTS_BLOCK, PATCHED_CONSTRAINTS_BLOCK, "constraints")
    patched = replace_once(patched, MIC_READY_BLOCK, PATCHED_MIC_READY_BLOCK, "microphone ready")
    patched = replace_once(patched, MIC_ERROR_BLOCK, PATCHED_MIC_ERROR_BLOCK, "microphone error")
    patched = replace_once(patched, AUDIO_SAMPLES_BLOCK, PATCHED_AUDIO_SAMPLES_BLOCK, "audio samples")
    patched = replace_once(patched, VAD_DETECTED_BLOCK, PATCHED_VAD_DETECTED_BLOCK, "vad detected")
    patched = replace_once(patched, START_BLOCK, PATCHED_START_BLOCK, "start block")
    patched = replace_once(patched, DECODE_BLOCK, PATCHED_DECODE_BLOCK, "decode block")
    patched = replace_once(patched, STOP_BLOCK, PATCHED_STOP_BLOCK, "stop block")
    patched = replace_once(patched, STOP_BUTTONS_BLOCK, PATCHED_STOP_BUTTONS_BLOCK, "stop buttons")
    patched = patched.replace(RENDER_BLOCK, PATCHED_RENDER_BLOCK)
    if PATCH_MARKER not in patched:
        raise AssertionError("VAD-ASR smoke patch did not include patch marker")
    if "let config = null;" not in patched or "\n  config = {" not in patched:
        raise AssertionError("VAD-ASR smoke patch did not preserve offline config scope")
    print("patch_sherpa_app_vad_asr.py self-test passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if args.path is None:
        parser.error("path is required unless --self-test is used")
    patch(args.path)


if __name__ == "__main__":
    main()
