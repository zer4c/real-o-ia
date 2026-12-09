import { useCallback, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { predictImage, type ModelKind, type ServerPrediction } from './lib/models';

type Theme = 'dark' | 'light';
type ImageSelection = { file: File; url: string };
type Result = { value?: ServerPrediction; error?: string; busy?: boolean };
const kinds: ModelKind[] = ['cnn', 'kmeans', 'dbscan'];
const names = { cnn: 'CNN model', kmeans: 'K-means', dbscan: 'DBSCAN' };
const percent = (n?: number) => n === undefined ? '—' : `${(n * 100).toFixed(1)} %`;
const message = (error: unknown) => error instanceof Error ? error.message : 'No se pudo analizar la imagen. Vuelve a intentarlo.';

function Icon({ name, className = '' }: { name: 'image' | 'upload' | 'sun' | 'moon' | 'clear' | 'arrow'; className?: string }) {
  const paths: Record<typeof name, ReactNode> = {
    image: <><rect x="3" y="3" width="18" height="18" rx="3" /><circle cx="8.5" cy="8.5" r="1.5" /><path d="m3 17 5-5 4 4 5-6 4 5" /></>,
    upload: <><path d="M12 16V3m-5 5 5-5 5 5M4 15v5a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-5" /></>,
    sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5" /></>,
    moon: <path d="M20.8 13.2A9 9 0 0 1 10.8 3.2a9 9 0 1 0 10 10Z" />,
    clear: <path d="m7 7 10 10M7 17 17 7" />,
    arrow: <path d="M12 4v16m-5-5 5 5 5-5" />,
  };
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

function ModelColumn({ kind, result, coverage }: { kind: ModelKind; result: Result; coverage?: number }) {
  const isCNN = kind === 'cnn';
  const { value: prediction, busy } = result;
  const fakeScore = prediction?.score;
  const confidence = fakeScore === undefined ? '—' : `${Math.round(Math.max(fakeScore, 1 - fakeScore) * 100)} %`;
  const status = busy ? 'Analizando imagen…' : prediction?.label === 'REAL' ? 'Real'
    : prediction?.label === 'FAKE' ? 'Generada por IA'
    : prediction?.label === 'INDETERMINADO' ? 'Indeterminado'
    : prediction?.label === 'INCIERTO' ? 'Incierto' : 'Sin predicción';
  return <article className={`model-column ${kind}`} aria-labelledby={`${kind}-heading`} aria-busy={busy}>
    <table className="model-table">
      <thead><tr>
        <td aria-hidden="true" />
        <th scope="col" className="model-heading">
          <h2 id={`${kind}-heading`}>{names[kind]}</h2>
          <span className="model-tag">{isCNN ? 'Supervisado' : 'No supervisado'}</span>
        </th>
      </tr></thead>
      <tbody>
        <tr className="prediction-row"><th scope="row">Predicción</th>
          <td className={`prediction ${prediction ? prediction.label.toLowerCase() : 'pending'}`} aria-live="polite">{status}</td>
        </tr>
        {isCNN && <tr><th scope="row">Confiabilidad</th><td aria-live="polite">{confidence}</td></tr>}
        {kind === 'dbscan' && <tr><th scope="row">Cobertura de test</th><td>{percent(coverage)}</td></tr>}
        <tr className="detail-row"><th scope="row">Detalle</th><td>
          <span>Puntaje FAKE <span className="detail-value">{percent(prediction?.score)}</span></span>
        </td></tr>
      </tbody>
    </table>
    {result.error && <p className="inline-error" role="alert">{result.error}</p>}
  </article>;
}

export default function App() {
  const [theme, setTheme] = useState<Theme>(() => document.documentElement.dataset.theme === 'light' ? 'light' : 'dark');
  const [selection, setSelection] = useState<ImageSelection | null>(null);
  const [results, setResults] = useState<Partial<Record<ModelKind, Result>>>({});
  const [dbscanCoverage, setDbscanCoverage] = useState<number>();
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function loadCoverage() {
      try {
        const response = await fetch('/api/dbscan', { signal: controller.signal });
        if (!response.ok) return;
        const { cobertura } = await response.json();
        if (!controller.signal.aborted && Number.isFinite(cobertura) && cobertura >= 0 && cobertura <= 1) {
          setDbscanCoverage(cobertura);
        }
      } catch {}
    }
    void loadCoverage();
    return () => controller.abort();
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#101614' : '#fafafa');
    try { localStorage.setItem('real-o-ia-theme', theme); } catch {}
  }, [theme]);

  useEffect(() => {
    if (!selection) return;
    const controller = new AbortController();
    for (const kind of kinds) {
      const update = (result: Result) => {
        if (!controller.signal.aborted) setResults(previous => ({ ...previous, [kind]: result }));
      };
      void predictImage(kind, selection.file, controller.signal)
        .then(value => update({ value }))
        .catch(error => update({ error: message(error) }));
    }
    return () => {
      controller.abort();
    };
  }, [selection]);

  useEffect(() => () => {
    if (selection) URL.revokeObjectURL(selection.url);
  }, [selection]);

  const selectFile = useCallback((file?: File) => {
    if (!file) return;
    setDragging(false);
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 15 * 1024 * 1024 || !file.size) {
      setError('Selecciona una imagen JPG, PNG o WebP de hasta 15 MB.');
      return;
    }
    setError(null);
    setResults({ cnn: { busy: true }, kmeans: { busy: true }, dbscan: { busy: true } });
    setSelection({ file, url: URL.createObjectURL(file) });
  }, []);

  useEffect(() => {
    function pasteImage(event: ClipboardEvent) {
      if (event.defaultPrevented) return;
      const target = event.target;
      if (target instanceof HTMLElement && target.closest('input, textarea, [contenteditable]:not([contenteditable="false"])')) return;
      const images = Array.from(event.clipboardData?.items ?? [])
        .filter(item => item.kind === 'file' && item.type.startsWith('image/'));
      if (images.length === 0) return;
      event.preventDefault();
      if (images.length > 1) {
        setError('Pega una sola imagen para analizarla.');
        return;
      }
      const file = images[0].getAsFile();
      if (file) void selectFile(file);
      else setError('No se pudo leer la imagen del portapapeles. Prueba con Subir imagen.');
    }
    document.addEventListener('paste', pasteImage);
    return () => document.removeEventListener('paste', pasteImage);
  }, [selectFile]);
  function clear() {
    setSelection(null);
    setResults({});
    setError(null);
    setDragging(false);
    if (fileInput.current) fileInput.current.value = '';
  }

  const labels = kinds.map(kind => results[kind]?.value?.label);
  const determinate = labels.every(label => label === 'REAL' || label === 'FAKE');
  const agreement = determinate ? labels.every(label => label === labels[0]) : null;
  const agreementText = agreement === true ? 'Los tres modelos coinciden'
    : agreement === false ? 'Los modelos discrepan'
    : labels.includes('INCIERTO') ? 'La CNN devolvió un resultado incierto'
    : labels.includes('INDETERMINADO') ? 'DBSCAN devolvió un resultado indeterminado'
    : kinds.some(kind => results[kind]?.busy) ? 'Analizando imagen…'
    : selection ? 'No hay resultados de los tres modelos' : 'Esperando una imagen';

  return <>
    <header className="topbar"><div className="topbar-inner">
      <button className="theme-toggle" type="button" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
        aria-label={theme === 'dark' ? 'Activar modo claro' : 'Activar modo oscuro'} title={theme === 'dark' ? 'Activar modo claro' : 'Activar modo oscuro'}>
        <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
      </button>
    </div></header>
    <main className="workspace" id="main">
      <section className="image-workspace" aria-label="Imagen de entrada">
        <input className="visually-hidden" ref={fileInput} type="file" accept="image/jpeg,image/png,image/webp" aria-label="Seleccionar imagen JPG, PNG o WebP"
          onChange={event => { void selectFile(event.currentTarget.files?.[0]); event.currentTarget.value = ''; }} tabIndex={-1} />
        <button type="button" className={`dropzone ${dragging ? 'dragging' : ''} ${selection ? 'has-image' : ''}`}
          aria-label={selection ? 'Cambiar imagen' : 'Subir una imagen para comenzar'} onClick={() => fileInput.current?.click()}
          onDragOver={event => { event.preventDefault(); setDragging(true); }}
          onDragLeave={event => { if (!event.currentTarget.contains(event.relatedTarget as Node)) setDragging(false); }}
          onDrop={event => { event.preventDefault(); if (event.dataTransfer.files.length > 1) { setDragging(false); setError('Selecciona una sola imagen para comparar los modelos.'); return; } void selectFile(event.dataTransfer.files[0]); }}>
          {selection ? <img className="original-image" src={selection.url} alt={`Imagen seleccionada: ${selection.file.name}`} /> : <span className="dropzone-content">
            <Icon name="image" className="image-icon" />
            <span className="upload-prompt">{dragging ? 'Suelta aquí tu imagen' : 'Sube una imagen para comenzar'}</span>
            <span className="upload-hint">JPG, PNG o WebP · hasta 15 MB<br />También puedes pegar una imagen con Ctrl+V o Cmd+V.</span>
          </span>}
        </button>
        {error && <p className="inline-error upload-error" role="alert">{error}</p>}
        <div className="image-bottom">
          <div className="image-actions">
            <button className="button primary" type="button" onClick={() => fileInput.current?.click()}><Icon name="upload" />Subir imagen</button>
            <button className="button secondary" type="button" onClick={clear} disabled={!selection && !error}><Icon name="clear" />Limpiar</button>
          </div>
        </div>
      </section>
      <section className="comparison" aria-label="Comparación de modelos">
        <div className="model-grid">
          {kinds.map(kind => <ModelColumn key={kind} kind={kind} result={results[kind] ?? {}} coverage={kind === 'dbscan' ? dbscanCoverage : undefined} />)}
        </div>
        <div className={`agreement${agreement === null ? '' : agreement ? ' matches' : ' differs'}`} role="status">
          <h2>Acuerdo entre modelos</h2><p>{agreementText}</p>
        </div>
      </section>
    </main>
  </>;
}
