import { url } from './site';

const ESC: Record<string, string> = {
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
};

/**
 * Escape a generated brief and turn [123, 456] citation lists into paper links.
 * Generated text is never trusted as HTML.
 */
export function briefHtml(text: string): string {
  const safe = String(text || '').replace(/[&<>"']/g, (c) => ESC[c]);
  return safe.replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (_m, ids: string) => {
    const links = ids.split(',').map((id) => id.trim()).filter(Boolean)
      .map((id) => `<a class="cite-link" href="${url(`/papers/${id}/`)}" title="Paper ${id}">${id}</a>`)
      .join(' ');
    return `<span class="cite-links">${links}</span>`;
  });
}
