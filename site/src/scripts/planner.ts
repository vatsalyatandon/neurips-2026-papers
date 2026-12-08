/** Poster-walk planner: saved papers -> hub/session itinerary, clash flags, .ics. */
import { renderReaderTimes } from './time';
type Row = [number, string, string, number, number, number, number, number, number, number, number, number];
const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T | null;
const base = () => (document.documentElement.dataset.base || '/').replace(/\/$/, '');
const u = (p: string) => `${base()}/${p.replace(/^\//, '')}`;
const abs = (p: string) => `${location.origin}${u(p)}`;
const SAVED = 'n26-saved-v1';
const BLOCK_MS = 90 * 60 * 1000;

let rows: Row[] = [];
let lookups: any = null;
let items: { r: Row; s: any }[] = [];

function loadSaved(): number[] {
  try { return JSON.parse(localStorage.getItem(SAVED) || '[]'); } catch { return []; }
}

function group() {
  const map = new Map<string, { s: any; rows: Row[] }>();
  for (const { r, s } of items) {
    const key = s?.label || 'Session not listed in the source';
    if (!map.has(key)) map.set(key, { s, rows: [] });
    map.get(key)!.rows.push(r);
  }
  return [...map.values()].sort((a, b) => (a.s?.utc || '9999').localeCompare(b.s?.utc || '9999'));
}

function clashes(): Set<number> {
  const out = new Set<number>();
  for (let i = 0; i < items.length; i++) {
    for (let j = i + 1; j < items.length; j++) {
      const a = items[i], b = items[j];
      if (!a.s?.utc || !b.s?.utc) continue;
      const da = new Date(a.s.utc).getTime(), db = new Date(b.s.utc).getTime();
      if (Number.isNaN(da) || Number.isNaN(db)) continue;
      if (Math.abs(da - db) < BLOCK_MS && (a.s.city !== b.s.city || a.s.label !== b.s.label)) {
        out.add(a.r[0]); out.add(b.r[0]);
      }
    }
  }
  return out;
}

function render() {
  const plan = $('#plan');
  if (!plan) return;
  plan.innerHTML = '';
  if (!items.length) {
    const empty = $('#empty'); if (empty) empty.hidden = false;
    const tools = $('#tools'); if (tools) tools.hidden = true;
    return;
  }
  const empty = $('#empty'); if (empty) empty.hidden = true;
  const tools = $('#tools'); if (tools) tools.hidden = false;
  const hub = ($('#hub') as HTMLSelectElement)?.value || '';
  const bad = clashes();
  const byCity = new Map<string, { r: Row; s: any }[]>();
  for (const it of items) {
    const city = it.s?.city || 'Hub not listed';
    if (!byCity.has(city)) byCity.set(city, []);
    byCity.get(city)!.push(it);
  }
  for (const [city, list] of [...byCity.entries()].sort()) {
    const sec = document.createElement('section');
    sec.className = 'hub';
    if (hub && city !== hub) sec.style.opacity = '.62';
    const h = document.createElement('h3');
    const name = document.createElement('span'); name.textContent = city;
    const n = document.createElement('span'); n.className = 'small muted';
    n.textContent = `${list.length} paper${list.length === 1 ? '' : 's'}${hub && city !== hub ? ' · different hub' : ''}`;
    h.appendChild(name); h.appendChild(n); sec.appendChild(h);
    const body = document.createElement('div'); body.className = 'sessions';
    for (const g of group().filter((g) => (g.s?.city || 'Hub not listed') === city)) {
      const box = document.createElement('div'); box.className = 'sess';
      const t = document.createElement('h4');
      t.textContent = g.s ? `${g.s.label} · ${g.s.local_label || 'time not listed'}` : 'Session and time not listed in the source';
      box.appendChild(t);
      for (const r of g.rows.sort((a, b) => a[1].localeCompare(b[1]))) {
        const row = document.createElement('div'); row.className = 'plan-item';
        const id = document.createElement('span'); id.className = 'id'; id.textContent = String(r[0]);
        const a = document.createElement('a'); a.href = u(`papers/${r[0]}/`); a.textContent = r[1];
        row.appendChild(id); row.appendChild(a);
        if (g.s?.utc) {
          const tm = document.createElement('span'); tm.className = 'small muted';
          tm.innerHTML = 'your time: ';
          const time = document.createElement('time'); time.dataset.utc = g.s.utc; time.textContent = '—';
          tm.appendChild(time); row.appendChild(tm);
        }
        if (bad.has(r[0])) {
          const c = document.createElement('span'); c.className = 'clash'; c.textContent = 'time clash';
          c.title = 'Overlaps another saved paper; the source gives no end time, so a 90-minute block is assumed.';
          row.appendChild(c);
        }
        box.appendChild(row);
      }
      body.appendChild(box);
    }
    sec.appendChild(body);
    plan.appendChild(sec);
  }
  const count = $('#plan-count');
  if (count) count.textContent = `${items.length} saved paper${items.length === 1 ? '' : 's'} · ${byCity.size} hub${byCity.size === 1 ? '' : 's'}`;
  renderReaderTimes(plan);
}

