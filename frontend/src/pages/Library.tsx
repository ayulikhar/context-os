import { useEffect, useMemo, useState, type CSSProperties } from 'react';
import { Link } from 'react-router-dom';
import { SourceBadge } from '../components/ui/SourceBadge';
import { EmptyState, ErrorState, LoadingRows } from '../components/ui/States';
import { useImport } from '../context/ImportContext';
import { useAsync } from '../hooks/useAsync';
import { fmtDate } from '../lib/format';
import { SOURCE_IDS, SOURCE_META } from '../lib/sources';
import { groupByMonth } from '../lib/timeline';
import { api } from '../services/api';
import type { Conversation, SourceId } from '../types';

const PAGE = 30;

export default function Library() {
  const { version, open } = useImport();
  const [source, setSource] = useState<SourceId | 'all'>('all');
  const [query, setQuery] = useState('');
  const filterSource = source === 'all' ? undefined : source;

  const first = useAsync(() => api.listConversations({ limit: PAGE, source: filterSource }), [source, version]);
  const [extra, setExtra] = useState<Conversation[]>([]);
  const [loadingMore, setLoadingMore] = useState(false);
  const [moreError, setMoreError] = useState<string | null>(null);
  useEffect(() => { setExtra([]); setMoreError(null); }, [source, version]);

  const loaded = useMemo(() => [...(first.data?.items ?? []), ...extra], [first.data, extra]);
  const total = first.data?.total ?? 0;
  const shown = useMemo(() => {
    const t = query.trim().toLowerCase();
    return t ? loaded.filter((c) => `${c.title} ${c.summary} ${c.tags.join(' ')}`.toLowerCase().includes(t)) : loaded;
  }, [loaded, query]);
  const groups = useMemo(() => groupByMonth(shown), [shown]);

  const loadMore = async () => {
    setLoadingMore(true);
    setMoreError(null);
    try {
      const page = await api.listConversations({ limit: PAGE, offset: loaded.length, source: filterSource });
      setExtra((e) => [...e, ...page.items]);
    } catch (e) {
      setMoreError((e as Error).message);
    } finally {
      setLoadingMore(false);
    }
  };

  return (
    <div className="page">
      <header className="page-head rise">
        <h1>Library</h1>
        <p className="lede">{first.data ? `${total} ${total === 1 ? 'conversation' : 'conversations'}` : 'Everything you have imported'}</p>
      </header>

      <div className="filters rise" style={{ '--i': 1 } as CSSProperties}>
        <input className="filter-input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filter by title or tag" aria-label="Filter conversations" />
        <div className="chips">
          <button className={`chip ${source === 'all' ? 'on' : ''}`} onClick={() => setSource('all')}>All</button>
          {SOURCE_IDS.map((s) => (
            <button key={s} className={`chip ${source === s ? 'on' : ''}`} onClick={() => setSource(s)}>{SOURCE_META[s].name}</button>
          ))}
        </div>
      </div>

      {first.error && <section className="card"><ErrorState error={first.error} onRetry={first.reload} /></section>}
      {first.loading && !first.data && <LoadingRows rows={7} />}

      {first.data && total === 0 && (
        <section className="card">
          <EmptyState title="Nothing here yet" action={<button className="btn btn-primary btn-sm" onClick={() => open()}>Import conversations</button>}>
            {source === 'all' ? 'Import an export from ChatGPT, Claude or Gemini to fill your library.' : `No ${SOURCE_META[source].name} conversations yet.`}
          </EmptyState>
        </section>
      )}

      {first.data && total > 0 && shown.length === 0 && (
        <section className="card"><EmptyState title="No matches">Nothing loaded matches “{query}”. {loaded.length < total && 'Load more conversations or clear the filter.'}</EmptyState></section>
      )}

      {groups.map((g) => (
        <section key={g.label} aria-label={g.label}>
          <h2 className="group-title">{g.label}</h2>
          <ul className="list">
            {g.items.map((c) => (
              <li key={c.id}>
                <Link to={`/library/${c.id}`} className="item tall">
                  <div className="item-main">
                    <span className="item-title">{c.title}</span>
                    {c.summary && <span className="item-sub">{c.summary}</span>}
                  </div>
                  <div className="item-meta"><SourceBadge source={c.source} /><span>{fmtDate(c.createdAt)}</span><span className="num">{c.messageCount} msgs</span></div>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ))}

      {first.data && loaded.length < total && (
        <div className="more">
          <button className="btn" onClick={loadMore} disabled={loadingMore}>{loadingMore ? 'Loading…' : `Show more (${total - loaded.length} left)`}</button>
          {moreError && <p className="msg-err" role="alert">{moreError}</p>}
        </div>
      )}
    </div>
  );
}
