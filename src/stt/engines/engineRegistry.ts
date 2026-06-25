import type { SttEngine, SttEngineId, SttEngineMeta } from '../core';
import { ChromeWebSpeechEngine } from './ChromeWebSpeechEngine';
import { SherpaOnnxWasmEngine } from './SherpaOnnxWasmEngine';
import { WhisperLocalEngine } from './WhisperLocalEngine';

export const sttEngineCatalog: SttEngineMeta[] = [
  {
    id: 'chrome-web-speech',
    label: 'Chrome Web Speech API',
    description: 'SpeechRecognition processLocally 기반 온디바이스 언어팩 검증',
    isAvailable: true,
    limitation: 'dictation/command 품질별 언어팩 가용성을 확인한 뒤 available 상태에서만 측정합니다.',
  },
  {
    id: 'sherpa-onnx-wasm',
    label: 'Sherpa ONNX WASM',
    description: 'WASM Worker와 로컬 모델 파일 기반 확장 대상',
    isAvailable: false,
    limitation: '한국어 모델, tokens, config, Worker 연결 후 활성화합니다.',
  },
  {
    id: 'whisper-local',
    label: 'Whisper local',
    description: 'Transformers.js Whisper WASM 기반 한국어/영어 로컬 인식',
    isAvailable: true,
    limitation: '최초 실행 시 브라우저가 Whisper 모델 파일을 내려받은 뒤 로컬에서 추론합니다.',
  },
];

export const getSttEngineMeta = (engineId: SttEngineId) =>
  sttEngineCatalog.find((engine) => engine.id === engineId);

export const isRunnableSttEngine = (engineId: SttEngineId) =>
  getSttEngineMeta(engineId)?.isAvailable ?? false;

export const createSttEngine = (engineId: SttEngineId): SttEngine => {
  switch (engineId) {
    case 'chrome-web-speech':
      return new ChromeWebSpeechEngine();
    case 'sherpa-onnx-wasm':
      return new SherpaOnnxWasmEngine();
    case 'whisper-local':
      return new WhisperLocalEngine();
  }
};
