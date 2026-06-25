import type {
  SttEngine,
  SttEngineId,
  SttEngineInitOptions,
  SttEngineStatus,
  SttResult,
} from '../core';

type SpeechRecognitionAvailability =
  | 'available'
  | 'downloadable'
  | 'downloading'
  | 'unavailable';

type SpeechRecognitionQuality = 'command' | 'dictation' | 'conversation';

type SpeechRecognitionPackOptions = {
  langs: string[];
  processLocally?: boolean;
  quality?: SpeechRecognitionQuality;
};

type BrowserSpeechRecognitionAlternative = {
  transcript: string;
  confidence?: number;
};

type BrowserSpeechRecognitionResult = {
  isFinal: boolean;
  length: number;
  [index: number]: BrowserSpeechRecognitionAlternative;
};

type BrowserSpeechRecognitionResultList = {
  length: number;
  [index: number]: BrowserSpeechRecognitionResult;
};

type BrowserSpeechRecognitionEvent = Event & {
  resultIndex: number;
  results: BrowserSpeechRecognitionResultList;
};

type BrowserSpeechRecognitionErrorEvent = Event & {
  error?: string;
  message?: string;
};

type BrowserSpeechRecognitionPhrase = {
  phrase: string;
  boost?: number;
};

type BrowserSpeechRecognition = EventTarget & {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  processLocally?: boolean;
  phrases?: BrowserSpeechRecognitionPhrase[];
  onstart: ((event: Event) => void) | null;
  onend: ((event: Event) => void) | null;
  onspeechstart: ((event: Event) => void) | null;
  onspeechend: ((event: Event) => void) | null;
  onresult: ((event: BrowserSpeechRecognitionEvent) => void) | null;
  onerror: ((event: BrowserSpeechRecognitionErrorEvent) => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
};

type BrowserSpeechRecognitionConstructor = {
  new (): BrowserSpeechRecognition;
  available?: (
    options: SpeechRecognitionPackOptions,
  ) => Promise<SpeechRecognitionAvailability>;
  install?: (options: SpeechRecognitionPackOptions) => Promise<boolean>;
};

type WindowWithSpeechRecognition = Window & {
  SpeechRecognition?: BrowserSpeechRecognitionConstructor;
  webkitSpeechRecognition?: BrowserSpeechRecognitionConstructor;
};

const getSpeechRecognitionConstructor = () => {
  const speechWindow = window as WindowWithSpeechRecognition;

  return speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;
};

const createUnsupportedError = () =>
  new Error('이 브라우저는 SpeechRecognition API를 지원하지 않습니다. Chrome에서 실행해 주세요.');

const normalizeErrorMessage = (event: BrowserSpeechRecognitionErrorEvent) => {
  const reason = event.message || event.error || '알 수 없는 SpeechRecognition 오류';

  return `Chrome Web Speech 오류: ${reason}`;
};

export class ChromeWebSpeechEngine implements SttEngine {
  readonly id: SttEngineId = 'chrome-web-speech';

  private recognition?: BrowserSpeechRecognition;

  private language = 'ko-KR';

  private phrases: string[] = [];

  private startedAt?: number;

  private speechStartedAt?: number;

  private speechEndedAt?: number;

  private startResolve?: () => void;

  private startReject?: (error: Error) => void;

  private readonly resultCallbacks = new Set<(result: SttResult) => void>();

  private readonly statusCallbacks = new Set<(status: SttEngineStatus) => void>();

  private readonly errorCallbacks = new Set<(error: Error) => void>();

  async init({ language, phrases = [] }: SttEngineInitOptions) {
    this.language = language;
    this.phrases = phrases;
    this.emitStatus('loading');

    const RecognitionConstructor = getSpeechRecognitionConstructor();

    if (!RecognitionConstructor) {
      throw createUnsupportedError();
    }

    await this.ensureLocalLanguagePack(RecognitionConstructor, language);

    this.recognition = this.createRecognition(RecognitionConstructor);
    this.emitStatus('ready');
  }

  async start() {
    if (!this.recognition) {
      throw new Error('Chrome Web Speech 엔진이 초기화되지 않았습니다.');
    }

    this.startedAt = performance.now();
    this.speechStartedAt = undefined;
    this.speechEndedAt = undefined;

    await new Promise<void>((resolve, reject) => {
      this.startResolve = resolve;
      this.startReject = reject;

      try {
        this.recognition?.start();
      } catch (error) {
        const normalizedError = error instanceof Error ? error : new Error(String(error));
        this.clearPendingStart();
        reject(normalizedError);
      }
    });
  }

  async stop() {
    this.recognition?.stop();
  }

  async dispose() {
    this.clearPendingStart();
    this.recognition?.abort();
    this.recognition = undefined;
    this.startedAt = undefined;
    this.speechStartedAt = undefined;
    this.speechEndedAt = undefined;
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

  private async ensureLocalLanguagePack(
    RecognitionConstructor: BrowserSpeechRecognitionConstructor,
    language: string,
  ) {
    if (!RecognitionConstructor.available) {
      return;
    }

    const packOptions: SpeechRecognitionPackOptions = {
      langs: [language],
      processLocally: true,
      quality: 'dictation',
    };
    const availability = await RecognitionConstructor.available(packOptions);

    if (availability === 'available') {
      return;
    }

    if (availability === 'unavailable') {
      throw new Error(`${language} 온디바이스 음성 인식 언어팩을 사용할 수 없습니다.`);
    }

    if (!RecognitionConstructor.install) {
      throw new Error(`${language} 언어팩 설치 API를 사용할 수 없습니다.`);
    }

    const installed = await RecognitionConstructor.install(packOptions);

    if (!installed) {
      throw new Error(`${language} 온디바이스 음성 인식 언어팩 설치에 실패했습니다.`);
    }
  }

  private createRecognition(
    RecognitionConstructor: BrowserSpeechRecognitionConstructor,
  ) {
    const recognition = new RecognitionConstructor();

    recognition.lang = this.language;
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    if ('processLocally' in recognition) {
      recognition.processLocally = true;
    }

    if ('phrases' in recognition && this.phrases.length > 0) {
      recognition.phrases = this.phrases.map((phrase) => ({
        phrase,
        boost: 5,
      }));
    }

    recognition.onstart = () => {
      this.startResolve?.();
      this.clearPendingStart();
      this.emitStatus('listening');
    };

    recognition.onend = () => {
      this.emitStatus('stopped');
    };

    recognition.onspeechstart = () => {
      this.speechStartedAt = performance.now();
    };

    recognition.onspeechend = () => {
      this.speechEndedAt = performance.now();
    };

    recognition.onresult = (event) => {
      this.handleResultEvent(event);
    };

    recognition.onerror = (event) => {
      const error = new Error(normalizeErrorMessage(event));

      if (this.startReject) {
        this.startReject(error);
        this.clearPendingStart();
        return;
      }

      this.emitError(error);
      this.emitStatus('error');
    };

    return recognition;
  }

  private handleResultEvent(event: BrowserSpeechRecognitionEvent) {
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const result = event.results[index];
      const alternative = result[0];
      const emittedAt = performance.now();
      const text = alternative?.transcript.trim() ?? '';

      if (text.length === 0) {
        continue;
      }

      this.emitResult({
        engineId: this.id,
        text,
        isFinal: result.isFinal,
        confidence: alternative?.confidence,
        speechStartedAt: this.speechStartedAt ?? this.startedAt,
        speechEndedAt: result.isFinal ? this.speechEndedAt : undefined,
        emittedAt,
        latencyMs:
          this.speechStartedAt === undefined
            ? undefined
            : Math.max(0, Math.round(emittedAt - this.speechStartedAt)),
      });
    }
  }

  private clearPendingStart() {
    this.startResolve = undefined;
    this.startReject = undefined;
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
