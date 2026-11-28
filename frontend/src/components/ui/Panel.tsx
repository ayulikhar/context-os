import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

interface Props {
  title: string;
  action?: { to: string; label: string };
  children: ReactNode;
  flush?: boolean;
}

export function Panel({ title, action, children, flush }: Props) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>{title}</h2>
        {action && <Link className="link" to={action.to}>{action.label}</Link>}
      </div>
      {flush ? children : <div className="panel-body">{children}</div>}
    </section>
  );
}
