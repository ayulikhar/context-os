import { useEffect } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { SourceBadge } from '../components/ui/SourceBadge';
import { ErrorState, LoadingRows } from '../components/ui/States';
import { useAsync } from '../hooks/useAsync';
import { fmtDate } from '../lib/format';
import { SOURCE_META } from '../lib/sources';
import { renderMessage } from '../lib/text';
import { api } from '../services/api';

/** Reading view. Arriving from a search result highlights the query and scrolls to the matching message. */
export default function ConversationView() {
  const { id = '' } = useParams();
  const [params] = useSearchParams();
  const q = params.get('q') ?? '';
  const target = Number(params.get('m')) || 0;
  const { data, error, loading, reload } = useAsync(() => api.getConversation(id), [id]);

  useEffect(() => {
    if (!data || !target) return;
    document.getElementById(`msg-${target}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [data, target]);

  return (
    <div className="page reader">
      <Link to="/library" className="back"><Icon name="back" size={14} /> Library</Link>
      {error && <section className="card"><ErrorState error={error} onRetry={reload} /></section>}
      {loading && !data && <LoadingRows rows={6} />}
      {data && (
        <>
          <header className="rise">
            <h1 className="reader-title">{data.title}</h1>
            <div className="meta">
              <SourceBadge source={data.source} />
              <span>{fmtDate(data.createdAt)}</span>
              <span className="num">{data.messageCount} messages</span>
              {data.tags.map((t) => <span key={t} className="tag">#{t}</span>)}
            </div>
          </header>
          <div className="thread">
            {data.messages.length === 0 && <p className="note">This conversation has no stored messages.</p>}
            {data.messages.map((m, i) => (
              <article key={m.id} id={`msg-${i + 1}`} className={`msg ${m.role} ${i + 1 === target ? 'flash' : ''}`}>
                <div className="msg-role">{m.role === 'user' ? 'You' : m.role === 'assistant' ? SOURCE_META[data.source].name : 'System'}</div>
                <div className="msg-body">{renderMessage(m.content, q)}</div>
              </article>
            ))}
            {data.messages.length < data.messageCount && (
              <p className="note">Showing the first {data.messages.length} of {data.messageCount} messages.</p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
