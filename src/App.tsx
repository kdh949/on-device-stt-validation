import { useState } from 'react';
import './App.css';
import type { SttEngineId } from './stt/core';
import { SttDemoPage } from './stt/ui/SttDemoPage';
import { useSttDemoController } from './stt/ui/useSttDemoController';

export function App() {
  const [selectedEngineId, setSelectedEngineId] =
    useState<SttEngineId>('chrome-web-speech');
  const [language, setLanguage] = useState('ko-KR');
  const { snapshot, controlsDisabled, canInstallLanguagePack, actions } = useSttDemoController({
    selectedEngineId,
    language,
  });

  return (
    <SttDemoPage
      selectedEngineId={selectedEngineId}
      language={language}
      status={snapshot.status}
      isLoaded={snapshot.isLoaded}
      transcript={snapshot.transcript}
      metrics={snapshot.metrics}
      logs={snapshot.logs}
      errorMessage={snapshot.errorMessage}
      capabilities={snapshot.capabilities}
      controlsDisabled={controlsDisabled}
      canInstallLanguagePack={canInstallLanguagePack}
      onEngineChange={setSelectedEngineId}
      onLanguageChange={setLanguage}
      onLoad={actions.load}
      onInstallLanguagePack={actions.installLanguagePack}
      onStart={actions.start}
      onStop={actions.stop}
      onReset={actions.reset}
    />
  );
}
