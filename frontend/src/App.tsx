import { Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import ConversationView from './pages/ConversationView';
import Home from './pages/Home';
import Library from './pages/Library';
import Settings from './pages/Settings';

// Old URLs from the first version keep working.
function SearchRedirect() {
  const { search } = useLocation();
  return <Navigate to={`/${search}`} replace />;
}
function LegacyConversation() {
  const { id } = useParams();
  return <Navigate to={id ? `/library/${id}` : '/library'} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Home />} />
        <Route path="library" element={<Library />} />
        <Route path="library/:id" element={<ConversationView />} />
        <Route path="settings" element={<Settings />} />
        <Route path="search" element={<SearchRedirect />} />
        <Route path="conversations/:id?" element={<LegacyConversation />} />
        <Route path="sources" element={<Navigate to="/" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
