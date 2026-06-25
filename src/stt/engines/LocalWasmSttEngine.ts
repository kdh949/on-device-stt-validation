import type {
  SttEngine,
  SttEngineId,
  SttEngineInitOptions,
  SttEngineStatus,
  SttResult,
} from '../core';

export type LocalWasmWorkerCommand =
  | {
      type: 'init';
      language: string;
      phrases?: string[];
      modelPath?: string;
      tokensPath?: string;
      configPath?: string;
    }
  | { type: 'start' }
  | { type: 'audio-chunk'; samples: Float32Array; sampleRate: number }
  | { type: 'stop' }
  | { type: 'dispose' };

export type LocalWasmWorkerEvent =
  | { type: 'status'; status: SttEngineStatus }
  | { type: 'result'; result: SttResult }
  | { type: 'error'; message: string };

export type LocalWasmEngineConfig = {
  id: Extract<SttEngineId, 'sherpa-onnx-wasm' | 'whisper-local'>;
  label: string;
  workerScriptUrl: string;
  modelHint: string;
  limitation: string;
};

export class LocalWasmSttEngine implements SttEngine {
  readonly id: SttEngineId;

  private readonly config: LocalWasmEngineConfig;

  private readonly resultCallbacks = new Set<(result: SttResult) => void>();

  private readonly statusCallbacks = new Set<(status: SttEngineStatus) => void>();

  private readonly errorCallbacks = new Set<(error: Error) => void>();

  constructor(config: LocalWasmEngineConfig) {
    this.config = config;
    this.id = config.id;
  }

  async init(_options: SttEngineInitOptions): Promise<void> {
    this.emitStatus('loading');
    const error = new Error(this.createUnavailableMessage());

    this.emitError(error);
    this.emitStatus('error');
    throw error;
  }

  async start(): Promise<void> {
    throw new Error(this.createUnavailableMessage());
  }

  async stop(): Promise<void> {
    this.emitStatus('stopped');
  }

  async dispose(): Promise<void> {
    this.emitStatus('idle');
  }

  onResult(callback: (result: SttResult) => void): void {
    this.resultCallbacks.add(callback);
  }

  onStatusChange(callback: (status: SttEngineStatus) => void): void {
    this.statusCallbacks.add(callback);
  }

  onError(callback: (error: Error) => void): void {
    this.errorCallbacks.add(callback);
  }

  protected emitResult(result: SttResult) {
    this.resultCallbacks.forEach((callback) => callback(result));
  }

  protected emitStatus(status: SttEngineStatus) {
    this.statusCallbacks.forEach((callback) => callback(status));
  }

  protected emitError(error: Error) {
    this.errorCallbacks.forEach((callback) => callback(error));
  }

  private createUnavailableMessage() {
    return `${this.config.label}는 아직 모델과 Worker가 연결되지 않았습니다. ${this.config.modelHint} ${this.config.limitation} 예상 Worker: ${this.config.workerScriptUrl}`;
  }
}
