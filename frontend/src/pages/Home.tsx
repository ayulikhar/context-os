import { useMemo, type CSSProperties } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { Donut } from '../components/charts/Donut';
import { MonthlyBars } from '../components/charts/MonthlyBars';
import { GettingStarted } from '../components/home/GettingStarted';
import { Resurface } from '../components/home/Resurface';
import { Welcome } from '../components/home/Welcome';
import { Chips, SearchBox } from '../components/SearchBox';
import { SourceBadge } from '../components/ui/SourceBadge';
import { EmptyState, ErrorState, LoadingRows } from '../components/ui/States';
import { useImport } from '../context/ImportContext';
import { SUGGESTED_QUERIES } from '../data/mock';
import { useAsync } from '../hooks/useAsync';
import { useCountUp } from '../hooks/useCountUp';
import { useLocalFlag } from '../hooks/useLocalFlag';
import { fmtNum, greeting, relTime, fmtDate } from '../lib/format';
import { SOURCE_META } from '../lib/sources';
import { highlight } from '../lib/text';
import { monthlyCounts } from '../lib/timeline';
import { api } from '../services/api';
import type { OverviewData } from '../types';

export default function Home() {
  const [params, setParams] = useSearchParams();
  const q = params.get('q')?.trim() ?? '';
  const location = useLocation();
  const focusKey = (location.state as { focus?: number } | null)?.focus;
  const { version, open } = useImport();
  const overview = useAsync(() => api.getOverview(), [version]);
  const [searched, setSearched] = useLocalFlag('contextos.searched');
  const [dismissed, setDismissed] = useLocalFlag('contextos.guide.dismissed');

  const run = (next: string) => {
    setSearched(true);
    setParams({ q: next });
  };

  if (overview.error) return <div className="page"><ErrorState error={overview.error} onRetry={overview.reload} /></div>;
  if (!overview.data) return <div className="page"><LoadingRows rows={5} /></div>;
  const o = overview.data;
  if (o.stats.conversations === 0) return <Welcome onImport={() => open()} />;

  return (
    <div className="page">
      <section className="hero">
        {!q && (
          <>
            <h1 className="rise">{greeting()}.</h1>
            <p className="lede rise" style={{ '--i': 1 } as CSSProperties}>What would you like to remember?</p>
          </>
        )}
        <div className="rise" style={{ '--i': 2 } as CSSProperties}>
          <SearchBox key={q} initial={q} autoFocus={!q} focusKey={focusKey} prompts={SUGGESTED_QUERIES} onSubmit={run} />
        </div>
        {!q && <div className="rise" style={{ '--i': 3 } as CSSProperties}><Chips items={SUGGESTED_QUERIES.slice(0, 4)} onPick={run} /></div>}
      </section>

      {q ? (
        <Results q={q} onClear={() => setParams({})} />
      ) : (
        <Dashboard
          o={o}
          searched={searched}
          dismissed={dismissed}
          onDismiss={() => setDismissed(true)}
          onImport={() => open()}
        />
      )}
    </div>
  );
}

/* ---------------------------------------------------------------- search results */
function Results({ q, onClear }: { q: string; onClear: () => void }) {
  const { data, error, loading, reload } = useAsync(() => api.searchMemory(q), [q]);
  if (error) return <section className="card"><ErrorState error={error} onRetry={reload} /></section>;
  if (loading || !data) return <section className="card"><LoadingRows rows={4} /></section>;
  if (data.length === 0) {
    return (
      <section className="card">
        <EmptyState title={`Nothing found for “${q}”`} action={<button className="btn btn-sm" onClick={onClear}>Clear search</button>}>
          Try fewer or different words. Matching uses keywords for now.
        </EmptyState>
      </section>
    );
  }
  return (
    <section aria-label="Search results">
      <div className="results-head">
        <p className="num">{data.length} {data.length === 1 ? 'conversation' : 'conversations'} mention “{q}”</p>
        <button className="btn btn-ghost btn-sm" onClick={onClear}>Clear</button>
      </div>
      <div className="results">
        {data.map((r, i) => (
          <Link
            key={r.id}
            className="result rise"
            style={{ '--i': Math.min(i, 8) } as CSSProperties}
            to={`/library/${r.conversationId}?q=${encodeURIComponent(q)}&m=${r.messageIndex}`}
          >
            <h3>{r.title}</h3>
            <p className="snippet">{highlight(r.snippet, q)}</p>
            <div className="meta"><SourceBadge source={r.source} /><span>{fmtDate(r.date)}</span><span className="num">message {r.messageIndex}</span></div>
          </Link>
        ))}
      </div>
      <p className="note footnote">Matching uses keywords for now. Meaning-based search arrives with embeddings.</p>
    </section>
  );
}

