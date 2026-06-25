import type { LatencyMetrics, SttEngineStatus } from '../core';

type LatencyPanelProps = {
  status: SttEngineStatus;
  errorMessage?: string;
  metrics: LatencyMetrics;
};

const formatMs = (value?: number) => (value === undefined ? '-' : `${value}ms`);
const formatMb = (value?: number) => (value === undefined ? '-' : `${value}MB`);

export function LatencyPanel({ status, errorMessage, metrics }: LatencyPanelProps) {
  return (
    <section className="panel latency-panel" aria-labelledby="latency-title">
      <div className="panel-heading">
        <h2 id="latency-title">Status & Latency</h2>
        <span className={`status-pill status-${status}`}>{status}</span>
      </div>

      {errorMessage ? <p className="error-message">{errorMessage}</p> : null}

      <dl className="metric-grid">
        <div>
          <dt>Initial Load</dt>
          <dd>{formatMs(metrics.initialLoadMs)}</dd>
        </div>
        <div>
          <dt>Warm Start</dt>
          <dd>{formatMs(metrics.warmStartMs)}</dd>
        </div>
        <div>
          <dt>First Partial</dt>
          <dd>{formatMs(metrics.firstPartialLatencyMs)}</dd>
        </div>
        <div>
          <dt>Final Latency</dt>
          <dd>{formatMs(metrics.finalLatencyMs)}</dd>
        </div>
        <div>
          <dt>End to End</dt>
          <dd>{formatMs(metrics.endToEndLatencyMs)}</dd>
        </div>
        <div>
          <dt>Memory</dt>
          <dd>{formatMb(metrics.memoryUsageMB)}</dd>
        </div>
        <div>
          <dt>Errors</dt>
          <dd>{metrics.errorCount}</dd>
        </div>
      </dl>
    </section>
  );
}
