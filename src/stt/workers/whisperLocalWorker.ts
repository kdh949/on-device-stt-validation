import {
  env,
  pipeline,
  type AutomaticSpeechRecognitionOutput,
} from '@huggingface/transformers';

type WorkerInitMessage = {
  type: 'init';
  modelId: string;
  language: string;
};

type WorkerTranscribeMessage = {
  type: 'transcribe';
  samples: Float32Array;
  sampleRate: number;
  speechStartedAt?: number;
  speechEndedAt?: number;
};

type WorkerDisposeMessage = {
  type: 'dispose';
};

type WorkerMessage = WorkerInitMessage | WorkerTranscribeMessage | WorkerDisposeMessage;

type WorkerResponse =
  | { type: 'ready'; modelId: string }
  | {
      type: 'result';
      text: string;
      speechStartedAt?: number;
      speechEndedAt?: number;
    }
  | { type: 'error'; message: string };

type WhisperTranscriber = {
  (
    audio: Float32Array,
    options: {
      language: string;
      task: 'transcribe';
      chunk_length_s: number;
      stride_length_s: number;
    },
  ): Promise<AutomaticSpeechRecognitionOutput | AutomaticSpeechRecognitionOutput[]>;
  dispose(): Promise<void>;
};

const TARGET_SAMPLE_RATE = 16000;

env.allowLocalModels = false;

let transcriber: WhisperTranscriber | undefined;
let currentLanguage = 'korean';

const postResponse = (response: WorkerResponse) => {
  self.postMessage(response);
};

const normalizeLanguage = (language: string) => {
  const normalizedLanguage = language.toLowerCase();

  if (normalizedLanguage.startsWith('ko')) {
    return 'korean';
  }

  if (normalizedLanguage.startsWith('en')) {
    return 'english';
  }

  return normalizedLanguage;
};

const downsample = (
  samples: Float32Array,
  sourceSampleRate: number,
  targetSampleRate: number,
) => {
  if (sourceSampleRate === targetSampleRate) {
    return samples;
  }

  const ratio = sourceSampleRate / targetSampleRate;
  const newLength = Math.round(samples.length / ratio);
  const result = new Float32Array(newLength);

  for (let offset = 0; offset < newLength; offset += 1) {
    const start = Math.floor(offset * ratio);
    const end = Math.min(Math.floor((offset + 1) * ratio), samples.length);
    let sum = 0;

    for (let index = start; index < end; index += 1) {
      sum += samples[index];
    }

    result[offset] = sum / Math.max(1, end - start);
  }

  return result;
};

const getOutputText = (output: AutomaticSpeechRecognitionOutput | AutomaticSpeechRecognitionOutput[]) => {
  if (Array.isArray(output)) {
    return output.map((item) => item.text).join(' ').trim();
  }

  return output.text.trim();
};

self.onmessage = async (event: MessageEvent<WorkerMessage>) => {
  try {
    if (event.data.type === 'init') {
      currentLanguage = normalizeLanguage(event.data.language);
      transcriber = (await pipeline('automatic-speech-recognition', event.data.modelId, {
        dtype: 'q8',
      })) as WhisperTranscriber;
      postResponse({ type: 'ready', modelId: event.data.modelId });
      return;
    }

    if (event.data.type === 'dispose') {
      await transcriber?.dispose();
      transcriber = undefined;
      return;
    }

    if (!transcriber) {
      throw new Error('Whisper local 모델이 아직 로드되지 않았습니다.');
    }

    const audio = downsample(event.data.samples, event.data.sampleRate, TARGET_SAMPLE_RATE);
    const output = await transcriber(audio, {
      language: currentLanguage,
      task: 'transcribe',
      chunk_length_s: 30,
      stride_length_s: 5,
    });
    const text = getOutputText(output);

    if (text.length > 0) {
      postResponse({
        type: 'result',
        text,
        speechStartedAt: event.data.speechStartedAt,
        speechEndedAt: event.data.speechEndedAt,
      });
    }
  } catch (error) {
    const normalizedError = error instanceof Error ? error : new Error(String(error));

    postResponse({
      type: 'error',
      message: normalizedError.message,
    });
  }
};
