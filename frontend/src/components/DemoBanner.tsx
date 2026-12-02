import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useImport } from '../context/ImportContext';
import { USE_MOCK } from '../services/api';
import '../styles/demo.css';

const REPO: string = import.meta.env.VITE_REPO_URL ?? 'https://github.com/ayulikhar/context-os';
const DISMISSED_KEY = 'contextos.demo.banner.dismissed';

/** Shown only when the app runs on built-in sample data (the public demo). */
export function DemoBanner() {
  const { open } = useImport();
  const [hidden, setHidden] = useState<boolean>(() => {
    try {
      return sessionStorage.getItem(DISMISSED_KEY) === '1';
    } catch {
      return false;
    }
  });
  if (!USE_MOCK || hidden) return null;

  const dismiss = () => {
    setHidden(true);
    try {
      sessionStorage.setItem(DISMISSED_KEY, '1');
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="demo-banner" role="note">
      <span className="demo-badge">Live demo</span>
      <span>Sample data only. Nothing you do is saved or uploaded.</span>
      <span className="demo-try">
        Try:
        <Link to="/?q=pgvector">search “pgvector”</Link>
        <Link to="/library">browse the library</Link>
        <button type="button" onClick={() => open()}>run an import</button>
      </span>
      <a className="demo-repo" href={REPO} target="_blank" rel="noreferrer">View source</a>
      <button type="button" className="demo-close" onClick={dismiss} aria-label="Dismiss this notice">×</button>
    </div>
  );
}
