import type {
  LatencyMetrics,
  SttBenchmarkLog,
  SttEngineCapabilities,
  SttEngineId,
  SttEngineStatus,
  TranscriptSnapshot,
} from '../core';
import { BenchmarkTable } from './BenchmarkTable';
import { ControlBar } from './ControlBar';
import { EngineSelector } from './EngineSelector';
import { LatencyPanel } from './LatencyPanel';
import { TranscriptPanel } from './TranscriptPanel';

type SttDemoPageProps = {
  selectedEngineId: SttEngineId;
  language: string;
  status: SttEngineStatus;
  isLoaded: boolean;
  transcript: TranscriptSnapshot;
  metrics: LatencyMetrics;
  logs: SttBenchmarkLog[];
  errorMessage?: string;
  capabilities: SttEngineCapabilities;
  controlsDisabled?: boolean;
  canInstallLanguagePack?: boolean;
  onEngineChange: (engineId: SttEngineId) => void;
  onLanguageChange: (language: string) => void;
  onLoad: () => void;
  onInstallLanguagePack: () => void;
  onStart: () => void;
  onStop: () => void;
  onReset: () => void;
};

export function SttDemoPage({
  selectedEngineId,
  language,
  status,
  isLoaded,
  transcript,
  metrics,
  logs,
  errorMessage,
  capabilities,
  controlsDisabled = false,
  canInstallLanguagePack = false,
  onEngineChange,
  onLanguageChange,
  onLoad,
  onInstallLanguagePack,
  onStart,
  onStop,
  onReset,
}: SttDemoPageProps) {
  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">Orbit STT Validation</p>
          <h1>온디바이스 STT 비교 데모</h1>
        </div>
      </header>

      <div className="workspace">
        <EngineSelector
          selectedEngineId={selectedEngineId}
          onEngineChange={onEngineChange}
        />

        <ControlBar
          language={language}
          status={status}
          isLoaded={isLoaded}
          controlsDisabled={controlsDisabled}
          canInstallLanguagePack={canInstallLanguagePack}
          onLanguageChange={onLanguageChange}
          onLoad={onLoad}
          onInstallLanguagePack={onInstallLanguagePack}
          onStart={onStart}
          onStop={onStop}
          onReset={onReset}
        />

        <div className="dashboard-grid">
          <LatencyPanel
            status={status}
            errorMessage={errorMessage}
            capabilities={capabilities}
            metrics={metrics}
          />
          <TranscriptPanel transcript={transcript} />
        </div>

        <BenchmarkTable logs={logs} />
      </div>
    </main>
  );
}