function icsEscape(s: string): string {
  return String(s || '').replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/,/g, '\\,').replace(/;/g, '\\;');
}
function dt(d: Date): string {
  return d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
}
function fold(line: string): string {
  const out: string[] = [];
  let rest = line;
  while (rest.length > 73) { out.push(rest.slice(0, 73)); rest = ' ' + rest.slice(73); }
  out.push(rest);
  return out.join('\r\n');
}

function makeIcs(): string {
  const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//NeurIPS 2026 Explorer//EN',
    'CALSCALE:GREGORIAN', 'X-WR-CALNAME:NeurIPS 2026 poster walk'];
  const now = dt(new Date());
  for (const { r, s } of items) {
    if (!s?.utc) continue;
    const start = new Date(s.utc);
    if (Number.isNaN(start.getTime())) continue;
    const end = new Date(start.getTime() + BLOCK_MS);
    L.push('BEGIN:VEVENT');
    L.push(`UID:nips26-${r[0]}@neurips-2026-explorer`);
    L.push(`DTSTAMP:${now}`);
    L.push(`DTSTART:${dt(start)}`);
    L.push(`DTEND:${dt(end)}`);
    L.push(fold(`SUMMARY:${icsEscape(r[1])}`));
    L.push(fold(`LOCATION:${icsEscape(`${s.city} — ${s.label}`)}`));
    L.push(fold(`DESCRIPTION:${icsEscape(`NeurIPS 2026 poster session. The source gives no end time; a 90-minute block is assumed. ${abs(`papers/${r[0]}/`)}`)}`));
    L.push(`URL:${abs(`papers/${r[0]}/`)}`);
    L.push('END:VEVENT');
  }
  L.push('END:VCALENDAR');
  return L.join('\r\n') + '\r\n';
}

function makeMd(): string {
  const out = ['# NeurIPS 2026 poster walk', '', 'Times: venue local. The source gives no session end time.', ''];
  const cities = [...new Set(items.map((x) => x.s?.city || 'Hub not listed'))].sort();
  for (const city of cities) {
    out.push(`## ${city}`, '');
    for (const g of group().filter((g) => (g.s?.city || 'Hub not listed') === city)) {
      out.push(`### ${g.s ? g.s.label : 'Session not listed'}${g.s?.local_label ? ` — ${g.s.local_label}` : ''}`, '');
      for (const r of g.rows) out.push(`- [${r[1]}](${abs(`papers/${r[0]}/`)})`);
      out.push('');
    }
  }
  return out.join('\n');
}

function download(name: string, text: string, type: string) {
  const blob = new Blob([text], { type });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

async function boot() {
  const [i, l] = await Promise.all([
    fetch(u('data/index.json')).then((r) => r.json()),
    fetch(u('data/lookups.json')).then((r) => r.json()),
  ]);
  rows = i.papers; lookups = l;
  const ids = loadSaved();
  const byId = new Map<number, Row>(rows.map((r) => [r[0], r]));
  items = ids.map((id) => byId.get(id)).filter(Boolean).map((r) => ({ r: r as Row, s: lookups.sessions[(r as Row)[9]] }));
  items.sort((a, b) => (a.s?.utc || '9999').localeCompare(b.s?.utc || '9999'));

  const hub = $('#hub') as HTMLSelectElement;
  const counts = new Map<string, number>();
  for (const it of items) if (it.s?.city) counts.set(it.s.city, (counts.get(it.s.city) || 0) + 1);
  hub.innerHTML = '<option value="">All hubs</option>';
  for (const c of lookups.cities) { const o = document.createElement('option'); o.value = c; o.textContent = c; hub.appendChild(o); }
  const best = [...counts.entries()].sort((a, b) => b[1] - a[1])[0];
  if (best) hub.value = best[0];

  render();
  hub.addEventListener('change', render);
  $('#download-ics')?.addEventListener('click', () => download('neurips-2026-poster-walk.ics', makeIcs(), 'text/calendar'));
  $('#download-md')?.addEventListener('click', () => download('neurips-2026-poster-walk.md', makeMd(), 'text/markdown'));
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