/* ---------------------------------------------------------------- dashboard */
function Stat({ value, label }: { value: number; label: string }) {
  const shown = useCountUp(value);
  return <div className="stat"><b className="num">{fmtNum(shown)}</b><span>{label}</span></div>;
}

interface DashboardProps {
  o: OverviewData;
  searched: boolean;
  dismissed: boolean;
  onDismiss: () => void;
  onImport: () => void;
}

function Dashboard({ o, searched, dismissed, onDismiss, onImport }: DashboardProps) {
  const { version } = useImport();
  const history = useAsync(() => api.listConversations({ limit: 200 }), [version]);
  const items = history.data?.items ?? [];
  const months = useMemo(() => monthlyCounts(items.map((c) => c.createdAt)), [items]);
  const capped = (history.data?.total ?? 0) > items.length;

  return (
    <>
      <section className="dashboard-intro dashboard-cover rise">
        <div>
          <p className="eyebrow">A PERSONAL KNOWLEDGE SYSTEM <span> / 001</span></p>
          <h2>Everything you know.<br /><em>Nothing lost.</em></h2>
          <p className="dashboard-caption">Your conversations, ideas and discoveries — gathered into one place, ready to resurface when they matter.</p>
        </div>
        <div className="cover-index" aria-hidden="true"><span className="cover-index-line" /><span className="cover-index-label">FIELD NOTES</span><strong>01</strong><span className="cover-index-foot">MEMORY<br />ARCHIVE</span></div>
      </section>

      {!dismissed && (
        <GettingStarted
          sourcesConnected={o.stats.sourcesConnected}
          sourcesTotal={o.stats.sourcesTotal}
          searched={searched}
          onImport={onImport}
          onDismiss={onDismiss}
        />
      )}

      <section className="statrow rise" aria-label="Library totals">
        <Stat value={o.stats.conversations} label="conversations" />
        <Stat value={o.stats.messages} label="messages" />
        <Stat value={o.stats.sourcesConnected} label={o.stats.sourcesConnected === 1 ? 'source' : 'sources'} />
      </section>

      <div className="grid-2">
        <section className="card rise" style={{ '--i': 1 } as CSSProperties} aria-label="Over time">
          <div className="chart-heading"><div><p className="eyebrow">ACTIVITY</p><h2>Collected over time</h2></div><span className="chart-note">MONTHLY</span></div>
          {history.loading && !history.data ? <LoadingRows rows={3} /> : <MonthlyBars months={months} />}
          <p className="note">Conversations per month{capped ? ' (latest 200 shown)' : ''}</p>
        </section>

        <section className="card rise" style={{ '--i': 2 } as CSSProperties} aria-label="Where it is from">
          <div className="chart-heading"><div><p className="eyebrow">PROVENANCE</p><h2>Sources of knowledge</h2></div></div>
          <Donut
            caption="total"
            slices={o.distribution.map((d) => ({ key: d.source, label: SOURCE_META[d.source].name, value: d.count, color: SOURCE_META[d.source].color }))}
          />
        </section>
      </div>

      {items.length > 0 && <Resurface items={items} />}

      <section className="rise" aria-label="Recently added">
        <div className="section-head">
          <div><p className="eyebrow">FRESHLY FILED</p><h2>Recently added</h2></div>
          <Link to="/library" className="link">See all</Link>
        </div>
        <ul className="list">
          {o.recent.slice(0, 4).map((c) => (
            <li key={c.id}>
              <Link to={`/library/${c.id}`} className="item">
                <span className="dot" style={{ '--c': SOURCE_META[c.source].color } as CSSProperties} />
                <span className="item-title">{c.title}</span>
                <span className="muted num">{relTime(c.createdAt)}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
