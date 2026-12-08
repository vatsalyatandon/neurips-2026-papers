/** Sortable, filterable institution table. */
const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T | null;
const base = () => (document.documentElement.dataset.base || '/').replace(/\/$/, '');
const u = (p: string) => `${base()}/${p.replace(/^\//, '')}`;

let all: any[] = [];
let rows: any[] = [];
let shown = 120;
let sortKey = 'papers';
let sortDir = -1;

function esc(s: string): string { return String(s ?? ''); }

function render() {
  const q = (($('#inst-q') as HTMLInputElement)?.value || '').toLowerCase().trim();
  const type = ($('#inst-type') as HTMLSelectElement)?.value || '';
  const country = ($('#inst-country') as HTMLSelectElement)?.value || '';
  rows = all.filter((x) => {
    if (type && x.type !== type) return false;
    if (country && x.country !== country) return false;
    if (q && !(x.canonical.toLowerCase().includes(q) ||
      (x.variants || []).some((v: string) => v.toLowerCase().includes(q)))) return false;
    return true;
  });
  rows.sort((a, b) => {
    if (sortKey === 'canonical') return sortDir * a.canonical.localeCompare(b.canonical);
    if (sortKey === 'country') return sortDir * String(a.country).localeCompare(String(b.country));
    return sortDir * ((a[sortKey] || 0) - (b[sortKey] || 0));
  });
  const body = $('#inst-body');
  if (!body) return;
  body.innerHTML = '';
  for (const x of rows.slice(0, shown)) {
    const tr = document.createElement('tr');
    const rank = document.createElement('td'); rank.className = 'num'; rank.textContent = String(x.rank || '');
    const name = document.createElement('td');
    const a = document.createElement('a'); a.href = u(`institutions/${x.slug}/`); a.textContent = x.canonical; name.appendChild(a);
    const type = document.createElement('td'); type.textContent = x.type || 'unknown';
    const country = document.createElement('td'); country.textContent = x.country || 'unknown';
    const papers = document.createElement('td'); papers.className = 'num'; papers.textContent = x.papers.toLocaleString();
    const oral = document.createElement('td'); oral.className = 'num'; oral.textContent = String(x.oral);
    const spot = document.createElement('td'); spot.className = 'num'; spot.textContent = String(x.spotlight);
    const theme = document.createElement('td'); theme.textContent = x.top_theme_label || '';
    tr.append(rank, name, type, country, papers, oral, spot, theme);
    body.appendChild(tr);
  }
  const count = $('#inst-count');
  if (count) count.textContent = `${rows.length.toLocaleString()} institutions`;
  const more = $('#inst-more') as HTMLButtonElement | null;
  if (more) more.hidden = shown >= rows.length;
}

async function boot() {
  all = await fetch(u('data/institutions.json')).then((r) => r.json());
  const type = $('#inst-type') as HTMLSelectElement;
  const types = [...new Set(all.map((x) => x.type))].sort();
  for (const t of types) { const o = document.createElement('option'); o.value = t; o.textContent = t; type.appendChild(o); }
  const country = $('#inst-country') as HTMLSelectElement;
  const countries = [...new Set(all.map((x) => x.country))].sort();
  for (const c of countries) { const o = document.createElement('option'); o.value = c; o.textContent = c; country.appendChild(o); }
  render();
  $('#inst-q')?.addEventListener('input', () => { shown = 120; render(); });
  type.addEventListener('change', () => { shown = 120; render(); });
  country.addEventListener('change', () => { shown = 120; render(); });
  $('#inst-more')?.addEventListener('click', () => { shown += 200; render(); });
  document.querySelectorAll<HTMLElement>('th[data-sort]').forEach((th) => {
    th.addEventListener('click', () => {
      const k = th.dataset.sort!;
      if (sortKey === k) sortDir *= -1; else { sortKey = k; sortDir = k === 'canonical' || k === 'country' ? 1 : -1; }
      render();
    });
  });
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
