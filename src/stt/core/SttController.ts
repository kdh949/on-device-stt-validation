import { BenchmarkLogger } from './BenchmarkLogger';
import { LatencyMeter } from './LatencyMeter';
import type {
  LatencyMetrics,
  SttBenchmarkLog,
  SttEngine,
  SttEngineCapabilities,
  SttEngineId,
  SttEngineStatus,
  SttResult,
} from './SttEngine';
import { TranscriptStore, type TranscriptSnapshot } from './TranscriptStore';

export type SttControllerSnapshot = {
  engineId: SttEngineId;
  language: string;
  phraseSetId: string;
  status: SttEngineStatus;
  errorMessage?: string;
  transcript: TranscriptSnapshot;
  metrics: LatencyMetrics;
  logs: SttBenchmarkLog[];
  isLoaded: boolean;
  capabilities: SttEngineCapabilities;
};

export type SttControllerOptions = {
  engine: SttEngine;
  language?: string;
  phraseSetId?: string;
  phrases?: string[];
};

type Listener = (snapshot: SttControllerSnapshot) => void;

export class SttController {
  private engine: SttEngine;

  private language: string;

  private phraseSetId: string;

  private phrases: string[];

  private status: SttEngineStatus = 'idle';

  private errorMessage?: string;

  private isLoaded = false;

  private capabilities: SttEngineCapabilities = {};

  private readonly transcriptStore = new TranscriptStore();

  private readonly latencyMeter = new LatencyMeter();

  private readonly benchmarkLogger = new BenchmarkLogger();

  private readonly listeners = new Set<Listener>();

  constructor({ engine, language = 'ko-KR', phraseSetId = 'orbit-demo', phrases = [] }: SttControllerOptions) {
    this.engine = engine;
    this.language = language;
    this.phraseSetId = phraseSetId;
    this.phrases = phrases;
    this.bindEngineEvents(engine);
  }

  snapshot(): SttControllerSnapshot {
    return {
      engineId: this.engine.id,
      language: this.language,
      phraseSetId: this.phraseSetId,
      status: this.status,
      errorMessage: this.errorMessage,
      transcript: this.transcriptStore.snapshot(),
      metrics: this.latencyMeter.snapshot(),
      logs: this.benchmarkLogger.snapshot(),
      isLoaded: this.isLoaded,
      capabilities: this.capabilities,
    };
  }

  subscribe(listener: Listener) {
    this.listeners.add(listener);
    listener(this.snapshot());

    return () => {
      this.listeners.delete(listener);
    };
  }

  async setEngine(engine: SttEngine) {
    if (this.engine.id === engine.id) {
      return;
    }

    await this.engine.dispose();
    this.engine = engine;
    this.bindEngineEvents(engine);
    this.isLoaded = false;
    this.status = 'idle';
    this.errorMessage = undefined;
    this.transcriptStore.reset();
    this.latencyMeter.resetAll();
    this.capabilities = engine.getCapabilities?.() ?? {};
    this.notify();
  }

  setLanguage(language: string) {
    this.language = language;
    this.isLoaded = false;
    this.notify();
  }

  setPhrases(phrases: string[]) {
    this.phrases = phrases;
    this.isLoaded = false;
    this.notify();
  }

  async load() {
    this.errorMessage = undefined;
    this.setStatus('loading');
    this.latencyMeter.markInitialLoadStart();

    try {
      await this.engine.init({
        language: this.language,
        phrases: this.phrases,
      });
      this.capabilities = this.engine.getCapabilities?.() ?? this.capabilities;
      this.latencyMeter.markInitialLoadEnd();
      this.isLoaded = true;
      this.setStatus('ready');
    } catch (error) {
      this.handleError(error);
    }
  }

  async start() {
    if (!this.isLoaded) {
      await this.load();

      if (!this.isLoaded) {
        return;
      }
    }

    this.errorMessage = undefined;
    this.transcriptStore.reset();
    this.latencyMeter.markStartRequested();
    this.notify();

    try {
      await this.engine.start();
      this.latencyMeter.markStartReady();
      this.setStatus('listening');
    } catch (error) {
      this.handleError(error);
    }
  }

  async stop() {
    try {
      await this.engine.stop();
      this.setStatus('stopped');
    } catch (error) {
      this.handleError(error);
    }
  }

  async installLanguagePack() {
    if (!this.engine.installLanguagePack) {
      this.handleError(new Error('선택한 엔진은 언어팩 설치를 지원하지 않습니다.'));
      return;
    }

    this.errorMessage = undefined;
    this.setStatus('loading');
    this.latencyMeter.markInitialLoadStart();

    try {
      await this.engine.installLanguagePack({
        language: this.language,
        phrases: this.phrases,
      });
      this.capabilities = this.engine.getCapabilities?.() ?? this.capabilities;
      this.latencyMeter.markInitialLoadEnd();
      this.isLoaded = true;
      this.setStatus('ready');
    } catch (error) {
      this.handleError(error);
    }
  }

  reset() {
    this.errorMessage = undefined;
    this.transcriptStore.reset();
    this.latencyMeter.resetRun();
    this.benchmarkLogger.clear();
    this.notify();
  }

  async dispose() {
    await this.engine.dispose();
    this.listeners.clear();
  }

  private bindEngineEvents(engine: SttEngine) {
    engine.onStatusChange((status) => {
      this.status = status;
      this.notify();
    });
    engine.onResult((result) => this.handleResult(result));
    engine.onError((error) => this.handleError(error));
    engine.onCapabilitiesChange?.((capabilities) => {
      this.capabilities = capabilities;
      this.notify();
    });
    this.capabilities = engine.getCapabilities?.() ?? {};
  }

  private handleResult(result: SttResult) {
    this.transcriptStore.applyResult(result);
    this.latencyMeter.recordResult(result);

    if (result.isFinal) {
      this.benchmarkLogger.add({
        engineId: result.engineId,
        language: this.language,
        phraseSetId: this.phraseSetId,
        transcript: result.text,
        isFinal: result.isFinal,
        processingMode: result.processingMode,
        ...this.latencyMeter.snapshot(),
        createdAt: new Date().toISOString(),
      });
    }

    this.notify();
  }

  private handleError(error: unknown) {
    const normalizedError = error instanceof Error ? error : new Error(String(error));

    this.errorMessage = normalizedError.message;
    this.capabilities = this.engine.getCapabilities?.() ?? this.capabilities;
    this.latencyMeter.recordError();
    this.setStatus('error');
  }

  private setStatus(status: SttEngineStatus) {
    this.status = status;
    this.notify();
  }

  private notify() {
    const snapshot = this.snapshot();

    this.listeners.forEach((listener) => {
      listener(snapshot);
    });
  }
}
