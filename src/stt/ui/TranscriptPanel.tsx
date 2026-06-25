import type { TranscriptSnapshot } from '../core';

type TranscriptPanelProps = {
  transcript: TranscriptSnapshot;
};

const renderText = (text: string) => text || '-';

export function TranscriptPanel({ transcript }: TranscriptPanelProps) {
  return (
    <section className="panel transcript-panel" aria-labelledby="transcript-title">
      <div className="panel-heading">
        <h2 id="transcript-title">Transcript</h2>
        <span>{transcript.finalSegments.length} final segments</span>
      </div>

      <div className="transcript-stack">
        <article>
          <h3>Partial</h3>
          <p>{renderText(transcript.partialText)}</p>
        </article>
        <article>
          <h3>Final</h3>
          <p>{renderText(transcript.finalText)}</p>
        </article>
        <article>
          <h3>Full</h3>
          <p>{renderText(transcript.fullText)}</p>
        </article>
      </div>
    </section>
  );
}
