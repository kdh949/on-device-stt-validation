import type {
  SttEngine,
  SttEngineId,
  SttEngineInitOptions,
  SttEngineStatus,
  SttResult,
} from '../core';

type WhisperWorkerResponse =
  | { type: 'ready'; modelId: string }
  | {
      type: 'result';
      text: string;
      speechStartedAt?: number;
      speechEndedAt?: number;
    }
  | { type: 'error'; message: string };

const WHISPER_MODEL_ID = 'Xenova/whisper-tiny';
const FLUSH_INTERVAL_MS = 6000;
const MIN_CHUNK_SECONDS = 1;

const flattenBuffers = (buffers: Float32Array[]) => {
  const totalLength = buffers.reduce((sum, buffer) => sum + buffer.length, 0);
  const merged = new Float32Array(totalLength);
  let offset = 0;

  buffers.forEach((buffer) => {
    merged.set(buffer, offset);
    offset += buffer.length;
  });

  return merged;
};

export class WhisperLocalEngine implements SttEngine {
  readonly id: SttEngineId = 'whisper-local';

  private language = 'ko-KR';

  private worker?: Worker;

  private mediaStream?: MediaStream;

  private audioContext?: AudioContext;

  private sourceNode?: MediaStreamAudioSourceNode;

  private processorNode?: ScriptProcessorNode;

  private flushTimer?: number;

  private audioBuffers: Float32Array[] = [];

  private speechStartedAt?: number;

  private isWorkerBusy = false;

  private readonly resultCallbacks = new Set<(result: SttResult) => void>();

  private readonly statusCallbacks = new Set<(status: SttEngineStatus) => void>();

  private readonly errorCallbacks = new Set<(error: Error) => void>();

  async init({ language }: SttEngineInitOptions): Promise<void> {
    this.language = language;
    this.emitStatus('loading');
    await this.disposeWorker();
    this.worker = this.createWorker();

    await new Promise<void>((resolve, reject) => {
      const handleMessage = (event: MessageEvent<WhisperWorkerResponse>) => {
        if (event.data.type === 'ready') {
          cleanup();
          resolve();
        }

        if (event.data.type === 'error') {
          cleanup();
          reject(new Error(event.data.message));
        }
      };

      const handleError = (event: ErrorEvent) => {
        cleanup();
        reject(new Error(event.message));
      };

      const cleanup = () => {
        this.worker?.removeEventListener('message', handleMessage);
        this.worker?.removeEventListener('error', handleError);
      };

      this.worker?.addEventListener('message', handleMessage);
      this.worker?.addEventListener('error', handleError);
      this.worker?.postMessage({
        type: 'init',
        modelId: WHISPER_MODEL_ID,
        language,
      });
    });

    this.emitStatus('ready');
  }

  async start(): Promise<void> {
    if (!this.worker) {
      throw new Error('Whisper local 모델이 초기화되지 않았습니다.');
    }

    this.audioBuffers = [];
    this.speechStartedAt = performance.now();
    this.mediaStream = await navigator.mediaDevices.getUserMedia({
      audio: {
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
      },
    });
    this.audioContext = new AudioContext();
    this.sourceNode = this.audioContext.createMediaStreamSource(this.mediaStream);
    this.processorNode = this.audioContext.createScriptProcessor(4096, 1, 1);

    this.processorNode.onaudioprocess = (event) => {
      const input = event.inputBuffer.getChannelData(0);
      const output = event.outputBuffer.getChannelData(0);

      output.fill(0);
      this.audioBuffers.push(new Float32Array(input));
    };

    this.sourceNode.connect(this.processorNode);
    this.processorNode.connect(this.audioContext.destination);
    this.flushTimer = window.setInterval(() => {
      this.flushAudio(false);
    }, FLUSH_INTERVAL_MS);
    this.emitStatus('listening');
  }

  async stop(): Promise<void> {
    const speechEndedAt = performance.now();

    this.stopCapture();
    this.flushAudio(true, speechEndedAt);
    this.emitStatus('stopped');
  }

  async dispose(): Promise<void> {
    this.stopCapture();
    await this.disposeWorker();
    this.audioBuffers = [];
    this.speechStartedAt = undefined;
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

  private createWorker() {
    const worker = new Worker(new URL('../workers/whisperLocalWorker.ts', import.meta.url), {
      type: 'module',
    });

    worker.addEventListener('message', (event: MessageEvent<WhisperWorkerResponse>) => {
      if (event.data.type === 'result') {
        this.isWorkerBusy = false;
        this.emitResult({
          engineId: this.id,
          text: event.data.text,
          isFinal: true,
          processingMode: 'local',
          speechStartedAt: event.data.speechStartedAt ?? this.speechStartedAt,
          speechEndedAt: event.data.speechEndedAt,
          emittedAt: performance.now(),
        });

        if (this.audioBuffers.length > 0) {
          this.flushAudio(false);
        }
      }

      if (event.data.type === 'error') {
        this.isWorkerBusy = false;
        this.emitError(new Error(event.data.message));
        this.emitStatus('error');
      }
    });

    worker.addEventListener('error', (event) => {
      this.isWorkerBusy = false;
      this.emitError(new Error(event.message));
      this.emitStatus('error');
    });

    return worker;
  }

  private flushAudio(isFinal: boolean, speechEndedAt?: number) {
    if (!this.worker || this.isWorkerBusy || this.audioBuffers.length === 0) {
      return;
    }

    const sampleRate = this.audioContext?.sampleRate ?? 48000;
    const samples = flattenBuffers(this.audioBuffers);
    const durationSeconds = samples.length / sampleRate;

    if (!isFinal && durationSeconds < MIN_CHUNK_SECONDS) {
      return;
    }

    this.audioBuffers = [];
    this.isWorkerBusy = true;
    this.worker.postMessage(
      {
        type: 'transcribe',
        samples,
        sampleRate,
        speechStartedAt: this.speechStartedAt,
        speechEndedAt,
      },
      [samples.buffer],
    );
  }

  private stopCapture() {
    if (this.flushTimer !== undefined) {
      window.clearInterval(this.flushTimer);
      this.flushTimer = undefined;
    }

    this.processorNode?.disconnect();
    this.sourceNode?.disconnect();
    this.processorNode = undefined;
    this.sourceNode = undefined;
    void this.audioContext?.close();
    this.audioContext = undefined;
    this.mediaStream?.getTracks().forEach((track) => track.stop());
    this.mediaStream = undefined;
  }

  private async disposeWorker() {
    if (!this.worker) {
      return;
    }

    this.worker.postMessage({ type: 'dispose' });
    this.worker.terminate();
    this.worker = undefined;
    this.isWorkerBusy = false;
  }

  private emitResult(result: SttResult) {
    this.resultCallbacks.forEach((callback) => callback(result));
  }

  private emitStatus(status: SttEngineStatus) {
    this.statusCallbacks.forEach((callback) => callback(status));
  }

  private emitError(error: Error) {
    this.errorCallbacks.forEach((callback) => callback(error));
  }
}
