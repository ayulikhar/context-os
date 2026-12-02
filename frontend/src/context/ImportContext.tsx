import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { api } from '../services/api';
import type { PlatformId } from '../types';

interface ImportCtx {
  isOpen: boolean;
  preset?: PlatformId;
  /** Increments after a successful import so pages can refetch. */
  version: number;
  jobs: Partial<Record<PlatformId, 'importing' | 'done' | 'error'>>;
  open: (source?: PlatformId) => void;
  close: () => void;
  start: (source: PlatformId, file: File) => Promise<string>;
}

const Ctx = createContext<ImportCtx | null>(null);

export function ImportProvider({ children }: { children: ReactNode }) {
  const [isOpen, setOpen] = useState(false);
  const [preset, setPreset] = useState<PlatformId>();
  const [version, setVersion] = useState(0);
  const [jobs, setJobs] = useState<Partial<Record<PlatformId, 'importing' | 'done' | 'error'>>>({});

  const open = useCallback((s?: PlatformId) => { setPreset(s); setOpen(true); }, []);
  const close = useCallback(() => setOpen(false), []);
  const start = useCallback(async (source: PlatformId, file: File) => {
    setJobs((current) => ({ ...current, [source]: 'importing' }));
    try {
      const res = await api.importSource(source, file);
      setVersion((v) => v + 1);
      setJobs((current) => ({ ...current, [source]: 'done' }));
      return res.message;
    } catch (error) {
      setJobs((current) => ({ ...current, [source]: 'error' }));
      throw error;
    }
  }, []);

  const value = useMemo(() => ({ isOpen, preset, version, jobs, open, close, start }), [isOpen, preset, version, jobs, open, close, start]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useImport() {
  const c = useContext(Ctx);
  if (!c) throw new Error('useImport must be used inside ImportProvider');
  return c;
}
