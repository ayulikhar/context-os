import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { api } from '../services/api';
import type { SourceId } from '../types';

type JobStatus = 'importing' | 'done' | 'error';

interface ImportCtx {
  isOpen: boolean;
  preset?: SourceId;
  jobs: Partial<Record<SourceId, JobStatus>>;
  open: (source?: SourceId) => void;
  close: () => void;
  start: (source: SourceId, file: File) => Promise<string>;
}

const Ctx = createContext<ImportCtx | null>(null);

export function ImportProvider({ children }: { children: ReactNode }) {
  const [isOpen, setOpen] = useState(false);
  const [preset, setPreset] = useState<SourceId>();
  const [jobs, setJobs] = useState<ImportCtx['jobs']>({});

  const open = useCallback((s?: SourceId) => { setPreset(s); setOpen(true); }, []);
  const close = useCallback(() => setOpen(false), []);
  const start = useCallback(async (source: SourceId, file: File) => {
    setJobs((j) => ({ ...j, [source]: 'importing' }));
    try {
      const res = await api.importSource(source, file);
      setJobs((j) => ({ ...j, [source]: 'done' }));
      return res.message;
    } catch (e) {
      setJobs((j) => ({ ...j, [source]: 'error' }));
      throw e;
    }
  }, []);

  const value = useMemo(() => ({ isOpen, preset, jobs, open, close, start }), [isOpen, preset, jobs, open, close, start]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useImport() {
  const c = useContext(Ctx);
  if (!c) throw new Error('useImport must be used inside ImportProvider');
  return c;
}
