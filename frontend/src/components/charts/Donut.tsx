import { useEffect, useState, type CSSProperties } from 'react';
import { useCountUp } from '../../hooks/useCountUp';
import { fmtNum } from '../../lib/format';

export interface Slice { key: string; label: string; value: number; color: string }

const R = 46;
const C = 2 * Math.PI * R;

/** A ring chart that draws itself in, with a legend. Pure SVG, no dependencies. */
export function Donut({ slices, caption }: { slices: Slice[]; caption: string }) {
  const total = slices.reduce((n, s) => n + s.value, 0);
  const [drawn, setDrawn] = useState(false);
  const shown = useCountUp(total);
  useEffect(() => {
    const id = requestAnimationFrame(() => setDrawn(true));
    return () => cancelAnimationFrame(id);
  }, []);

  let offset = 0;
  const gap = slices.filter((s) => s.value > 0).length > 1 ? 2.5 : 0;

  return (
    <div className="donut-wrap">
      <div className="donut">
        <svg viewBox="0 0 120 120" role="img" aria-label={slices.map((s) => `${s.label}: ${s.value}`).join(', ')}>
          <circle cx="60" cy="60" r={R} fill="none" stroke="var(--surface-3)" strokeWidth="12" />
          {total > 0 && slices.map((s) => {
            const len = (s.value / total) * C;
            const seg = Math.max(0, len - gap);
            const el = (
              <circle
                key={s.key} cx="60" cy="60" r={R} fill="none" stroke={s.color} strokeWidth="12"
                strokeDasharray={`${drawn ? seg : 0} ${C}`} strokeDashoffset={-offset}
                transform="rotate(-90 60 60)" style={{ transition: 'stroke-dasharray 0.9s cubic-bezier(.2,.7,.2,1)' }}
              />
            );
            offset += len;
            return el;
          })}
        </svg>
        <div className="donut-center"><b className="num">{fmtNum(shown)}</b><span>{caption}</span></div>
      </div>
      <ul className="legend">
        {slices.map((s) => (
          <li key={s.key}>
            <span className="dot" style={{ '--c': s.color } as CSSProperties} />
            <span className="grow">{s.label}</span>
            <span className="num">{fmtNum(s.value)}</span>
            <span className="muted num pct">{total ? Math.round((s.value / total) * 100) : 0}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
