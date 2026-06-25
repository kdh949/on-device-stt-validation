# 온디바이스 STT 비교 데모 기능 요구사항

## 1. 목적

발표 보조 플랫폼 Orbit에서 사용할 온디바이스 STT 후보를 동일한 조건에서 비교할 수 있는 웹 데모를 구현한다.

비교 대상은 다음 3가지다.

- Chrome Web Speech API `processLocally`
- Sherpa ONNX WASM
- Whisper local / whisper.cpp WASM / Whisper ONNX

사용자는 브라우저에서 마이크로 발화하고, 선택한 엔진의 실시간 인식 결과와 latency 지표를 같은 UI에서 확인할 수 있어야 한다.

## 2. 구현 방향

구현은 공통 파이프라인과 엔진 어댑터 교체 구조로 진행한다.

```txt
UI / Demo Page
  -> SttController
      -> 공통 상태 관리
      -> 공통 latency 측정
      -> 공통 transcript 표시
      -> 공통 benchmark log 저장
      -> SttEngine Adapter
          -> ChromeWebSpeechEngine
          -> SherpaOnnxWasmEngine
          -> WhisperLocalEngine
```

UI, 상태 관리, latency 측정, 로그 저장, 결과 비교 로직은 공통화하고 실제 STT 호출부만 엔진별로 독립 구현한다.

## 3. 엔진 요구사항

### Chrome Web Speech API

- `SpeechRecognition` 또는 `webkitSpeechRecognition`을 사용한다.
- `available({ langs: [language], processLocally: true, quality: 'dictation' })`를 먼저 실행한다.
- `quality: 'command'`도 추가로 확인해 화면에 기록한다.
- dictation 상태가 `available`이면 `processLocally = true`로 바로 측정한다.
- dictation 상태가 `downloadable`이면 자동 설치하지 않고 언어팩 설치 버튼을 표시한다.
- 설치 성공 후 dictation/command 가용성을 다시 확인한다.
- dictation 상태가 `unavailable`이면 `현재 환경에서 <language> 온디바이스 미지원`으로 기록한다.
- `interimResults = true`로 중간 결과를 표시한다.
- `continuous = true`로 연속 인식 테스트를 지원한다.
- 지원 브라우저가 아니거나 로컬 처리 API가 없으면 화면에 제한 사항을 표시한다.

### Sherpa ONNX WASM

- 브라우저에서 실행 가능한 WASM 기반 로컬 STT 엔진으로 연동할 수 있는 어댑터 구조를 제공한다.
- 실제 연동 시 모델 파일, tokens, config, Worker, 마이크 PCM 입력, sample rate 변환을 엔진 내부에서 처리한다.
- partial/final 결과는 공통 `SttResult` 이벤트로 변환한다.

### Whisper Local

- whisper.cpp WASM 또는 Whisper ONNX Runtime Web 방식으로 확장 가능한 어댑터 구조를 제공한다.
- 실제 연동 시 모델 크기, chunking, VAD, overlap 전략을 엔진 내부에서 처리한다.
- streaming 전용 모델이 아니므로 partial처럼 보이는 중간 결과는 엔진에서 공통 이벤트로 구성한다.
- 한국어(`ko-KR`)와 영어(`en-US`)는 최소 지원 언어로 다룬다.

## 4. 공통 기능 요구사항

### 엔진 선택

- 사용자는 화면에서 `Chrome Web Speech API`, `Sherpa ONNX WASM`, `Whisper local` 중 하나를 선택할 수 있다.
- 엔진을 바꿔도 UI와 측정 방식은 동일하게 유지한다.
- 아직 실제 연동되지 않은 엔진은 선택 가능하되 준비되지 않은 상태와 사유를 명확히 보여준다.

### 마이크 입력과 상태

- 브라우저에서 마이크 권한을 요청한다.
- 음성 입력 시작, 중지, 초기화 버튼을 제공한다.
- 엔진 상태는 다음 흐름을 기준으로 표시한다.

```txt
idle -> loading -> ready -> listening -> stopped
                         -> error
```

### 텍스트 표시

화면에서 다음 텍스트를 구분해서 보여준다.

- 현재 인식 중인 중간 텍스트
- 최종 확정 텍스트
- 전체 누적 transcript

### Latency 측정

공통 latency 측정 로직은 다음 지표를 다룬다.

