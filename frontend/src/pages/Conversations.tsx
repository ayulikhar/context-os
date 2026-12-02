import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { SourceBadge } from '../components/ui/SourceBadge';
import { EmptyState, ErrorState, LoadingRows } from '../components/ui/States';
import { useAsync } from '../hooks/useAsync';
import { fmtDate } from '../lib/format';
import { SOURCE_IDS, SOURCE_META } from '../lib/sources';
import { api } from '../services/api';
import type { Conversation, SourceId } from '../types';
import type { ConversationPage } from '../services/api';

export default function Conversations() {
  const { id } = useParams();
  const [query, setQuery] = useState('');
  const [source, setSource] = useState<SourceId | 'all'>('all');
  const list = useAsync<ConversationPage>(() => api.listConversations(), []);

  const conversations = list.data?.items ?? [];
  const total = list.data?.total ?? 0;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return conversations.filter(
      (c) =>
        (source === 'all' || c.source === source) &&
        (!q || `${c.title} ${c.summary} ${c.tags.join(' ')}`.toLowerCase().includes(q)),
    );
  }, [conversations, query, source]);

  return (
    <div className={`split ${id ? 'has-detail' : ''}`}>
      <section className="panel list-panel" aria-label="Conversation list">
        <div className="toolbar">
          <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filter by title or tag" aria-label="Filter conversations" />
          <div className="chips">
            <button className={`chip ${source === 'all' ? 'on' : ''}`} onClick={() => setSource('all')}>All</button>
            {SOURCE_IDS.map((s) => (
              <button key={s} className={`chip ${source === s ? 'on' : ''}`} onClick={() => setSource(s)}>{SOURCE_META[s].name}</button>
            ))}
          </div>
        </div>
        <div className="scroll">
          {list.loading && !list.data && <LoadingRows rows={7} />}
          {list.error && <ErrorState error={list.error} onRetry={list.reload} />}
          {list.data && filtered.length === 0 && (
            <EmptyState title="No matching conversations">Clear the filter or import more conversations.</EmptyState>
          )}
          <ul>
            {filtered.map((c) => (
              <li key={c.id}>
                <Link to={`/conversations/${c.id}`} className={`conv-item ${c.id === id ? 'active' : ''}`}>
                  <div className="row-title">{c.title}</div>
                  <div className="meta">
                    <SourceBadge source={c.source} />
                    <span>{fmtDate(c.createdAt)}</span>
                    <span className="num">{c.messageCount} msgs</span>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </div>
        {list.data && <div className="toolbar note" style={{ borderTop: '1px solid var(--border)', borderBottom: 0 }}>
          {filtered.length} of {total} conversations
        </div>}
      </section>

      <section className="panel detail-panel" aria-label="Conversation detail">
        {id ? <Detail id={id} /> : <EmptyState title="Select a conversation">Pick one from the list to read its messages.</EmptyState>}
      </section>
    </div>
  );
}

function Detail({ id }: { id: string }) {
  const { data, error, loading, reload } = useAsync(() => api.getConversation(id), [id]);
  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (loading && !data) return <LoadingRows rows={6} />;
  if (!data) return null;
  return <DetailBody c={data} />;
}

function DetailBody({ c }: { c: Conversation }) {
  return (
    <>
      <div className="detail-head">
        <Link to="/conversations" className="btn btn-ghost btn-sm back" style={{ alignSelf: 'flex-start' }}>
          <Icon name="back" size={14} /> Conversations
        </Link>
        <h2>{c.title}</h2>
        <div className="detail-meta">
          <SourceBadge source={c.source} />
          <span>{fmtDate(c.createdAt)}</span>
          <span className="num">{c.messageCount} messages</span>
          {c.tags.map((t) => <span key={t} className="tag">#{t}</span>)}
        </div>
      </div>
      <div className="scroll thread">
        {c.messages.map((m) => (
          <div key={m.id} className={`msg ${m.role}`}>
            <div className="msg-role">{m.role === 'user' ? 'You' : SOURCE_META[c.source].name}</div>
            <div className="msg-body">{renderInline(m.content)}</div>
          </div>
        ))}
        <p className="note">Showing {c.messages.length} of {c.messageCount} messages (mock excerpt).</p>
      </div>
    </>
  );
}

/** Renders `inline code` spans; everything else stays plain text. */
function renderInline(text: string) {
  return text.split(/(`[^`]+`)/g).map((p, i) =>
    p.startsWith('`') && p.endsWith('`') ? <code key={i}>{p.slice(1, -1)}</code> : p,
  );
}
