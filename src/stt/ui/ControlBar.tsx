import type { SttEngineStatus } from '../core';

type ControlBarProps = {
  language: string;
  status: SttEngineStatus;
  isLoaded: boolean;
  controlsDisabled?: boolean;
  canInstallLanguagePack?: boolean;
  onLanguageChange: (language: string) => void;
  onLoad: () => void;
  onInstallLanguagePack: () => void;
  onStart: () => void;
  onStop: () => void;
  onReset: () => void;
};

export function ControlBar({
  language,
  status,
  isLoaded,
  controlsDisabled = false,
  canInstallLanguagePack = false,
  onLanguageChange,
  onLoad,
  onInstallLanguagePack,
  onStart,
  onStop,
  onReset,
}: ControlBarProps) {
  const isBusy = status === 'loading';
  const isListening = status === 'listening';

  return (
    <section className="control-band" aria-label="STT 실행 제어">
      <label className="field">
        <span>Language</span>
        <input
          value={language}
          onChange={(event) => onLanguageChange(event.target.value)}
          disabled={isListening || isBusy}
        />
      </label>

      <div className="button-row">
        <button
          type="button"
          onClick={onLoad}
          disabled={controlsDisabled || isBusy || isListening}
        >
          모델/언어팩 로드
        </button>
        {canInstallLanguagePack ? (
          <button
            type="button"
            onClick={onInstallLanguagePack}
            disabled={controlsDisabled || isBusy || isListening}
          >
            언어팩 설치
          </button>
        ) : null}
        <button
          type="button"
          className="primary-button"
          onClick={onStart}
          disabled={controlsDisabled || isBusy || isListening}
        >
          {isLoaded ? '시작' : '로드 후 시작'}
        </button>
        <button
          type="button"
          onClick={onStop}
          disabled={controlsDisabled || !isListening}
        >
          중지
        </button>
        <button
          type="button"
          onClick={onReset}
          disabled={controlsDisabled || isBusy}
        >
          초기화
        </button>
      </div>
    </section>
  );
}
