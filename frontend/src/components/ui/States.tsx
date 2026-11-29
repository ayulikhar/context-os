import type { ReactNode } from 'react';
import { Icon } from './Icon';

export function LoadingRows({ rows = 4 }: { rows?: number }) {
  return (
    <div className="skel-rows" role="status" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => <div key={i} className="skeleton" />)}
    </div>
  );
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="state">
      <b>{title}</b>
      {children && <p>{children}</p>}
      {action}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div className="state error" role="alert">
      <b>Something went wrong</b>
      <p>{error.message}</p>
      {onRetry && (
        <button className="btn btn-sm" onClick={onRetry}><Icon name="refresh" size={14} /> Try again</button>
      )}
    </div>
  );
}
