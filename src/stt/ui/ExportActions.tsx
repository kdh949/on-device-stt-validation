import {
  benchmarkLogsToCsv,
  benchmarkLogsToJson,
  createBenchmarkFilename,
  downloadTextFile,
  type SttBenchmarkLog,
} from '../core';

type ExportActionsProps = {
  logs: SttBenchmarkLog[];
};

export function ExportActions({ logs }: ExportActionsProps) {
  const hasLogs = logs.length > 0;

  const downloadJson = () => {
    downloadTextFile(
      createBenchmarkFilename('json'),
      benchmarkLogsToJson(logs),
      'application/json',
    );
  };

  const downloadCsv = () => {
    downloadTextFile(
      createBenchmarkFilename('csv'),
      benchmarkLogsToCsv(logs),
      'text/csv',
    );
  };

  return (
    <div className="export-actions" aria-label="Benchmark export">
      <button type="button" onClick={downloadJson} disabled={!hasLogs}>
        JSON export
      </button>
      <button type="button" onClick={downloadCsv} disabled={!hasLogs}>
        CSV export
      </button>
    </div>
  );
}
