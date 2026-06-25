import type { SttEngine, SttEngineId, SttEngineMeta } from '../core';
import { ChromeWebSpeechEngine } from './ChromeWebSpeechEngine';
import { SherpaOnnxWasmEngine } from './SherpaOnnxWasmEngine';
import { WhisperLocalEngine } from './WhisperLocalEngine';

export const sttEngineCatalog: SttEngineMeta[] = [
  {
    id: 'chrome-web-speech',
    label: 'Chrome Web Speech API',
    description: '브라우저 내장 SpeechRecognition 기반 실시간 인식',
    isAvailable: true,
    limitation: 'Chrome 온디바이스 언어팩에 의존하므로 ko-KR이 없으면 실패합니다.',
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
