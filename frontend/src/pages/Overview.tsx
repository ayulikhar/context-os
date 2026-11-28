import { Link, useNavigate } from 'react-router-dom';
import { SearchBox, SuggestedQueries } from '../components/SearchBox';
import { Icon, type IconName } from '../components/ui/Icon';
import { Panel } from '../components/ui/Panel';
import { SourceBadge } from '../components/ui/SourceBadge';
import { StatCard } from '../components/ui/StatCard';
import { ErrorState, LoadingRows } from '../components/ui/States';
import { SUGGESTED_QUERIES } from '../data/mock';
import { useAsync } from '../hooks/useAsync';
import { fmtNum, relTime } from '../lib/format';
import { SOURCE_META } from '../lib/sources';
import { api } from '../services/api';

const KIND_ICON: Record<string, IconName> = { import: 'upload', index: 'index', search: 'search' };

export default function Overview() {
  const navigate = useNavigate();
  const { data, error, loading, reload } = useAsync(() => api.getOverview(), []);
  const go = (q: string) => navigate(`/search?q=${encodeURIComponent(q)}`);

  return (
    <div className="page">
      <section className="hero" aria-label="Memory search">
        <SearchBox size="lg" onSubmit={go} />
        <div className="hero-meta">
          <SuggestedQueries items={SUGGESTED_QUERIES.slice(0, 4)} onPick={go} />
          {data && <span className="note num">{fmtNum(data.stats.memories)} memories indexed</span>}
        </div>
      </section>

      {error && <section className="panel"><ErrorState error={error} onRetry={reload} /></section>}
      {loading && !data && <section className="panel"><LoadingRows rows={6} /></section>}

      {data && (
        <>
          <div className="stats">
            <StatCard label="Conversations" value={fmtNum(data.stats.conversations)} />
            <StatCard label="Messages" value={fmtNum(data.stats.messages)} />
            <StatCard label="Sources connected" value={`${data.stats.sourcesConnected} / ${data.stats.sourcesTotal}`} />
            <StatCard label="Indexed memories" value={fmtNum(data.stats.memories)} sub="Mock count" />
          </div>

          <div className="two-col">
            <Panel title="Recent conversations" action={{ to: '/conversations', label: 'View all' }} flush>
              <ul className="rows">
                {data.recent.map((c) => (
                  <li key={c.id}>
                    <Link className="row" to={`/conversations/${c.id}`}>
                      <div className="row-main">
                        <div className="row-title">{c.title}</div>
                        <div className="row-sub"><SourceBadge source={c.source} /></div>
                      </div>
                      <div className="row-meta num">{c.messageCount} msgs<br />{relTime(c.createdAt)}</div>
                    </Link>
                  </li>
                ))}
              </ul>
            </Panel>

            <div className="stack">
              <Panel title="Source distribution">
                <div className="distbar" role="img" aria-label="Conversations by source">
                  {data.distribution.map((d) => (
                    <span key={d.source} style={{ flex: d.count, '--c': SOURCE_META[d.source].color } as React.CSSProperties} />
                  ))}
                </div>
                <ul className="legend">
                  {data.distribution.map((d) => (
                    <li key={d.source}>
                      <SourceBadge source={d.source} />
                      <span className="grow" />
                      <span className="num">{fmtNum(d.count)}</span>
                      <span className="muted num" style={{ width: 40, textAlign: 'right' }}>
                        {Math.round((d.count / data.stats.conversations) * 100)}%
                      </span>
                    </li>
                  ))}
                </ul>
              </Panel>

              <Panel title="Recent activity" flush>
                <ul className="activity">
                  {data.activity.map((a) => (
                    <li key={a.id}>
                      <span className="kind"><Icon name={KIND_ICON[a.kind]} size={13} /></span>
                      <div className="row-main">
                        <div>{a.text}</div>
                        <div className="note">{relTime(a.at)}</div>
                      </div>
                    </li>
                  ))}
                </ul>
              </Panel>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
