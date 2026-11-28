import { useEffect, useRef } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useImport } from '../../context/ImportContext';
import { Icon } from '../ui/Icon';

const TITLES: [string, string][] = [
  ['/search', 'Memory Search'],
  ['/conversations', 'Conversations'],
  ['/sources', 'Sources'],
  ['/settings', 'Settings'],
];

export function Header({ onMenu }: { onMenu: () => void }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { open } = useImport();
  const ref = useRef<HTMLInputElement>(null);
  const title = TITLES.find(([p]) => pathname.startsWith(p))?.[1] ?? 'Overview';

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        ref.current?.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  return (
    <header className="header">
      <button className="btn btn-ghost btn-icon menu-btn" onClick={onMenu} aria-label="Open navigation"><Icon name="menu" /></button>
      <h1>{title}</h1>
      <form
        className="header-search"
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          const q = ref.current?.value.trim();
          if (q) { navigate(`/search?q=${encodeURIComponent(q)}`); ref.current!.value = ''; ref.current!.blur(); }
        }}
      >
        <Icon name="search" />
        <input ref={ref} placeholder="Search memory" aria-label="Search memory" />
        <kbd>Ctrl K</kbd>
      </form>
      <span className="spacer" />
      <button className="btn btn-primary" onClick={() => open()}>
        <Icon name="upload" size={14} /> Import<span className="label-long">&nbsp;conversation</span>
      </button>
    </header>
  );
}
