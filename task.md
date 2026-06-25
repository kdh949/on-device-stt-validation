# 온디바이스 STT 비교 데모 작업 목록

## 작업 진행 규칙

- 모든 작업은 `dev` 브랜치에서 진행한다.
- 기능 단위 작업을 마칠 때마다 이 파일의 체크박스를 갱신한다.
- 각 작업 완료 후 가능한 경우 `npm run build`를 실행한다.
- 커밋 메시지는 한국어 커밋 컨벤션을 따르고 기능 구현 커밋은 `feat: ... 구현` 형식을 사용한다.

## Tasks

- [x] `dev` 브랜치 생성 및 요구사항/작업 목록 문서 작성
- [x] Vite React TypeScript 앱 기반 구현
- [x] STT 공통 타입과 컨트롤러 구현
- [x] STT 비교 데모 화면 구현
- [x] Chrome Web Speech 엔진 구현
- [x] STT 벤치마크 결과 JSON/CSV 내보내기 구현
- [x] Sherpa/Whisper 로컬 STT 엔진 확장 구조 구현
- [x] Whisper local 한국어/영어 인식 엔진 구현
- [x] Web Speech API 언어팩 가용성 확인과 설치 흐름 구현

## 완료 기록

| Task | 커밋 메시지 | 검증 |
| --- | --- | --- |
| 문서 작성 | `docs: 온디바이스 STT 요구사항과 작업 목록을 정리` | 문서 파일 작성 확인 |
| 앱 기반 | `feat: STT 비교 데모 앱 기반 구현` | `npm run build` 통과 |
| 공통 코어 | `feat: STT 공통 제어 구조 구현` | `npm run build` 통과 |
| 데모 화면 | `feat: STT 비교 데모 화면 구현` | `npm run build` 통과 |
| Chrome 엔진 | `feat: Chrome Web Speech 엔진 구현` | `npm run build` 통과 |
| 결과 내보내기 | `feat: STT 벤치마크 결과 내보내기 구현` | `npm run build` 통과 |
| 로컬 엔진 확장 | `feat: 로컬 STT 엔진 확장 구조 구현` | `npm run build` 통과 |
| Whisper 다국어 인식 | `feat: Whisper 로컬 다국어 STT 엔진 구현` | `npm run build` 통과 |
| Web Speech 언어팩 흐름 | `feat: Web Speech 언어팩 설치 흐름 구현` | `npm run build` 통과 |
