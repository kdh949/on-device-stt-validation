import { useState } from 'react';
import './App.css';
import type { LatencyMetrics, SttBenchmarkLog, SttEngineId } from './stt/core';
import { SttDemoPage } from './stt/ui/SttDemoPage';

const emptyMetrics: LatencyMetrics = {
  errorCount: 0,
};

const emptyLogs: SttBenchmarkLog[] = [];

export function App() {
  const [selectedEngineId, setSelectedEngineId] =
    useState<SttEngineId>('chrome-web-speech');
  const [language, setLanguage] = useState('ko-KR');

  return (
    <SttDemoPage
      selectedEngineId={selectedEngineId}
      language={language}
      status="idle"
      isLoaded={false}
      transcript={{
        partialText: '',
        finalText: '',
        fullText: '',
        finalSegments: [],
      }}
      metrics={emptyMetrics}
      logs={emptyLogs}
      controlsDisabled
      onEngineChange={setSelectedEngineId}
      onLanguageChange={setLanguage}
      onLoad={() => undefined}
      onStart={() => undefined}
      onStop={() => undefined}
      onReset={() => undefined}
    />
  );
}
