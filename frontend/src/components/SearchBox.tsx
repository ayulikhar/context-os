import { useState, type FormEvent } from 'react';
import { Icon } from './ui/Icon';

interface Props {
  initial?: string;
  size?: 'md' | 'lg';
  autoFocus?: boolean;
  placeholder?: string;
  onSubmit: (q: string) => void;
}

export function SearchBox({ initial = '', size = 'md', autoFocus, placeholder, onSubmit }: Props) {
  const [q, setQ] = useState(initial);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (q.trim()) onSubmit(q.trim());
  };
  return (
    <form className={`searchbox ${size}`} onSubmit={submit} role="search">
      <Icon name="search" size={size === 'lg' ? 18 : 16} />
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        autoFocus={autoFocus}
        placeholder={placeholder ?? 'Ask your memory: "how did I decide on the vector index?"'}
        aria-label="Search memory"
      />
      <button className="btn btn-primary btn-sm" type="submit" disabled={!q.trim()}>Search</button>
    </form>
  );
}

export function SuggestedQueries({ items, onPick, active }: { items: string[]; onPick: (q: string) => void; active?: string }) {
  return (
    <div className="chips" aria-label="Suggested queries">
      {items.map((s) => (
        <button key={s} type="button" className={`chip ${active === s ? 'on' : ''}`} onClick={() => onPick(s)}>{s}</button>
      ))}
    </div>
  );
}
