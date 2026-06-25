import { useEffect, useRef, useState } from 'react';
import {
  SttController,
  type SttControllerSnapshot,
  type SttEngineId,
} from '../core';
import { ChromeWebSpeechEngine } from '../engines';

const orbitPhrases = [
  'Orbit',
  '발표 보조',
  '리허설',
  '핵심 키워드',
  '청중 질문',
  '슬라이드',
];

const createEmptySnapshot = (
  engineId: SttEngineId,
  language: string,
  errorMessage?: string,
): SttControllerSnapshot => ({
  engineId,
  language,
  phraseSetId: 'orbit-demo',
  status: errorMessage ? 'error' : 'idle',
  errorMessage,
  transcript: {
    partialText: '',
    finalText: '',
    fullText: '',
    finalSegments: [],
  },
  metrics: {
    errorCount: errorMessage ? 1 : 0,
  },
  logs: [],
  isLoaded: false,
});

const createController = (engineId: SttEngineId, language: string) => {
  if (engineId !== 'chrome-web-speech') {
    return undefined;
  }

  return new SttController({
    engine: new ChromeWebSpeechEngine(),
    language,
    phraseSetId: 'orbit-demo',
    phrases: orbitPhrases,
  });
};

type UseSttDemoControllerOptions = {
  selectedEngineId: SttEngineId;
  language: string;
};

export function useSttDemoController({
  selectedEngineId,
  language,
}: UseSttDemoControllerOptions) {
  const controllerRef = useRef<SttController | null>(null);
  const [snapshot, setSnapshot] = useState(() =>
    createEmptySnapshot(selectedEngineId, language),
  );

  useEffect(() => {
    const controller = createController(selectedEngineId, language);

    if (!controller) {
      controllerRef.current = null;
      setSnapshot(
        createEmptySnapshot(
          selectedEngineId,
          language,
          '선택한 엔진은 후속 작업에서 로컬 WASM 어댑터로 연결됩니다.',
        ),
      );

      return undefined;
    }

    controllerRef.current = controller;
    const unsubscribe = controller.subscribe(setSnapshot);

    return () => {
      unsubscribe();
      void controller.dispose();

      if (controllerRef.current === controller) {
        controllerRef.current = null;
      }
    };
  }, [selectedEngineId]);

  useEffect(() => {
    if (!controllerRef.current) {
      setSnapshot((currentSnapshot) => ({
        ...currentSnapshot,
        language,
      }));
      return;
    }

    controllerRef.current.setLanguage(language);
  }, [language]);

  return {
    snapshot,
    controlsDisabled: selectedEngineId !== 'chrome-web-speech',
    actions: {
      load: () => {
        void controllerRef.current?.load();
      },
      start: () => {
        void controllerRef.current?.start();
      },
      stop: () => {
        void controllerRef.current?.stop();
      },
      reset: () => {
        controllerRef.current?.reset();
      },
    },
  };
}
