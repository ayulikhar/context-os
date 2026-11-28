import { Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import Conversations from './pages/Conversations';
import MemorySearch from './pages/MemorySearch';
import Overview from './pages/Overview';
import Settings from './pages/Settings';
import Sources from './pages/Sources';

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Overview />} />
        <Route path="search" element={<MemorySearch />} />
        <Route path="conversations/:id?" element={<Conversations />} />
        <Route path="sources" element={<Sources />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
