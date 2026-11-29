import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { fmtDate } from '../../lib/format';
import type { Conversation } from '../../types';
import { Icon } from '../ui/Icon';
import { SourceBadge } from '../ui/SourceBadge';

/** Brings back an older conversation, to make the archive feel alive. */
export function Resurface({ items }: { items: Conversation[] }) {
  const [seed, setSeed] = useState(0);
  const pick = useMemo(() => {
    if (!items.length) return null;
    const weekAgo = Date.now() - 7 * 24 * 3600 * 1000;
    const older = items.filter((c) => new Date(c.createdAt).getTime() < weekAgo);
    const pool = older.length ? older : items;
    return pool[Math.floor(Math.random() * pool.length)];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [items.length, seed]);

  if (!pick) return null;
  return (
    <section className="card resurface rise" aria-label="From your archive">
      <div className="resurface-head">
        <h2>From your archive</h2>
        <button className="btn btn-ghost btn-sm" onClick={() => setSeed((n) => n + 1)}><Icon name="shuffle" size={14} /> Another</button>
      </div>
      <Link key={pick.id} to={`/library/${pick.id}`} className="resurface-body">
        <h3>{pick.title}</h3>
        {pick.summary && <p>{pick.summary}</p>}
        <div className="meta"><SourceBadge source={pick.source} /><span>{fmtDate(pick.createdAt)}</span><span className="num">{pick.messageCount} messages</span></div>
      </Link>
    </section>
  );
}
