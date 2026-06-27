# sherpa-onnx WASM 한국어 테스트 작업 목록

## Tasks

- [x] 기존 Vite/React/Web Speech/Whisper 비교 앱 제거
- [x] sherpa-onnx WASM 한국어 모델 빌드 스크립트 작성
- [x] 생성된 WASM 데모 정적 서버 실행 스크립트 작성
- [x] 실행 방법 README 정리
- [x] 스크립트 문법 검증
- [x] CMake 미설치 환경에서 빌드가 이어지도록 로컬 도구 설치 처리
- [x] WASM pthread 실행을 위한 cross-origin isolation 정적 서버 구현
- [x] Clear 이후 다시 Start 가능한 녹음 상태 초기화 패치 구현
- [x] 연속 발화 인식을 위한 recognizer stream 재생성 패치 구현
- [x] 라이브 마이크 인식을 위한 recognizer stream 재사용 패치 구현
- [x] decode latency와 큐 상태 측정 및 backpressure 처리 구현
- [x] 진행 단계 표시와 정적 서버 캐시 무효화 구현
- [x] endpoint 독립 로컬 구간화로 다음 발화 준비 개선
- [x] 실시간 partial transcript 표시 개선
- [x] 정확도 우선 VAD 구간 final transcript 생성 구현
- [x] 한국어 모델 full precision 기본 패킹으로 정확도 우선 구성
- [x] 온디바이스 VAD와 offline 한국어 모델로 정확도 우선 구성 전환
- [x] VAD-ASR 발화 구간과 비동기 디코딩 흐름 개선
- [x] 온디바이스 streaming partial과 offline final 하이브리드 인식 구현
- [x] 온디바이스 STT 정확도 보정 레이어와 다국어 모델 확장 옵션 구현
- [x] 한국어 Zipformer BPE 토크나이저 설정 수정
- [x] 실시간 partial transcript 표시 상태 분리
- [x] 발화 중 rolling offline partial 디코딩 구현
- [x] 마이크 입력 기반 실시간 partial 디코딩 트리거 구현
- [x] 녹음 상태 진단과 AudioContext resume 처리 구현
- [x] 연속 발화를 위한 VAD reset과 디코딩 큐 보호 구현
- [x] recognizer 초기화 상태와 마이크 입력 진단 구현
- [x] offline recognizer greedy 초기화 안정화 구현
- [x] 한국어 발화 구간과 입력 전처리 정확도 튜닝 구현
- [x] 전체 발화 버퍼 기반 final 디코딩 구현
- [x] final/partial transcript 후보 선택 구현
- [x] README 최신 성능 개선 상태 정리
- [x] 브라우저 정량 평가 패널과 CER/CSV/JSON export 구현
- [x] 브라우저 실험 설정 패널과 URL/localStorage 튜닝 구현
- [x] DSP on/off A/B와 thread/profile 설정 구현
- [x] modified beam 초기화 진단과 hotword 후보 설정 구현
- [x] AudioWorklet 입력 파이프라인 선택 구현
- [x] partial latency, keyword recall, slide command 지표와 툴팁 구현

## 완료 기록

