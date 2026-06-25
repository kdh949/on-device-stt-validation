import type { SttBenchmarkLog } from './SttEngine';

type CsvValue = string | number | boolean | undefined;

const csvHeaders = [
  'run',
  'engineId',
  'language',
  'phraseSetId',
  'inputText',
  'transcript',
  'isFinal',
  'processingMode',
  'initialLoadMs',
  'warmStartMs',
  'firstPartialLatencyMs',
  'finalLatencyMs',
  'endToEndLatencyMs',
  'modelSizeMB',
  'memoryUsageMB',
  'errorCount',
  'createdAt',
] as const;

const escapeCsvValue = (value: CsvValue) => {
  if (value === undefined) {
    return '';
  }

  const stringValue = String(value);

  if (!/[",\n\r]/.test(stringValue)) {
    return stringValue;
  }

  return `"${stringValue.replaceAll('"', '""')}"`;
};

const toCsvRow = (log: SttBenchmarkLog, index: number) =>
  [
    index + 1,
    log.engineId,
    log.language,
    log.phraseSetId,
    log.inputText,
    log.transcript,
    log.isFinal,
    log.processingMode,
    log.initialLoadMs,
    log.warmStartMs,
    log.firstPartialLatencyMs,
    log.finalLatencyMs,
    log.endToEndLatencyMs,
    log.modelSizeMB,
    log.memoryUsageMB,
    log.errorCount,
    log.createdAt,
  ]
    .map(escapeCsvValue)
    .join(',');

export const benchmarkLogsToJson = (logs: SttBenchmarkLog[]) =>
  JSON.stringify(logs, null, 2);

export const benchmarkLogsToCsv = (logs: SttBenchmarkLog[]) =>
  [csvHeaders.join(','), ...logs.map(toCsvRow)].join('\n');

export const createBenchmarkFilename = (extension: 'json' | 'csv') => {
  const timestamp = new Date().toISOString().replaceAll(':', '-').replaceAll('.', '-');

  return `stt-benchmark-${timestamp}.${extension}`;
};

export const downloadTextFile = (filename: string, content: string, mimeType: string) => {
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');

  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
};
