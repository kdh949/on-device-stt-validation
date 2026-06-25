import './App.css';

export function App() {
  return (
    <main className="app-shell">
      <header className="app-header">
        <h1>온디바이스 STT 비교 데모</h1>
        <p>
          Chrome Web Speech API, Sherpa ONNX WASM, Whisper local 후보를 같은
          화면과 같은 latency 기준으로 비교합니다.
        </p>
      </header>

      <section className="placeholder-panel" aria-labelledby="next-step-title">
        <h2 id="next-step-title">구현 예정 기능</h2>
        <ul>
          <li>공통 STT 엔진 인터페이스와 컨트롤러</li>
          <li>엔진 선택, 마이크 제어, transcript 표시 UI</li>
          <li>latency 측정과 benchmark log export</li>
        </ul>
      </section>
    </main>
  );
}
