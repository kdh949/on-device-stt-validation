# sherpa-onnx WASM 한국어 STT 테스트

이 저장소는 `sherpa-onnx`의 WebAssembly ASR 데모를 한국어 온디바이스 모델로 빌드하고 브라우저에서 테스트하기 위한 최소 래퍼입니다.
WASM pthread 실행에 필요한 `SharedArrayBuffer`를 사용할 수 있도록 `npm run start`는 COOP/COEP 헤더가 포함된 전용 정적 서버를 실행합니다.
마이크 음성은 외부 STT API로 전송하지 않고, 브라우저에 로드된 WASM 런타임과 로컬 모델 파일에서 처리합니다.

사용 모델:

- 기본값: `sherpa-onnx-zipformer-korean-2024-06-24`
- 정확도 우선: Silero VAD로 발화 구간을 자르고 offline Korean Zipformer로 인식
- 실시간 표시: int8 streaming Korean Zipformer로 partial transcript를 먼저 표시하고, VAD 구간은 offline 모델로 final 보정
- 정확도 보정: 입력 RMS 정규화, DC offset 제거, VAD 구간 padding, 낮은 확신 결과 재디코딩, decode/queue 상태 표시를 적용
- 최신 흐름: VAD segment만 final 입력으로 쓰지 않고, 마이크 입력 기반 `live-buffer`와 0.8초 pre-roll을 함께 사용해 발화 앞뒤가 잘리는 문제를 줄임
- 후보 선택: offline final, rolling offline partial, streaming partial 후보를 점수화해 긴 발화에서 지나치게 짧은 오답이 확정되는 경우를 완화
- 한국어 Zipformer는 SentencePiece/BPE 토크나이저(`bpe.model`)를 사용하므로 WASM 패킹 시 `tokens.txt`와 `bpe.model`을 함께 포함
- 기존 streaming 비교가 필요하면 `SHERPA_DEMO_MODE=streaming npm run setup` 사용
- 기본 빌드는 정확도 우선 `fp32` ONNX 파일을 사용

## 현재 상태

현재 기본 테스트 URL은 v15 정량 평가/튜닝 패치 기준입니다.

```text
http://127.0.0.1:6006/?v=quant-eval-v15
```

성능은 초기 VAD segment-only 방식보다 확실히 좋아졌습니다. 특히 `Source: live-buffer`가 표시되면 VAD가 잘라낸 짧은 조각 대신 실제 마이크 입력 버퍼를 final 디코딩에 사용한 것입니다. 결과 로그의 `Transcript:` 값은 최종 문장을 어떤 후보에서 선택했는지 보여줍니다.

```text
Source: live-buffer
Transcript: offline-final | live-partial | online-partial
Fallback: live-partial | online-partial
```

브라우저 상태 패널의 `decoder greedy_search fallback`은 현재 WASM 조합에서 `modified_beam_search` 초기화가 실패해 안정적인 `greedy_search`로 자동 복구됐다는 뜻입니다. 이 상태에서도 입력 버퍼링과 후보 선택 레이어 덕분에 체감 인식률은 개선됐지만, Chrome Web Speech API 수준의 한국어 정확도까지 보장되는 것은 아닙니다.

v15부터는 브라우저에 `실험 설정`과 `평가` 패널을 추가합니다. 정답 문장을 `Reference transcript`에 입력하면 final 결과마다 CER, normalized CER, edit distance, decode latency, RT ratio, fallback 여부, dropped segment, 현재 튜닝 snapshot을 기록합니다. `Expected keywords`, `Expected command`, `Command phrases`를 함께 입력하면 keyword recall, slide-control accuracy, command false positive rate도 계산합니다. 평가 로그는 JSON/CSV로 내보낼 수 있고, 같은 reference/test case끼리 요약 비교됩니다.

`실험 설정` 패널에서는 VAD threshold/silence/speech duration, live input RMS/peak, padding, partial interval, live buffer 길이, decode queue, DSP on/off, input pipeline, recognizer thread 수, decoder method, max active paths, hotword 후보를 조정할 수 있습니다. `Copy URL`은 현재 설정을 query parameter로 복사하므로 같은 조건을 다시 열 수 있습니다.

DSP A/B 테스트는 아래처럼 URL로도 지정할 수 있습니다.

```text
http://127.0.0.1:6006/?browser-dsp=on
http://127.0.0.1:6006/?browser-dsp=off
```

입력 파이프라인도 브라우저에서 `scriptProcessor`와 `audioWorklet`을 바꿔 비교할 수 있습니다.

```text
http://127.0.0.1:6006/?input-pipeline=audioWorklet
```

`modified_beam_search` 초기화 실패 시에는 config snapshot, 모델 파일 존재 여부, tokenizer/model family, exception message가 console과 평가 로그에 남습니다. 실패하면 기존처럼 `greedy_search`로 fallback하지만, 결과 로그에는 `decoderFallback=true`로 기록됩니다. Hotword 후보는 `modified_beam_search`가 성공하는 환경에서 contextual biasing 실험용으로 사용합니다.

