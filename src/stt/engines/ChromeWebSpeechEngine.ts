import type {
  SttEngine,
  SttEngineCapabilities,
  SttEngineId,
  SttEngineInitOptions,
  SttOnDeviceAvailability,
  SttRecognitionQuality,
  SttEngineStatus,
  SttResult,
} from '../core';

type SpeechRecognitionAvailability =
  | 'available'
  | 'downloadable'
  | 'downloading'
  | 'unavailable';

type SpeechRecognitionQuality = SttRecognitionQuality | 'conversation';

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

const createPackOptions = (
  language: string,
  quality: SttRecognitionQuality,
): SpeechRecognitionPackOptions => ({
  langs: [language],
  processLocally: true,
  quality,
});

const createAvailabilityMessage = (
  language: string,
  dictation: SttOnDeviceAvailability,
  command: SttOnDeviceAvailability,
) => {
  if (dictation === 'available') {
    return `${language} 온디바이스 dictation 언어팩을 사용할 수 있습니다.`;
  }

  if (dictation === 'downloadable') {
    return `${language} 온디바이스 dictation 언어팩을 설치할 수 있습니다.`;
  }

  if (dictation === 'downloading') {
    return `${language} 온디바이스 dictation 언어팩이 다운로드 중입니다.`;
  }

  if (dictation === 'unavailable') {
    return `현재 환경에서 ${language} 온디바이스 미지원`;
  }

  if (dictation === 'unsupported') {
    return '현재 브라우저는 SpeechRecognition.available() 기반 온디바이스 확인을 지원하지 않습니다.';
  }

  return `${language} 온디바이스 dictation 상태를 확인할 수 없습니다. command 상태: ${command}`;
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

  private capabilities: SttEngineCapabilities = {};

  private readonly resultCallbacks = new Set<(result: SttResult) => void>();

  private readonly statusCallbacks = new Set<(status: SttEngineStatus) => void>();

  private readonly errorCallbacks = new Set<(error: Error) => void>();

  private readonly capabilityCallbacks = new Set<(capabilities: SttEngineCapabilities) => void>();

  async init({ language, phrases = [] }: SttEngineInitOptions) {
    this.language = language;
    this.phrases = phrases;
    this.emitStatus('loading');

    const RecognitionConstructor = getSpeechRecognitionConstructor();

    if (!RecognitionConstructor) {
      throw createUnsupportedError();
    }

    const availability = await this.checkLocalAvailability(RecognitionConstructor, language);

    if (availability.dictation === 'downloadable') {
      throw new Error(`${language} 온디바이스 dictation 언어팩 설치가 필요합니다.`);
    }

    if (availability.dictation === 'downloading') {
      throw new Error(`${language} 온디바이스 dictation 언어팩이 다운로드 중입니다. 잠시 후 다시 확인해 주세요.`);
    }

    if (availability.dictation !== 'available') {
      throw new Error(createAvailabilityMessage(language, availability.dictation, availability.command));
    }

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

  getCapabilities(): SttEngineCapabilities {
    return this.capabilities;
  }

  onCapabilitiesChange(callback: (capabilities: SttEngineCapabilities) => void): void {
    this.capabilityCallbacks.add(callback);
  }

  async installLanguagePack({ language, phrases = [] }: SttEngineInitOptions): Promise<void> {
    this.language = language;
    this.phrases = phrases;
    this.emitStatus('loading');

    const RecognitionConstructor = getSpeechRecognitionConstructor();

    if (!RecognitionConstructor) {
      throw createUnsupportedError();
    }

    const availability = await this.checkLocalAvailability(RecognitionConstructor, language);

    if (availability.dictation === 'available') {
      this.recognition = this.createRecognition(RecognitionConstructor);
      this.emitStatus('ready');
      return;
    }

    if (availability.dictation !== 'downloadable') {
      throw new Error(createAvailabilityMessage(language, availability.dictation, availability.command));
    }

    if (!RecognitionConstructor.install) {
      throw new Error(`${language} 언어팩 설치 API를 사용할 수 없습니다.`);
    }

    const installed = await RecognitionConstructor.install(createPackOptions(language, 'dictation'));

    if (!installed) {
      await this.checkLocalAvailability(RecognitionConstructor, language);
      throw new Error(`${language} 온디바이스 dictation 언어팩 설치에 실패했습니다.`);
    }

    const recheckedAvailability = await this.checkLocalAvailability(RecognitionConstructor, language);

    if (recheckedAvailability.dictation !== 'available') {
      throw new Error(
        `${language} 언어팩 설치 후에도 dictation 상태가 ${recheckedAvailability.dictation}입니다.`,
      );
    }

    this.recognition = this.createRecognition(RecognitionConstructor);
    this.emitStatus('ready');
  }

  private async checkLocalAvailability(
    RecognitionConstructor: BrowserSpeechRecognitionConstructor,
    language: string,
  ): Promise<{
    dictation: SttOnDeviceAvailability;
    command: SttOnDeviceAvailability;
  }> {
    if (!RecognitionConstructor.available) {
      const availability = {
        dictation: 'unsupported' as const,
        command: 'unsupported' as const,
      };

      this.setCapabilities(language, availability.dictation, availability.command);
      return availability;
    }

    const [dictation, command] = await Promise.all([
      RecognitionConstructor.available(createPackOptions(language, 'dictation')),
      RecognitionConstructor.available(createPackOptions(language, 'command')),
    ]);

    this.setCapabilities(language, dictation, command);

    return { dictation, command };
  }

  private setCapabilities(
    language: string,
    dictation: SttOnDeviceAvailability,
    command: SttOnDeviceAvailability,
  ) {
    this.capabilities = {
      onDevice: {
        language,
        dictation,
        command,
        canInstall: dictation === 'downloadable',
        installQuality: dictation === 'downloadable' ? 'dictation' : undefined,
        message: createAvailabilityMessage(language, dictation, command),
        checkedAt: new Date().toISOString(),
      },
    };
    this.emitCapabilities(this.capabilities);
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
        processingMode: 'local',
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

  private emitCapabilities(capabilities: SttEngineCapabilities) {
    this.capabilityCallbacks.forEach((callback) => callback(capabilities));
  }
}
