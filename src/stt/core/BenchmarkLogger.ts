import type { SttBenchmarkLog } from './SttEngine';

export class BenchmarkLogger {
  private logs: SttBenchmarkLog[] = [];

  add(log: SttBenchmarkLog) {
    this.logs = [...this.logs, log];

    return this.snapshot();
  }

  clear() {
    this.logs = [];

    return this.snapshot();
  }

  snapshot() {
    return [...this.logs];
  }
}
