import { useState, type ReactNode } from 'react';
import { Panel } from '../components/ui/Panel';
import { API_BASE, USE_MOCK, api } from '../services/api';
import type { HealthInfo } from '../types';

function Setting({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <div className="setting">
      <div className="setting-label"><b>{label}</b>{hint && <span>{hint}</span>}</div>
      {children}
    </div>
  );
}

export default function Settings() {
  const [compact, setCompact] = useState(document.documentElement.dataset.density === 'compact');
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [testing, setTesting] = useState(false);

  const toggleDensity = () => {
    const next = !compact;
    setCompact(next);
    if (next) document.documentElement.dataset.density = 'compact';
    else delete document.documentElement.dataset.density;
  };

  const test = async () => {
    setTesting(true);
    setHealth(await api.pingBackend());
    setTesting(false);
  };

  const color = health?.status === 'ok' ? 'var(--ok)' : health?.status === 'error' ? 'var(--err)' : 'var(--warn)';

  return (
    <div className="page" style={{ maxWidth: 760 }}>
      <Panel title="Interface" flush>
        <Setting label="Compact rows" hint="Tighter spacing in lists. Applies immediately.">
          <button className="switch" role="switch" aria-checked={compact} aria-label="Compact rows" onClick={toggleDensity} />
        </Setting>
      </Panel>

      <Panel title="Backend connection" flush>
        <Setting label="API base URL" hint="Set VITE_API_URL in .env.local to change.">
          <input className="field mono" value={API_BASE} readOnly aria-label="API base URL" />
        </Setting>
        <Setting label="Data mode" hint="Set VITE_USE_MOCK=false to use the FastAPI backend.">
          <span className="pill"><span className="dot" style={{ '--c': USE_MOCK ? 'var(--warn)' : 'var(--ok)' } as React.CSSProperties} />{USE_MOCK ? 'Mock data' : 'Live backend'}</span>
        </Setting>
        <Setting label="Status" hint={health?.detail ?? 'Not tested yet.'}>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            {health && <span className="pill"><span className="dot" style={{ '--c': color } as React.CSSProperties} />{health.status === 'ok' ? 'Reachable' : 'Unreachable'}</span>}
            <button className="btn btn-sm" onClick={test} disabled={testing}>{testing ? 'Testing' : 'Test connection'}</button>
          </div>
        </Setting>
      </Panel>

      <Panel title="Embeddings and retrieval" flush>
        <Setting label="Embedding provider" hint="Planned. Not connected to a backend yet.">
          <select className="field" disabled aria-label="Embedding provider" defaultValue="none"><option value="none">Not configured</option></select>
        </Setting>
        <Setting label="Embedding model" hint="Planned.">
          <input className="field" disabled placeholder="e.g. text-embedding-3-small" aria-label="Embedding model" />
        </Setting>
        <Setting label="Chunk size (tokens)" hint="Planned.">
          <input className="field" disabled placeholder="400" aria-label="Chunk size" />
        </Setting>
        <Setting label="Vector store" hint="PostgreSQL with pgvector. Planned.">
          <input className="field mono" disabled placeholder="postgresql://localhost:5432/contextos" aria-label="Database URL" />
        </Setting>
      </Panel>
    </div>
  );
}
