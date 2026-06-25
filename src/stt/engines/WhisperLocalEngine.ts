import { LocalWasmSttEngine } from './LocalWasmSttEngine';

export class WhisperLocalEngine extends LocalWasmSttEngine {
  constructor() {
    super({
      id: 'whisper-local',
      label: 'Whisper local',
      workerScriptUrl: '/workers/whisper-local.worker.js',
      modelHint: 'tiny/base 계열 모델과 whisper.cpp WASM 또는 ONNX Runtime Web 선택이 필요합니다.',
      limitation: 'chunking, VAD, overlap 전략을 정한 뒤 활성화합니다.',
    });
  }
}
