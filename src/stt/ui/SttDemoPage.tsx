import type {
  LatencyMetrics,
  SttBenchmarkLog,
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
  controlsDisabled?: boolean;
  onEngineChange: (engineId: SttEngineId) => void;
  onLanguageChange: (language: string) => void;
  onLoad: () => void;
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
  controlsDisabled = false,
  onEngineChange,
  onLanguageChange,
  onLoad,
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
          onLanguageChange={onLanguageChange}
          onLoad={onLoad}
          onStart={onStart}
          onStop={onStop}
          onReset={onReset}
        />

        <div className="dashboard-grid">
          <LatencyPanel
            status={status}
            errorMessage={errorMessage}
            metrics={metrics}
          />
          <TranscriptPanel transcript={transcript} />
        </div>

        <BenchmarkTable logs={logs} />
      </div>
    </main>
  );
}
