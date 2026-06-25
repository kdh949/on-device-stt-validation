import type { LatencyMetrics, SttResult } from './SttEngine';

const getMemoryUsageMB = () => {
  const performanceWithMemory = performance as Performance & {
    memory?: { usedJSHeapSize: number };
  };

  if (!performanceWithMemory.memory) {
    return undefined;
  }

  return Math.round((performanceWithMemory.memory.usedJSHeapSize / 1024 / 1024) * 10) / 10;
};

const roundMs = (value: number) => Math.max(0, Math.round(value));

export class LatencyMeter {
  private initialLoadStartedAt?: number;

  private startRequestedAt?: number;

  private runStartedAt?: number;

  private metrics: LatencyMetrics = {
    errorCount: 0,
  };

  markInitialLoadStart(now = performance.now()) {
    this.initialLoadStartedAt = now;
  }

  markInitialLoadEnd(now = performance.now()) {
    if (this.initialLoadStartedAt === undefined) {
      return;
    }

    this.metrics = {
      ...this.metrics,
      initialLoadMs: roundMs(now - this.initialLoadStartedAt),
      memoryUsageMB: getMemoryUsageMB(),
    };
    this.initialLoadStartedAt = undefined;
  }

  markStartRequested(now = performance.now()) {
    this.startRequestedAt = now;
    this.runStartedAt = now;
    this.metrics = {
      ...this.metrics,
      warmStartMs: undefined,
      firstPartialLatencyMs: undefined,
      finalLatencyMs: undefined,
      endToEndLatencyMs: undefined,
      memoryUsageMB: getMemoryUsageMB(),
    };
  }

  markStartReady(now = performance.now()) {
    if (this.startRequestedAt === undefined) {
      return;
    }

    this.metrics = {
      ...this.metrics,
      warmStartMs: roundMs(now - this.startRequestedAt),
    };
  }

  recordResult(result: SttResult) {
    const speechStartedAt = result.speechStartedAt ?? this.runStartedAt;

    if (
      !result.isFinal &&
      this.metrics.firstPartialLatencyMs === undefined &&
      speechStartedAt !== undefined
    ) {
      this.metrics = {
        ...this.metrics,
        firstPartialLatencyMs: roundMs(result.emittedAt - speechStartedAt),
      };
    }

    if (result.isFinal) {
      const finalStart = result.speechEndedAt ?? speechStartedAt;

      this.metrics = {
        ...this.metrics,
        finalLatencyMs:
          finalStart === undefined ? undefined : roundMs(result.emittedAt - finalStart),
        endToEndLatencyMs:
          speechStartedAt === undefined ? undefined : roundMs(result.emittedAt - speechStartedAt),
        memoryUsageMB: getMemoryUsageMB(),
      };
    }
  }

  recordError() {
    this.metrics = {
      ...this.metrics,
      errorCount: this.metrics.errorCount + 1,
    };
  }

  resetRun() {
    this.startRequestedAt = undefined;
    this.runStartedAt = undefined;
    this.metrics = {
      ...this.metrics,
      warmStartMs: undefined,
      firstPartialLatencyMs: undefined,
      finalLatencyMs: undefined,
      endToEndLatencyMs: undefined,
    };
  }

  resetAll() {
    this.initialLoadStartedAt = undefined;
    this.startRequestedAt = undefined;
    this.runStartedAt = undefined;
    this.metrics = {
      errorCount: 0,
    };
  }

  snapshot(): LatencyMetrics {
    return { ...this.metrics };
  }
}
