import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

function App() {
  const [workspace, setWorkspace] = useState(null);
  const [question, setQuestion] = useState('');
  const [submitted, setSubmitted] = useState('');
  const [result, setResult] = useState(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    fetch('/workspace')
      .then(response => {
        if (!response.ok) throw new Error();
        return response.json();
      })
      .then(setWorkspace)
      .catch(() => setError('Could not connect to Mantis. Refresh to retry.'));
  }, []);

  async function ask(value) {
    if (!value.trim() || pending) return;
    setPending(true);
    setSubmitted(value);
    setResult(null);
    setError('');
    try {
      const response = await fetch('/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: value }),
        signal: AbortSignal.timeout(30000),
      });
      if (!response.ok) throw new Error();
      setResult(await response.json());
    } catch {
      setError('The request did not complete. Try again.');
    } finally {
      setPending(false);
    }
  }

  const columns = Object.keys(result?.rows?.[0] ?? {});
  return (
    <main>
      <header><strong><span className="mark" aria-hidden="true">◆</span> MANTIS</strong><span>Commerce analytics</span></header>
      <section className="intro">
        <p className="eyebrow">SYNTHETIC COMMERCE DATA</p>
        <h1>Ask your<br />sales data<span>.</span></h1>
        <p>Explore completed orders, gross sales, and net revenue. Every query answer includes the rows behind it.</p>
      </section>
      <div className="workspace">
        <section className="panel input">
          <h2>New question</h2>
          {workspace?.demo ? <p className="mode">Local mode · Try a supported metric, optional grouping, and a month or ISO date.</p> : null}
          {workspace && (
            <form onSubmit={event => { event.preventDefault(); ask(question.trim()); }}>
              <label htmlFor="question">What would you like to know?</label>
              <textarea id="question" maxLength={500} value={question} onChange={event => setQuestion(event.target.value)} placeholder="Ask about sales, orders, or revenue…" />
              <button className="primary" disabled={!question.trim() || pending}>Run query <span aria-hidden="true">→</span></button>
            </form>
          )}
          {workspace && <div className="examples"><h3>Example questions</h3>
            {workspace.samples.map(sample => <button key={sample} disabled={pending} onClick={() => { setQuestion(sample); ask(sample); }}>{sample}<span aria-hidden="true">↗</span></button>)}
          </div>}
        </section>
        <section className="panel output" aria-busy={pending}>
          <h2>Query result</h2>
          {submitted && <p className="submitted">{submitted}</p>}
          <div aria-live="polite">
            {pending && <p>Running query…</p>}
            {error && <p className="error">{error}</p>}
            {!pending && !error && !result && <p className="empty">Run a question to see the answer, result rows, and SQL here.</p>}
            {result && <><p className={result.status === 'error' ? 'error' : 'answer'}>{result.answer}</p>
              {columns.length > 0 && <div className="table-wrap"><table><thead><tr>{columns.map(column => <th scope="col" key={column}>{column}</th>)}</tr></thead><tbody>{result.rows.map((row, index) => <tr key={index}>{columns.map(column => <td key={column}>{row[column] ?? '—'}</td>)}</tr>)}</tbody></table></div>}
              {result.sql && <details><summary>SQL and parameters</summary><pre>{result.sql}</pre><pre>{JSON.stringify(result.parameters)}</pre></details>}
              <p className="timing">{result.latency_ms} ms</p>
            </>}
          </div>
        </section>
      </div>
    </main>
  );
}

createRoot(document.getElementById('root')).render(<App />);
