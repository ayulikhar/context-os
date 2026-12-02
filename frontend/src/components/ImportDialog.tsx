import { useEffect, useState, type FormEvent } from 'react';
import { useImport } from '../context/ImportContext';
import { SOURCE_IDS, SOURCE_META } from '../lib/sources';
import { USE_MOCK } from '../services/api';
import type { PlatformId } from '../types';

export function ImportDialog() {
  const { isOpen } = useImport();
  // Mounting only while open resets the form state each time.
  return isOpen ? <Dialog /> : null;
}

function Dialog() {
  const { preset, close, start } = useImport();
  const [source, setSource] = useState<PlatformId>(preset ?? 'chatgpt');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && !busy && close();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [busy, close]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setResult(null);
    try {
      setResult({ ok: true, text: await start(source, file) });
    } catch (err) {
      setResult({ ok: false, text: (err as Error).message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && !busy && close()}>
      <form className="dialog" role="dialog" aria-modal="true" aria-labelledby="imp-title" onSubmit={submit}>
        <div className="panel-head"><h2 id="imp-title">Import conversations</h2></div>
        <div className="dialog-body">
          <fieldset style={{ border: 0, padding: 0, margin: 0 }}>
            <legend className="note" style={{ marginBottom: 8 }}>Source</legend>
            <div className="radio-row">
              {SOURCE_IDS.map((id) => (
                <label key={id}>
                  <input type="radio" name="source" checked={source === id} onChange={() => setSource(id)} />
                  {SOURCE_META[id].name}
                </label>
              ))}
            </div>
          </fieldset>
          <div>
            <label className="note" htmlFor="imp-file" style={{ display: 'block', marginBottom: 8 }}>Export file (.json or .zip)</label>
            <input id="imp-file" className="file" type="file" accept=".json,.zip" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </div>
          {USE_MOCK && <p className="note">Mock mode: the file is read by the browser only and is not uploaded or stored.</p>}
          {result && <p className={result.ok ? 'msg-ok' : 'msg-err'} role="status">{result.text}</p>}
        </div>
        <div className="dialog-foot">
          <button type="button" className="btn" onClick={close} disabled={busy}>{result?.ok ? 'Close' : 'Cancel'}</button>
          <button type="submit" className="btn btn-primary" disabled={!file || busy}>{busy ? 'Importing' : 'Import'}</button>
        </div>
      </form>
    </div>
  );
}
