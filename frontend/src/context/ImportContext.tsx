import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';
import { api } from '../services/api';
import type { PlatformId } from '../types';

interface ImportCtx {
  isOpen: boolean;
  preset?: PlatformId;
  /** Increments after a successful import so pages can refetch. */
  version: number;
  open: (source?: PlatformId) => void;
  close: () => void;
  start: (source: PlatformId, file: File) => Promise<string>;
}

const Ctx = createContext<ImportCtx | null>(null);

export function ImportProvider({ children }: { children: ReactNode }) {
  const [isOpen, setOpen] = useState(false);
  const [preset, setPreset] = useState<PlatformId>();
  const [version, setVersion] = useState(0);

  const open = useCallback((s?: PlatformId) => { setPreset(s); setOpen(true); }, []);
  const close = useCallback(() => setOpen(false), []);
  const start = useCallback(async (source: PlatformId, file: File) => {
    const res = await api.importSource(source, file);
    setVersion((v) => v + 1);
    return res.message;
  }, []);

  const value = useMemo(() => ({ isOpen, preset, version, open, close, start }), [isOpen, preset, version, open, close, start]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useImport() {
  const c = useContext(Ctx);
  if (!c) throw new Error('useImport must be used inside ImportProvider');
  return c;
}
