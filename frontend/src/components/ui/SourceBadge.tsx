import { SOURCE_META } from '../../lib/sources';
import type { SourceId } from '../../types';

export function SourceBadge({ source }: { source: SourceId }) {
  const m = SOURCE_META[source];
  return (
    <span className="src">
      <span className="dot" style={{ '--c': m.color } as React.CSSProperties} />
      {m.name}
    </span>
  );
}