| 지표 | 설명 |
| --- | --- |
| `initialLoadMs` | 모델, 언어팩, WASM 초기화 완료까지 걸린 시간 |
| `warmStartMs` | 이미 로딩된 상태에서 인식 시작까지 걸린 시간 |
| `firstPartialLatencyMs` | 인식 시작 기준 첫 텍스트 표시까지 걸린 시간 |
| `finalLatencyMs` | 최종 텍스트 확정까지 걸린 시간 |
| `endToEndLatencyMs` | 인식 시작부터 최종 텍스트 확정까지 걸린 시간 |
| `modelSizeMB` | 로딩한 모델 파일 크기, 측정 가능한 경우 |
| `memoryUsageMB` | 브라우저 메모리 사용량, 측정 가능한 경우 |
| `errorCount` | 인식 실패 또는 엔진 오류 횟수 |

### Benchmark 로그

각 테스트 결과는 배열 형태로 누적한다.

```ts
export type SttBenchmarkLog = {
  engineId: SttEngineId;
  language: string;
  phraseSetId: string;
  inputText?: string;
  transcript: string;
  isFinal: boolean;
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
```

### Export

- benchmark 로그는 JSON으로 내보낼 수 있다.
- benchmark 로그는 CSV로 내보낼 수 있다.
- CSV는 표 계산 도구에서 열 수 있도록 헤더와 행 값을 안정적으로 escape한다.

## 5. 공통 인터페이스

```ts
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

export type SttResult = {
  engineId: SttEngineId;
  text: string;
  isFinal: boolean;
  confidence?: number;
  speechStartedAt?: number;
  speechEndedAt?: number;
  emittedAt: number;
  latencyMs?: number;
};

export interface SttEngine {
  id: SttEngineId;

  init(options: {
    language: string;
    phrases?: string[];
  }): Promise<void>;

  start(): Promise<void>;

  stop(): Promise<void>;

  dispose(): Promise<void>;

  onResult(callback: (result: SttResult) => void): void;

  onStatusChange(callback: (status: SttEngineStatus) => void): void;

  onError(callback: (error: Error) => void): void;
}
```

## 6. 화면 요구사항

데모 화면은 다음 영역을 포함한다.

- 엔진 선택
- 언어 입력
- 모델/언어팩 로드 버튼
- 시작, 중지, 초기화 버튼
- 현재 상태와 오류 메시지
- latency 지표 패널
- partial transcript 패널
- final transcript 패널
- 전체 transcript 패널
- benchmark table
- JSON/CSV export 버튼

Benchmark table의 필수 컬럼은 다음과 같다.

| 컬럼 | 설명 |
| --- | --- |
| Engine | 사용한 STT 엔진 |
| Run | 테스트 회차 |
| Initial Load | 초기 로딩 시간 |
| Warm Start | 재시작 시간 |
| First Partial | 첫 텍스트 표시 latency |
| Final Latency | 최종 확정 latency |
| Transcript | 최종 인식 결과 |
| Error | 오류 여부 |

## 7. 테스트 시나리오

한국어 발표 상황을 가정한 문장을 사용한다.

1. 지금부터 Orbit의 발표 보조 기능을 설명드리겠습니다.
2. 이 그래프는 리허설 대비 실전 발표 시간이 줄어든 것을 보여줍니다.
3. 오른쪽 표를 보시면 누락된 핵심 키워드를 확인할 수 있습니다.
4. 청중 질문은 비슷한 내용끼리 자동으로 그룹화됩니다.
5. 발표자는 슬라이드 조작보다 말의 흐름에 집중할 수 있습니다.

각 엔진별로 같은 환경에서 동일 문장을 최소 3회 이상 테스트한다.

## 8. 완료 기준

- 3개 엔진 중 하나를 선택할 수 있다.
- 선택한 엔진으로 마이크 음성을 텍스트로 표시할 수 있다.
- 한국어와 영어 발화를 온디바이스 또는 로컬 모델로 인식할 수 있다.
- partial result와 final result를 구분해 표시할 수 있다.
- latency를 화면에 표시할 수 있다.
- 테스트 결과가 benchmark table에 누적된다.
- 결과를 JSON 또는 CSV로 export할 수 있다.
- 엔진을 바꿔도 UI 코드는 수정하지 않는다.
- Sherpa ONNX와 Whisper local은 실제 모델 연동 전까지 확장 가능한 어댑터와 명확한 미지원 안내를 제공한다.
