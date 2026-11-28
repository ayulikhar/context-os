import { SourceBadge } from '../components/ui/SourceBadge';
import { ErrorState, LoadingRows } from '../components/ui/States';
import { useImport } from '../context/ImportContext';
import { useAsync } from '../hooks/useAsync';
import { fmtNum, relTime } from '../lib/format';
import { SOURCE_META } from '../lib/sources';
import { api } from '../services/api';
import type { SourceInfo, SourceStatus } from '../types';

const STATUS: Record<SourceStatus, { label: string; color: string }> = {
  imported: { label: 'Imported', color: 'var(--ok)' },
  importing: { label: 'Importing', color: 'var(--warn)' },
  not_connected: { label: 'Not connected', color: 'var(--faint)' },
  error: { label: 'Import failed', color: 'var(--err)' },
};

export default function Sources() {
  const { data, error, loading, reload } = useAsync(() => api.listSources(), []);
  const { open, jobs } = useImport();

  if (error) return <div className="panel"><ErrorState error={error} onRetry={reload} /></div>;
  if (loading && !data) return <div className="panel"><LoadingRows rows={4} /></div>;

  return (
    <div className="page">
      <p className="note">Export your history from each assistant, then import the file here. Imports are mocked until the backend endpoints exist.</p>
      <div className="cards">
        {data?.map((s) => <Card key={s.id} s={s} job={jobs[s.id]} onImport={() => open(s.id)} />)}
      </div>
    </div>
  );
}

function Card({ s, job, onImport }: { s: SourceInfo; job?: 'importing' | 'done' | 'error'; onImport: () => void }) {
  const status: SourceStatus = job === 'importing' ? 'importing' : job === 'error' ? 'error' : s.status;
  const st = STATUS[status];
  return (
    <article className="source-card" style={{ '--c': SOURCE_META[s.id].color } as React.CSSProperties}>
      <div className="row" style={{ padding: 0, justifyContent: 'space-between' }}>
        <h2><SourceBadge source={s.id} /></h2>
        <span className="pill"><span className="dot" style={{ '--c': st.color } as React.CSSProperties} />{st.label}</span>
      </div>
      <dl>
        <dt>Conversations</dt><dd className="num">{fmtNum(s.conversations)}</dd>
        <dt>Messages</dt><dd className="num">{fmtNum(s.messages)}</dd>
        <dt>Last import</dt><dd>{job === 'done' ? 'just now' : s.lastImport ? relTime(s.lastImport) : 'Never'}</dd>
      </dl>
      <p className="hint">Export from: {s.exportHint}. Import {s.fileHint}.</p>
      <div className="actions">
        <button className="btn btn-primary btn-sm" onClick={onImport} disabled={status === 'importing'}>
          {s.lastImport ? 'Import again' : 'Import file'}
        </button>
      </div>
    </article>
  );
}
