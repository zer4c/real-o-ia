export type Label = 'REAL' | 'FAKE';

export type ModelKind = 'cnn' | 'kmeans' | 'dbscan';
export type ServerPrediction = {
  label: Label | 'INDETERMINADO' | 'INCIERTO';
  score?: number;
  preview?: string;
};

export async function predictImage(kind: ModelKind, file: File, signal: AbortSignal): Promise<ServerPrediction> {
  const response = await fetch(`/api/${kind}`, {
    method: 'POST',
    headers: { 'Content-Type': file.type },
    body: file,
    signal,
  });
  const result = await response.json().catch(() => null);
  if (!response.ok) throw new Error(result?.error ?? 'El servicio de análisis no está disponible.');

  const score = result?.puntuacion_ia;
  const label = result?.prediccion;
  if (kind === 'dbscan' && label === 'INDETERMINADO' && score === null) return { label };
  const validLabel = label === 'REAL' || label === 'FAKE' || (kind === 'cnn' && label === 'INCIERTO');
  if (!validLabel || !Number.isFinite(score) || score < 0 || score > 1) {
    throw new Error('El servicio devolvió un resultado inválido.');
  }
  const preview = kind === 'cnn' && typeof result.preview === 'string'
    ? `data:image/png;base64,${result.preview}` : undefined;
  return { label, score, preview };
}