| Task | 커밋 메시지 | 검증 |
| --- | --- | --- |
| sherpa-onnx WASM 한국어 테스트 전환 | `feat: sherpa-onnx 한국어 WASM 테스트 환경 구현` | `npm run verify` 통과 |
| CMake 미설치 환경 보완 | `feat: sherpa-onnx WASM 빌드 자동 도구 설치 구현` | `npm run setup`, `npm run verify` 통과 |
| WASM 정적 서버 보완 | `feat: sherpa-onnx WASM 격리 헤더 서버 구현` | `npm run verify`, 브라우저 응답 헤더 확인 |
| Clear 이후 재시작 보완 | `feat: sherpa-onnx 녹음 재시작 안정화 구현` | `npm run verify`, 브라우저 Clear 후 Start 활성 상태 확인 |
| 연속 인식 보완 | `feat: sherpa-onnx 연속 인식 스트림 재생성 구현` | `npm run verify`, 브라우저 런타임 초기화 확인 |
| stream 재사용 보완 | `feat: sherpa-onnx 라이브 인식 스트림 재사용 구현` | `npm run verify`, JS 문법 검사 통과 |
| latency/backpressure 보완 | `feat: sherpa-onnx decode latency 측정 구현` | `npm run verify`, JS 문법 검사 통과 |
| 진행 단계 표시/캐시 보완 | `feat: sherpa-onnx 진행 단계 표시 구현` | `npm run verify`, 브라우저 단계 UI 확인 |
| endpoint 독립 구간화 보완 | `feat: sherpa-onnx 연속 발화 구간화 구현` | `npm run verify`, JS 문법 검사 통과 |
| 실시간 partial 표시 보완 | `feat: sherpa-onnx 실시간 transcript 표시 구현` | `npm run verify`, JS 문법 검사 통과 |
| 정확도 우선 final 보완 | `feat: sherpa-onnx 정확도 우선 인식 흐름 구현` | `npm run verify`, 브라우저 초기화 확인 |
| 한국어 모델 정확도 우선 구성 | `feat: sherpa-onnx 한국어 모델 정확도 우선 구성 구현` | `npm run verify`, full precision WASM 산출물 재빌드 확인 |
| 온디바이스 VAD/offline ASR 전환 | `feat: 온디바이스 한국어 STT 정확도 우선 구성 구현` | `npm run verify`, VAD-ASR WASM 산출물 재빌드 확인 |
| VAD-ASR 인식 흐름 보완 | `feat: 온디바이스 VAD-ASR 인식 안정화 구현` | `npm run verify`, VAD-ASR 패치 JS 문법 검사 통과 |
| 온디바이스 하이브리드 실시간 인식 | `feat: 온디바이스 실시간 부분 인식 구현` | `npm run verify`, hybrid VAD-ASR WASM 산출물 재빌드 확인 |
| 정확도 보정 레이어/다국어 확장 | `feat: 온디바이스 STT 정확도 보정 레이어 구현` | `npm run verify`, VAD-ASR 패치 JS 문법 검사 통과 |
| 한국어 BPE 토크나이저 보정 | `feat: 온디바이스 한국어 토크나이저 설정 구현` | `npm run verify`, VAD-ASR WASM 산출물 재패킹 확인 |
| 실시간 partial 표시 분리 | `feat: 온디바이스 실시간 한글 표시 구현` | `npm run verify`, VAD-ASR 패치 JS 문법 검사 통과 |
| rolling offline partial 디코딩 | `feat: 온디바이스 실시간 한글 디코딩 구현` | `npm run verify`, JS 문법 검사와 브라우저 로드 확인 |
| 마이크 입력 기반 partial 트리거 | `feat: 온디바이스 실시간 입력 감지 구현` | `npm run verify`, JS 문법 검사와 브라우저 로드 확인 |
| 녹음 상태 진단/AudioContext resume | `feat: 온디바이스 녹음 상태 진단 구현` | `npm run verify`, JS 문법 검사와 서버 JS 확인 |
| 연속 발화 reset/큐 보호 | `feat: 온디바이스 연속 발화 인식 구현` | `npm run verify`, JS 문법 검사와 생성 JS 확인 |
| recognizer/입력 진단 | `feat: 온디바이스 입력 진단 구현` | `npm run verify`, JS 문법 검사와 서버 JS 확인 |
| offline recognizer greedy 초기화 | `feat: 온디바이스 디코더 초기화 안정화 구현` | `npm run verify`, JS 문법 검사와 브라우저 recognizer ready 확인 |
| 한국어 발화 정확도 튜닝 | `feat: 온디바이스 한국어 인식 정확도 개선 구현` | `npm run verify`, JS 문법 검사와 브라우저 recognizer ready/fallback 확인 |
| 전체 발화 final 디코딩 | `feat: 온디바이스 전체 발화 디코딩 구현` | `npm run verify`, JS 문법 검사와 브라우저 recognizer ready/fallback 확인 |
| transcript 후보 선택 | `feat: 온디바이스 transcript 후보 선택 구현` | `npm run verify`, JS 문법 검사와 브라우저 recognizer ready/fallback 확인 |
| README 성능 개선 상태 정리 | `docs: 온디바이스 STT 성능 개선 상태를 정리` | 문서 변경 사항 확인 |
| 정량 평가/튜닝 패널 | 이번 변경 | `npm run verify`, v15 patch self-test 통과 |
| 평가 지표 툴팁 확장 | 이번 변경 | `npm run verify`, JS parser check 통과 |
