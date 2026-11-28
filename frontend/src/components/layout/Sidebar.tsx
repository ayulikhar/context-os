import { NavLink } from 'react-router-dom';
import { Icon, Logo, type IconName } from '../ui/Icon';

const NAV: { to: string; label: string; icon: IconName; end?: boolean }[] = [
  { to: '/', label: 'Overview', icon: 'overview', end: true },
  { to: '/search', label: 'Memory Search', icon: 'search' },
  { to: '/conversations', label: 'Conversations', icon: 'chat' },
  { to: '/sources', label: 'Sources', icon: 'sources' },
  { to: '/settings', label: 'Settings', icon: 'settings' },
];

export function Sidebar({ onNavigate }: { onNavigate: () => void }) {
  return (
    <aside className="sidebar" aria-label="Primary">
      <div className="brand"><Logo /> ContextOS</div>
      <nav className="nav">
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} onClick={onNavigate}>
            <Icon name={n.icon} /> {n.label}
          </NavLink>
        ))}
      </nav>
      <div className="sidebar-foot">
        <div className="avatar">YO</div>
        <div className="who"><b>Local user</b><span>Single-user mode</span></div>
      </div>
    </aside>
  );
}
