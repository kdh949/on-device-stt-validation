import type { SttResult } from './SttEngine';

export type TranscriptSnapshot = {
  partialText: string;
  finalText: string;
  fullText: string;
  finalSegments: string[];
};

export class TranscriptStore {
  private partialText = '';

  private finalSegments: string[] = [];

  applyResult(result: SttResult): TranscriptSnapshot {
    const normalizedText = result.text.trim();

    if (result.isFinal) {
      this.partialText = '';

      if (normalizedText.length > 0) {
        this.finalSegments = [...this.finalSegments, normalizedText];
      }
    } else {
      this.partialText = normalizedText;
    }

    return this.snapshot();
  }

  reset(): TranscriptSnapshot {
    this.partialText = '';
    this.finalSegments = [];

    return this.snapshot();
  }

  snapshot(): TranscriptSnapshot {
    const finalText = this.finalSegments.join(' ');
    const fullText = [finalText, this.partialText]
      .filter((segment) => segment.length > 0)
      .join(' ');

    return {
      partialText: this.partialText,
      finalText,
      fullText,
      finalSegments: [...this.finalSegments],
    };
  }
}
