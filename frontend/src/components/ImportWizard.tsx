import { useEffect, useState, type CSSProperties, type DragEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useImport } from '../context/ImportContext';
import { useAsync } from '../hooks/useAsync';
import { fmtBytes, fmtNum } from '../lib/format';
import { SOURCE_IDS, SOURCE_META } from '../lib/sources';
import { USE_MOCK, ApiError, api } from '../services/api';
import type { PlatformId } from '../types';
import { Icon } from './ui/Icon';

type Step = 'source' | 'export' | 'upload' | 'done';
type Outcome = { tone: 'ok' | 'info' | 'error'; text: string };

export function ImportWizard() {
  const { isOpen } = useImport();
  // Mounting only while open resets the wizard each time.
  return isOpen ? <Wizard /> : null;
}

function Wizard() {
  const { preset, close, start } = useImport();
  const navigate = useNavigate();
  const sources = useAsync(() => api.listSources(), []);
  const [step, setStep] = useState<Step>(preset ? 'export' : 'source');
  const [source, setSource] = useState<PlatformId>(preset ?? 'chatgpt');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && !busy && close();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [busy, close]);

  const info = sources.data?.find((s) => s.id === source);
  const stepNo = step === 'source' ? 1 : step === 'export' ? 2 : 3;

  const submit = async () => {
    if (!file) return;
    setBusy(true);
    try {
      setOutcome({ tone: 'ok', text: await start(source, file) });
    } catch (e) {
      const err = e as ApiError;
      // 501 means "validated, but this importer does not exist yet": informative, not a failure of the file.
      setOutcome({ tone: err.status === 501 ? 'info' : 'error', text: err.message });
    } finally {
      setBusy(false);
      setStep('done');
    }
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files?.[0];
    if (f) setFile(f);
  };

  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && !busy && close()}>
      <div className="wizard" role="dialog" aria-modal="true" aria-labelledby="wiz-title">
        <div className="wizard-head">
          <div className="steps" aria-label={`Step ${stepNo} of 3`}>
            {[1, 2, 3].map((n) => <span key={n} className={n <= stepNo ? 'on' : ''} />)}
          </div>
          <button className="btn btn-ghost btn-icon" onClick={close} disabled={busy} aria-label="Close"><Icon name="close" /></button>
        </div>

        {step === 'source' && (
          <div className="wizard-body">
            <h2 id="wiz-title">Where is the conversation from?</h2>
            <div className="pick">
              {SOURCE_IDS.map((id) => {
                const count = sources.data?.find((s) => s.id === id)?.conversations;
                return (
                  <button key={id} className={`pick-card ${source === id ? 'on' : ''}`} onClick={() => setSource(id)}>
                    <span className="dot big" style={{ '--c': SOURCE_META[id].color } as CSSProperties} />
                    <b>{SOURCE_META[id].name}</b>
                    <span className="muted">{count ? `${fmtNum(count)} imported` : 'Nothing yet'}</span>
                  </button>
                );
              })}
            </div>
            <div className="wizard-foot"><button className="btn btn-primary" onClick={() => setStep('export')}>Continue <Icon name="arrow" /></button></div>
          </div>
        )}

        {step === 'export' && (
          <div className="wizard-body">
            <h2 id="wiz-title">Export your {SOURCE_META[source].name} history</h2>
            <ol className="howto">
              <li>Open <b>{info?.exportHint ?? '…'}</b> and request your data.</li>
              <li>Download the file you are sent. You need {info?.fileHint ?? '…'}.</li>
              <li>Come back here and drop it in the next step.</li>
            </ol>
            <p className="note">Some exports arrive by email and can take a while. This window can wait, so close it and return later if you need to.</p>
            <div className="wizard-foot">
              <button className="btn btn-ghost" onClick={() => setStep('source')}>Back</button>
              <button className="btn btn-primary" onClick={() => setStep('upload')}>I have the file <Icon name="arrow" /></button>
            </div>
          </div>
        )}

        {step === 'upload' && (
          <div className="wizard-body">
            <h2 id="wiz-title">Add your {SOURCE_META[source].name} file</h2>
            <label
              className={`drop ${dragging ? 'over' : ''} ${file ? 'has' : ''}`}
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
            >
              <input type="file" accept=".json,.zip" onChange={(e) => setFile(e.target.files?.[0] ?? null)} disabled={busy} />
              <Icon name={file ? 'check' : 'upload'} size={22} />
              {file ? <span><b>{file.name}</b> <span className="muted">({fmtBytes(file.size)})</span></span> : <span>Drop a .json or .zip here, or <u>browse</u></span>}
            </label>
            {busy && (
              <div role="status">
                <div className="progress indet"><span /></div>
                <p className="note">Uploading and checking your file…</p>
              </div>
            )}
            {USE_MOCK && !busy && <p className="note">Mock mode: the file stays in your browser.</p>}
            <div className="wizard-foot">
              <button className="btn btn-ghost" onClick={() => setStep('export')} disabled={busy}>Back</button>
              <button className="btn btn-primary" onClick={submit} disabled={!file || busy}>{busy ? 'Importing…' : 'Import'}</button>
            </div>
          </div>
        )}

        {step === 'done' && outcome && (
          <div className="wizard-body center">
            <div className={`badge-circle ${outcome.tone}`}><Icon name={outcome.tone === 'ok' ? 'check' : outcome.tone === 'info' ? 'upload' : 'close'} size={24} /></div>
            <h2 id="wiz-title">{outcome.tone === 'ok' ? 'All set' : outcome.tone === 'info' ? 'Your file looks good' : 'That did not work'}</h2>
            <p className="note" role="status">{outcome.text}</p>
            <div className="wizard-foot center">
              {outcome.tone === 'error' && <button className="btn" onClick={() => setStep('upload')}>Try again</button>}
              {outcome.tone === 'ok' && <button className="btn btn-primary" onClick={() => { close(); navigate('/library'); }}>See your library <Icon name="arrow" /></button>}
              <button className="btn btn-ghost" onClick={close}>Close</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
