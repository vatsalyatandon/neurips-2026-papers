export const BASE = import.meta.env.BASE_URL;

/** Prefix an internal path with the deploy base (GitHub Pages project path). */
export function url(path: string): string {
  const b = BASE.endsWith('/') ? BASE.slice(0, -1) : BASE;
  return `${b}/${String(path || '').replace(/^\/+/, '')}`;
}

export const SITE_NAME = 'NeurIPS 2026 Explorer';
export const AI_LABEL = 'AI-generated from the abstract';

export function formatDate(iso: string): string {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

export function pct(n: number, d: number): string {
  return d ? `${((100 * n) / d).toFixed(1)}%` : '–';
}