평가 표의 지표명 옆 `i` 버튼에 마우스를 올리거나 키보드 focus를 주면 각 지표 설명, 평가 목적, 좋은 모델의 기준값을 볼 수 있습니다. 주요 기준은 다음과 같습니다.

- `CER`: 문자 오류율입니다. 조용한 환경의 한국어 명령/짧은 문장은 5-10% 이하가 목표입니다.
- `norm CER`: 띄어쓰기 영향을 줄인 문자 오류율입니다. 좋은 모델은 3-8% 이하가 목표입니다.
- `decode`, `RT`: final decode 시간과 실시간 배율입니다. 짧은 명령은 300-800ms 이하, RT는 1.0x 미만이 좋습니다.
- `partial latency`: 발화 시작부터 첫 partial 표시까지입니다. 300-700ms 이하가 좋고 1초 초과는 개선 대상입니다.
- `keyword recall`: 기대 키워드 보존율입니다. 제품명/사람 이름/도메인 단어는 90-95% 이상이 좋습니다.
- `slide acc`: 슬라이드 제어 명령 정답률입니다. 실제 조작 용도는 95% 이상이 좋습니다.
- `cmd FPR`: 명령이 아닌 발화를 명령으로 오인한 비율입니다. 1-2% 이하, 중요한 제어는 0%에 가까운 값이 좋습니다.

## 준비

Emscripten, `sherpa-onnx`, 한국어 모델, WASM 산출물은 저장소에 커밋하지 않습니다. 아래 명령이 `.sherpa-build/`에서 빌드하고 `public/sherpa-ko-wasm/`로 산출물을 복사합니다. 이 준비 단계에서는 모델 다운로드가 필요하지만, 실행 중 음성 인식은 온디바이스로 처리됩니다.

```bash
npm run setup
```

빌드 산출물은 수백 MB까지 커질 수 있고, 첫 실행에는 시간이 오래 걸립니다.
정확도보다 다운로드 크기와 CPU 부하를 줄이는 것이 더 중요하면 아래처럼 `int8` 조합으로 다시 빌드할 수 있습니다.

```bash
SHERPA_MODEL_PRECISION=int8 npm run setup
```

한국어와 영어를 같은 offline final 모델에서 테스트해야 하면 sherpa-onnx의 Cohere Transcribe 14개 언어 int8 모델을 선택할 수 있습니다. 이 모델은 `encoder.int8.onnx.data`가 약 2.5GB라 초기 다운로드와 브라우저 로딩이 훨씬 무겁습니다.

```bash
SHERPA_OFFLINE_MODEL_FAMILY=cohere SHERPA_SKIP_UPDATES=1 npm run setup
```

Cohere 모델로 빌드한 뒤에는 URL에 언어를 지정합니다.

```text
http://127.0.0.1:6006/?lang=ko
http://127.0.0.1:6006/?lang=en
```

이미 `.sherpa-build/`에 Emscripten과 sherpa-onnx가 준비되어 있고 네트워크 갱신 없이 현재 모델만 다시 패킹하려면 아래처럼 실행합니다.

```bash
SHERPA_SKIP_UPDATES=1 npm run setup
```

기존 streaming 모델을 비교용으로 다시 만들려면:

```bash
SHERPA_DEMO_MODE=streaming SHERPA_SKIP_UPDATES=1 npm run setup
```

## 실행

```bash
npm run start
```

브라우저에서 아래 주소를 엽니다.

```text
http://127.0.0.1:6006/
```

페이지에서 `Start`를 누르고 마이크 권한을 허용한 뒤 한국어로 말하면 됩니다.

테스트 시에는 결과 줄에서 아래 항목을 같이 확인합니다.

- `Source: live-buffer`: 전체 발화 버퍼가 final 입력으로 사용됨
- `vad/live 길이`: VAD 조각과 실제 live buffer 길이 비교
- `Transcript`: 최종 채택된 transcript 후보
- `Fallback`: offline final 대신 partial 후보가 채택된 경우 표시
- `DSP`, `Pipeline`, `DecoderFallback`: A/B 조건과 decoder fallback 여부
- 평가 패널의 `CER`, `norm CER`, `decode`, `RT`, `fallback`, `dropped`, `partial latency`, `keyword recall`, `slide acc`, `cmd FPR`: 설정별 정량 비교 지표

## 정리

생성된 빌드 워크스페이스와 WASM 데모 산출물을 지우려면:

```bash
npm run clean
```

## 참고

- sherpa-onnx WASM 빌드 문서: https://k2-fsa.github.io/sherpa/onnx/wasm/build.html
- sherpa-onnx 한국어 streaming Zipformer 모델: https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-transducer/zipformer-transducer-models.html#sherpa-onnx-streaming-zipformer-korean-2024-06-16-korean
- sherpa-onnx Cohere Transcribe 모델: https://k2-fsa.github.io/sherpa/onnx/cohere_transcribe/pretrained.html
