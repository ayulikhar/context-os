import { useState, type CSSProperties } from 'react';
import { useLocalFlag } from '../hooks/useLocalFlag';
import { API_BASE, USE_MOCK, api } from '../services/api';
import type { HealthInfo } from '../types';

export default function Settings() {
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [testing, setTesting] = useState(false);
  const [, setGuideDismissed] = useLocalFlag('contextos.guide.dismissed');
  const [replayed, setReplayed] = useState(false);

  const test = async () => {
    if (USE_MOCK) return;
    setTesting(true);
    try {
      setHealth(await api.pingBackend());
    } finally {
      setTesting(false);
    }
  };
  const color = health?.status === 'ok' ? 'var(--ok)' : health?.status === 'error' ? 'var(--err)' : 'var(--warn)';

  return (
    <div className="page narrow">
      <header className="page-head rise"><h1>Settings</h1></header>

      <section className="card rise" style={{ '--i': 1 } as CSSProperties}>
        <h2>Backend</h2>
        <dl className="facts">
          <dt>Data</dt>
          <dd><span className="pill"><span className="dot" style={{ '--c': USE_MOCK ? 'var(--warn)' : 'var(--ok)' } as CSSProperties} />{USE_MOCK ? 'Sample data' : 'Your backend'}</span></dd>
          {USE_MOCK ? (
            <>
              <dt>Connection</dt>
              <dd><span className="note">Backend connection is disabled in this public demo. Your activity stays in this browser session and sample data is not shared with a personal account.</span></dd>
            </>
          ) : (
            <>
              <dt>API address</dt>
              <dd className="mono">{API_BASE}</dd>
              <dt>Connection</dt>
              <dd>
                {health && <span className="pill"><span className="dot" style={{ '--c': color } as CSSProperties} />{health.status === 'ok' ? 'Reachable' : 'Unreachable'}</span>}{' '}
                <button className="btn btn-sm" onClick={test} disabled={testing}>{testing ? 'Testing…' : 'Test connection'}</button>
                {health && <p className="note">{health.detail}</p>}
              </dd>
            </>
          )}
        </dl>
        {!USE_MOCK && <p className="note">Set VITE_USE_MOCK=false in frontend/.env.local to use your backend.</p>}
      </section>

      <section className="card rise" style={{ '--i': 2 } as CSSProperties}>
        <h2>Welcome guide</h2>
        <p className="note">Show the getting-started checklist on Home again.</p>
        <button className="btn btn-sm" onClick={() => { setGuideDismissed(false); setReplayed(true); }} disabled={replayed}>{replayed ? 'Done. See Home' : 'Show it again'}</button>
      </section>

      <section className="card rise" style={{ '--i': 3 } as CSSProperties}>
        <h2>Coming next</h2>
        <ul className="plain">
          <li><b>Meaning-based search.</b> Find a conversation by what it was about, not just the words in it.</li>
          <li><b>Importers.</b> ChatGPT, Claude and Gemini exports, with duplicate detection.</li>
          <li><b>Connect other tools.</b> Let your AI apps query this memory directly.</li>
        </ul>
      </section>
    </div>
  );
}
