export type SttEngineId =
  | 'chrome-web-speech'
  | 'sherpa-onnx-wasm'
  | 'whisper-local';

export type SttEngineStatus =
  | 'idle'
  | 'loading'
  | 'ready'
  | 'listening'
  | 'stopped'
  | 'error';

export type SttEngineInitOptions = {
  language: string;
  phrases?: string[];
};

export type SttRecognitionQuality = 'command' | 'dictation';

export type SttOnDeviceAvailability =
  | 'available'
  | 'downloadable'
  | 'downloading'
  | 'unavailable'
  | 'unsupported'
  | 'unknown';

export type SttEngineCapabilities = {
  onDevice?: {
    language: string;
    dictation: SttOnDeviceAvailability;
    command: SttOnDeviceAvailability;
    canInstall: boolean;
    installQuality?: SttRecognitionQuality;
    message: string;
    checkedAt: string;
  };
};

export type SttProcessingMode = 'local' | 'browser-default';

export type SttResult = {
  engineId: SttEngineId;
  text: string;
  isFinal: boolean;
  processingMode?: SttProcessingMode;
  confidence?: number;
  speechStartedAt?: number;
  speechEndedAt?: number;
  emittedAt: number;
  latencyMs?: number;
};

export type SttBenchmarkLog = {
  engineId: SttEngineId;
  language: string;
  phraseSetId: string;
  inputText?: string;
  transcript: string;
  isFinal: boolean;
  processingMode?: SttProcessingMode;
  initialLoadMs?: number;
  warmStartMs?: number;
  firstPartialLatencyMs?: number;
  finalLatencyMs?: number;
  endToEndLatencyMs?: number;
  modelSizeMB?: number;
  memoryUsageMB?: number;
  errorCount?: number;
  createdAt: string;
};

export type LatencyMetrics = {
  initialLoadMs?: number;
  warmStartMs?: number;
  firstPartialLatencyMs?: number;
  finalLatencyMs?: number;
  endToEndLatencyMs?: number;
  modelSizeMB?: number;
  memoryUsageMB?: number;
  errorCount: number;
};

export type SttEngineMeta = {
  id: SttEngineId;
  label: string;
  description: string;
  isAvailable: boolean;
  limitation?: string;
};

export interface SttEngine {
  id: SttEngineId;

  init(options: SttEngineInitOptions): Promise<void>;

  start(): Promise<void>;

  stop(): Promise<void>;

  dispose(): Promise<void>;

  onResult(callback: (result: SttResult) => void): void;

  onStatusChange(callback: (status: SttEngineStatus) => void): void;

  onError(callback: (error: Error) => void): void;

  getCapabilities?(): SttEngineCapabilities;

  onCapabilitiesChange?(callback: (capabilities: SttEngineCapabilities) => void): void;

  installLanguagePack?(options: SttEngineInitOptions): Promise<void>;
}
