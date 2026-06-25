import type { SttBenchmarkLog } from '../core';
import { ExportActions } from './ExportActions';

type BenchmarkTableProps = {
  logs: SttBenchmarkLog[];
};

const formatMs = (value?: number) => (value === undefined ? '-' : `${value}ms`);

export function BenchmarkTable({ logs }: BenchmarkTableProps) {
  return (
    <section className="panel benchmark-panel" aria-labelledby="benchmark-title">
      <div className="panel-heading">
        <h2 id="benchmark-title">Benchmark Table</h2>
        <div className="benchmark-heading-actions">
          <span>{logs.length} runs</span>
          <ExportActions logs={logs} />
        </div>
      </div>

      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Engine</th>
              <th>Run</th>
              <th>Initial Load</th>
              <th>Warm Start</th>
              <th>First Partial</th>
              <th>Final Latency</th>
              <th>Mode</th>
              <th>Transcript</th>
              <th>Error</th>
            </tr>
          </thead>
          <tbody>
            {logs.length === 0 ? (
              <tr>
                <td colSpan={9} className="empty-cell">
                  아직 기록된 실행 결과가 없습니다.
                </td>
              </tr>
            ) : (
              logs.map((log, index) => (
                <tr key={`${log.engineId}-${log.createdAt}-${index}`}>
                  <td>{log.engineId}</td>
                  <td>{index + 1}</td>
                  <td>{formatMs(log.initialLoadMs)}</td>
                  <td>{formatMs(log.warmStartMs)}</td>
                  <td>{formatMs(log.firstPartialLatencyMs)}</td>
                  <td>{formatMs(log.finalLatencyMs)}</td>
                  <td>{log.processingMode ?? '-'}</td>
                  <td className="transcript-cell">{log.transcript}</td>
                  <td>{log.errorCount ? log.errorCount : '-'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
