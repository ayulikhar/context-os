import { useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { ImportProvider } from '../../context/ImportContext';
import { ImportDialog } from '../ImportDialog';
import { Header } from './Header';
import { Sidebar } from './Sidebar';

export function AppShell() {
  const [navOpen, setNavOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => setNavOpen(false), [pathname]);

  return (
    <ImportProvider>
      <div className={`shell ${navOpen ? 'nav-open' : ''}`}>
        <Sidebar onNavigate={() => setNavOpen(false)} />
        <div className="scrim" onClick={() => setNavOpen(false)} />
        <div className="main">
          <Header onMenu={() => setNavOpen(true)} />
          <main className="content"><Outlet /></main>
        </div>
      </div>
      <ImportDialog />
    </ImportProvider>
  );
}
