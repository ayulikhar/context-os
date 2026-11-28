import { Fragment } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { SearchBox, SuggestedQueries } from '../components/SearchBox';
import { SourceBadge } from '../components/ui/SourceBadge';
import { EmptyState, ErrorState, LoadingRows } from '../components/ui/States';
import { SUGGESTED_QUERIES } from '../data/mock';
import { useAsync } from '../hooks/useAsync';
import { fmtDate } from '../lib/format';
import { USE_MOCK, api } from '../services/api';
import type { SearchResult } from '../types';

function highlight(text: string, query: string) {
  const words = query.toLowerCase().split(/\W+/).filter((w) => w.length > 2);
  if (!words.length) return text;
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'gi');
  return text.split(re).map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : <Fragment key={i}>{part}</Fragment>));
}

export default function MemorySearch() {
  const [params, setParams] = useSearchParams();
  const q = params.get('q')?.trim() ?? '';
  const { data, error, loading, reload } = useAsync(
    () => (q ? api.searchMemory(q) : Promise.resolve([] as SearchResult[])),
    [q],
  );
  const run = (next: string) => setParams({ q: next });

  return (
    <div className="search-page">
      <SearchBox key={q} size="lg" initial={q} autoFocus={!q} onSubmit={run} />
      <SuggestedQueries items={SUGGESTED_QUERIES} onPick={run} active={q} />

      {!q && (
        <section className="panel">
          <EmptyState title="Search everything you have discussed with AI">
            Describe what you are looking for in plain language. Results link back to the original conversation.
          </EmptyState>
        </section>
      )}

      {q && loading && <section className="panel"><LoadingRows rows={5} /></section>}
      {q && error && <section className="panel"><ErrorState error={error} onRetry={reload} /></section>}
      {q && !loading && !error && data?.length === 0 && (
        <section className="panel">
          <EmptyState title={`No memories match "${q}"`}>Try fewer words or one of the suggested queries.</EmptyState>
        </section>
      )}

      {q && !loading && data && data.length > 0 && (
        <>
          <p className="note num">
            {data.length} results{USE_MOCK && ' · Mock ranking by keyword match. Semantic search is not implemented yet.'}
          </p>
          <section className="panel">
            {data.map((r) => (
              <article key={r.id} className="result">
                <div className="result-meta">
                  <SourceBadge source={r.source} />
                  <span>{fmtDate(r.date)}</span>
                  <span className="num">message {r.messageIndex}</span>
                  <span className="score" title="Similarity score (mock)">{r.score.toFixed(2)}</span>
                </div>
                <h3><Link to={`/conversations/${r.conversationId}`}>{r.title}</Link></h3>
                <p className="snippet">{highlight(r.snippet, q)}</p>
              </article>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
