import type { CSSProperties } from 'react';
import { Icon } from '../ui/Icon';

const STEPS = [
  { n: 1, title: 'Export your history', body: 'Ask ChatGPT, Claude or Gemini for a copy of your data. We show you where.' },
  { n: 2, title: 'Import the file', body: 'Drop it in. We check it before anything is saved.' },
  { n: 3, title: 'Ask your memory', body: 'Search across every assistant at once and jump to the exact message.' },
];

/** First-run screen, shown while the library is empty. */
export function Welcome({ onImport }: { onImport: () => void }) {
  return (
    <div className="page welcome">
      <svg className="illus" viewBox="0 0 320 120" aria-hidden="true">
        {[['var(--src-chatgpt)', 22], ['var(--src-claude)', 60], ['var(--src-gemini)', 98]].map(([c, y], i) => (
          <g key={i}>
            <path d={`M 52 ${y} C 130 ${y}, 150 60, 230 60`} className="illus-line" style={{ animationDelay: `${i * 0.25}s` }} />
            <circle cx="40" cy={y as number} r="12" fill={c as string} className="illus-pop" style={{ animationDelay: `${i * 0.12}s` }} />
          </g>
        ))}
        <rect x="232" y="34" width="52" height="52" rx="14" fill="none" stroke="var(--accent)" strokeWidth="3" />
        <rect x="250" y="52" width="46" height="46" rx="14" fill="var(--accent)" className="illus-pop" style={{ animationDelay: '0.5s' }} />
      </svg>

      <h1 className="rise">Bring your AI conversations together.</h1>
      <p className="lede rise" style={{ '--i': 1 } as CSSProperties}>
        ContextOS keeps everything you have discussed with ChatGPT, Claude and Gemini in one place you can actually search.
      </p>

      <ol className="flow">
        {STEPS.map((s, i) => (
          <li key={s.n} className="flow-step rise" style={{ '--i': i + 2 } as CSSProperties}>
            <span className="flow-n">{s.n}</span>
            <div><b>{s.title}</b><p>{s.body}</p></div>
          </li>
        ))}
      </ol>

      <div className="welcome-cta rise" style={{ '--i': 5 } as CSSProperties}>
        <button className="btn btn-primary btn-lg" onClick={onImport}>Import your first conversations <Icon name="arrow" /></button>
        <div className="progress" aria-label="Setup progress: 0 of 3"><span style={{ width: '0%' }} /></div>
        <p className="note">0 of 3 steps done</p>
      </div>
    </div>
  );
}
