import { useEffect, useState } from 'react';
import type { MonthBucket } from '../../lib/timeline';

const TRACK = 120; // px

/** Simple bars that grow in. Plain HTML/CSS so they stay crisp and accessible. */
export function MonthlyBars({ months }: { months: MonthBucket[] }) {
  const [grown, setGrown] = useState(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => setGrown(true));
    return () => cancelAnimationFrame(id);
  }, []);
  const max = Math.max(1, ...months.map((m) => m.value));
  const total = months.reduce((n, m) => n + m.value, 0);

  return (
    <div className="bars" role="img" aria-label={`Conversations per month: ${months.map((m) => `${m.full} ${m.value}`).join(', ')}`}>
      {months.map((m, i) => (
        <div className="bar-col" key={m.full} title={`${m.full}: ${m.value}`}>
          <div className="bar-track" style={{ height: TRACK }}>
            {m.value > 0 && <span className="bar-val num">{m.value}</span>}
            <div
              className={`bar ${i === months.length - 1 ? 'now' : ''}`}
              style={{ height: grown ? (m.value ? Math.max(6, Math.round((m.value / max) * (TRACK - 22))) : 3) : 3, transitionDelay: `${i * 45}ms` }}
            />
          </div>
          <span className="bar-label">{m.label}</span>
        </div>
      ))}
      {total === 0 && <p className="bars-empty">Nothing in these months yet.</p>}
    </div>
  );
}
