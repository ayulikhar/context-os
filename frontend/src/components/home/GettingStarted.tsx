import { Icon } from '../ui/Icon';

interface Props {
  sourcesConnected: number;
  sourcesTotal: number;
  searched: boolean;
  onImport: () => void;
  onDismiss: () => void;
}

/** A small progress checklist that disappears once everything is done (or when dismissed). */
export function GettingStarted({ sourcesConnected, sourcesTotal, searched, onImport, onDismiss }: Props) {
  const steps = [
    { done: sourcesConnected >= 1, label: 'Import from your first source' },
    { done: sourcesConnected >= sourcesTotal, label: `Connect all ${sourcesTotal} sources`, hint: `${Math.min(sourcesConnected, sourcesTotal)} of ${sourcesTotal}` },
    { done: searched, label: 'Ask your memory a question' },
  ];
  const doneCount = steps.filter((s) => s.done).length;
  if (doneCount === steps.length) return null;

  return (
    <section className="card guide rise" aria-label="Getting started">
      <div className="guide-head">
        <h2>Getting started</h2>
        <span className="note num">{doneCount} of {steps.length}</span>
        <button className="btn btn-ghost btn-icon btn-sm" onClick={onDismiss} aria-label="Dismiss getting started"><Icon name="close" size={14} /></button>
      </div>
      <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={steps.length} aria-valuenow={doneCount}>
        <span style={{ width: `${(doneCount / steps.length) * 100}%` }} />
      </div>
      <ul className="checks">
        {steps.map((s) => (
          <li key={s.label} className={s.done ? 'done' : ''}>
            <span className="check">{s.done && <Icon name="check" size={12} />}</span>
            <span>{s.label}</span>
            {s.hint && !s.done && <span className="muted">{s.hint}</span>}
          </li>
        ))}
      </ul>
      {sourcesConnected < sourcesTotal && (
        <button className="btn btn-sm" onClick={onImport}>Import another source <Icon name="arrow" size={14} /></button>
      )}
    </section>
  );
}
