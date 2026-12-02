import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Icon } from './ui/Icon';

interface Props {
  initial?: string;
  autoFocus?: boolean;
  /** Change this value to move focus into the box (used by the Ctrl+K shortcut). */
  focusKey?: unknown;
  /** Example questions that cycle as the placeholder while the box is empty. */
  prompts?: string[];
  size?: 'default' | 'lg';
  onSubmit: (q: string) => void;
}

export function SearchBox({ initial = '', autoFocus, focusKey, prompts = [], size = 'default', onSubmit }: Props) {
  const [q, setQ] = useState(initial);
  const [i, setI] = useState(0);
  const ref = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (autoFocus || focusKey !== undefined) ref.current?.focus();
  }, [autoFocus, focusKey]);

  useEffect(() => {
    if (prompts.length < 2 || q) return;
    const id = setInterval(() => setI((n) => (n + 1) % prompts.length), 3600);
    return () => clearInterval(id);
  }, [prompts.length, q]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (q.trim()) onSubmit(q.trim());
  };

  return (
    <form className={`searchfield${size === "lg" ? " searchfield-lg" : ""}`} onSubmit={submit} role="search">
      <Icon name="search" size={20} />
      <div className="field-wrap">
        <input ref={ref} value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search your memory" />
        {!q && (
          <span className="ph" key={i} aria-hidden="true">
            {prompts[i] ?? 'Ask your memory anything'}
          </span>
        )}
      </div>
      <button className="btn btn-primary" type="submit" disabled={!q.trim()}>
        Search
      </button>
    </form>
  );
}

export function Chips({ items, onPick }: { items: string[]; onPick: (q: string) => void }) {
  return (
    <div className="chips" aria-label="Try asking">
      {items.map((s) => (
        <button key={s} type="button" className="chip" onClick={() => onPick(s)}>{s}</button>
      ))}
    </div>
  );
}


export function SuggestedQueries({ items, onPick, active }: { items: string[]; onPick: (q: string) => void; active?: string }) {
  return (
    <div className="chips" aria-label="Suggested searches">
      {items.map((item) => (
        <button key={item} type="button" className={`chip${active === item ? ' on' : ''}`} onClick={() => onPick(item)}>{item}</button>
      ))}
    </div>
  );
}
