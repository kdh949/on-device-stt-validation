import type { SttEngineId } from '../core';
import { sttEngineCatalog } from '../engines';

type EngineSelectorProps = {
  selectedEngineId: SttEngineId;
  onEngineChange: (engineId: SttEngineId) => void;
};

export function EngineSelector({
  selectedEngineId,
  onEngineChange,
}: EngineSelectorProps) {
  const selectedEngine = sttEngineCatalog.find((engine) => engine.id === selectedEngineId);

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
          {sttEngineCatalog.map((engine) => (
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
