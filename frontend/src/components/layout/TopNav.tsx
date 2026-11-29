import { useEffect } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useImport } from '../../context/ImportContext';
import { Icon, Logo } from '../ui/Icon';

export function TopNav() {
  const { open } = useImport();
  const navigate = useNavigate();

  // Ctrl/Cmd+K jumps to the search box on Home.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        navigate('/', { state: { focus: Date.now() } });
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [navigate]);

  return (
    <header className="topnav">
      <NavLink to="/" className="brand" aria-label="ContextOS home"><Logo /><span>ContextOS</span></NavLink>
      <nav className="navlinks" aria-label="Primary">
        <NavLink to="/" end>Home</NavLink>
        <NavLink to="/library">Library</NavLink>
        <NavLink to="/settings">Settings</NavLink>
      </nav>
      <button className="btn btn-primary" onClick={() => open()}><Icon name="upload" size={15} /> Import</button>
    </header>
  );
}
