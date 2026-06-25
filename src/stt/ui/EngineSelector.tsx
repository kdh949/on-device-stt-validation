import type { SttEngineId, SttEngineMeta } from '../core';

export const engineOptions: SttEngineMeta[] = [
  {
    id: 'chrome-web-speech',
    label: 'Chrome Web Speech API',
    description: '브라우저 내장 SpeechRecognition 기반 실시간 인식',
    isAvailable: true,
    limitation: 'Chrome의 실험적 on-device SpeechRecognition 지원 여부에 따라 동작이 달라집니다.',
  },
  {
    id: 'sherpa-onnx-wasm',
    label: 'Sherpa ONNX WASM',
    description: 'WASM Worker와 로컬 모델 파일 기반 확장 대상',
    isAvailable: false,
    limitation: '모델과 WASM 패키지 선정 후 연동합니다.',
  },
  {
    id: 'whisper-local',
    label: 'Whisper local',
    description: 'whisper.cpp WASM 또는 ONNX Runtime Web 확장 대상',
    isAvailable: false,
    limitation: 'chunking, VAD, 모델 크기 결정 후 연동합니다.',
  },
];

type EngineSelectorProps = {
  selectedEngineId: SttEngineId;
  onEngineChange: (engineId: SttEngineId) => void;
};

export function EngineSelector({
  selectedEngineId,
  onEngineChange,
}: EngineSelectorProps) {
  const selectedEngine = engineOptions.find((engine) => engine.id === selectedEngineId);

  return (
    <section className="engine-band" aria-labelledby="engine-selector-title">
      <div>
        <h2 id="engine-selector-title">Engine</h2>
        <p>{selectedEngine?.description}</p>
      </div>

      <label className="field compact-field">
        <span>STT Engine</span>
        <select
          value={selectedEngineId}
          onChange={(event) => onEngineChange(event.target.value as SttEngineId)}
        >
          {engineOptions.map((engine) => (
            <option key={engine.id} value={engine.id}>
              {engine.label}
            </option>
          ))}
        </select>
      </label>

      {selectedEngine?.limitation ? (
        <div className="notice" role="status">
          {selectedEngine.limitation}
        </div>
      ) : null}
    </section>
  );
}
