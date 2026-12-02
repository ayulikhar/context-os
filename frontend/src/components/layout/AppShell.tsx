import { Outlet, useLocation } from 'react-router-dom';
import { ImportProvider } from '../../context/ImportContext';
import { ImportWizard } from '../ImportWizard';
import { DemoBanner } from '../DemoBanner';
import { TopNav } from './TopNav';

export function AppShell() {
  const { pathname } = useLocation();
  return (
    <ImportProvider>
      <TopNav />
      <DemoBanner />
      <main key={pathname} className="main"><Outlet /></main>
      <ImportWizard />
    </ImportProvider>
  );
}
