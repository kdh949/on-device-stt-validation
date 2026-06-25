import { LocalWasmSttEngine } from './LocalWasmSttEngine';

export class SherpaOnnxWasmEngine extends LocalWasmSttEngine {
  constructor() {
    super({
      id: 'sherpa-onnx-wasm',
      label: 'Sherpa ONNX WASM',
      workerScriptUrl: '/workers/sherpa-onnx.worker.js',
      modelHint: '한국어 지원 모델, tokens, config 파일 선정이 필요합니다.',
      limitation: 'AudioWorklet PCM 입력과 sample rate 변환을 붙인 뒤 활성화합니다.',
    });
  }
}
