/** Keep/skip deck with swipe, keyboard, localStorage and exports. */
type Row = [number, string, string, number, number, number, number, number, number, number, number, number];
const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T | null;
const base = () => (document.documentElement.dataset.base || '/').replace(/\/$/, '');
const u = (p: string) => `${base()}/${p.replace(/^\//, '')}`;
const SAVED = 'n26-saved-v1';
const DECIDED = 'n26-triage-v1';
const SCOPE = 'n26-triage-scope-v1';

let rows: Row[] = [];
let lookups: any = null;
let search: any = null;
let pool: number[] = [];
let pos = 0;
let saved = new Set<number>();
let decided: Record<string, string> = {};
let history: { i: number; act: string; wasSaved: boolean }[] = [];
let swipeX = 0;

function load() {
  try { saved = new Set(JSON.parse(localStorage.getItem(SAVED) || '[]')); } catch { saved = new Set(); }
  try { decided = JSON.parse(localStorage.getItem(DECIDED) || '{}'); } catch { decided = {}; }
}
function persist() {
  try {
    localStorage.setItem(SAVED, JSON.stringify([...saved]));
    localStorage.setItem(DECIDED, JSON.stringify(decided));
  } catch {}
}

function seedOf(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}
function rng(seed: number) { return () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

function scopeKey(): string {
  return [($('#scope-theme') as HTMLSelectElement)?.value || '', ($('#scope-topic') as HTMLSelectElement)?.value || '', ($('#scope-type') as HTMLSelectElement)?.value || ''].join('|');
}

function buildPool() {
  const th = ($('#scope-theme') as HTMLSelectElement)?.value || '';
  const tp = ($('#scope-topic') as HTMLSelectElement)?.value || '';
  const ty = ($('#scope-type') as HTMLSelectElement)?.value || '';
  const key = scopeKey();
  try { localStorage.setItem(SCOPE, key); } catch {}
  const basePool = rows.map((r, i) => ({ r, i }))
    .filter(({ r }) => (!th || lookups.themes[r[5]]?.id === th) &&
      (!tp || lookups.topics[r[6]]?.id === tp) &&
      (!ty || lookups.types[r[8]] === ty))
    .filter(({ r }) => !decided[String(r[0])])
    .map(({ i }) => i);
  const rand = rng(seedOf(key));
  for (let i = basePool.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [basePool[i], basePool[j]] = [basePool[j], basePool[i]];
  }
  pool = basePool;
  pos = 0;
}

function meta(r: Row): string {
  return [lookups.types[r[8]], lookups.tracks[r[7]], lookups.themes[r[5]]?.label].filter(Boolean).join(' · ');
}

function renderCard() {
  const card = $('#tcard');
  if (!card) return;
  const left = pool.length - pos;
  const prog = $('#progress');
  if (prog) prog.textContent = `${left.toLocaleString()} left · ${saved.size.toLocaleString()} kept`;
  if (pos >= pool.length) {
    card.style.display = 'none';
    const empty = $('#deck-empty');
    if (empty) empty.hidden = false;
    return;
  }
  card.style.display = '';
  const empty = $('#deck-empty');
  if (empty) empty.hidden = true;
  const r = rows[pool[pos]];
  card.innerHTML = '';
  const h = document.createElement('h3'); h.textContent = r[1]; card.appendChild(h);
  if (r[2]) { const p = document.createElement('p'); p.className = 'muted'; p.textContent = r[2]; card.appendChild(p); }
  const m = document.createElement('div'); m.className = 'paper-meta'; m.textContent = meta(r); card.appendChild(m);
  const tags = search.papers[pool[pos]][2].map((x: number) => search.tags[x]);
  if (tags.length) {
    const box = document.createElement('div'); box.className = 'tags';
    for (const t of tags) { const s = document.createElement('span'); s.className = 'chip'; s.textContent = t; box.appendChild(s); }
    card.appendChild(box);
  }
  const hint = document.createElement('div'); hint.className = 'hint';
  hint.textContent = '← skip · → keep · enter open · swipe on touch';
  card.appendChild(hint);
  card.style.transform = '';
}

function act(kind: 'keep' | 'skip' | 'open') {
  if (pos >= pool.length) return;
  const i = pool[pos];
  const r = rows[i];
  if (kind === 'open') { window.open(u(`papers/${r[0]}/`), '_blank', 'noopener'); return; }
  history.push({ i, act: kind, wasSaved: saved.has(r[0]) });
  if (kind === 'keep') saved.add(r[0]);
  decided[String(r[0])] = kind;
  persist();
  pos++;
  renderSaved();
  renderCard();
}

function undo() {
  const last = history.pop();
  if (!last) return;
  const r = rows[last.i];
  delete decided[String(r[0])];
  if (!last.wasSaved) saved.delete(r[0]);
  persist();
  pos = Math.max(0, pos - 1);
  renderSaved();
  renderCard();
}

function renderSaved() {
  const list = $('#saved-list');
  const count = $('#saved-count');
  if (count) count.textContent = `${saved.size} saved`;
  if (!list) return;
  list.innerHTML = '';
  const ids = [...saved];
  if (!ids.length) {
    const li = document.createElement('li'); li.className = 'small muted'; li.textContent = 'Nothing kept yet.'; list.appendChild(li);
    return;
  }
  for (const id of ids) {
    const i = rows.findIndex((r) => r[0] === id);
    if (i < 0) continue;
    const r = rows[i];
    const li = document.createElement('li');
    const a = document.createElement('a'); a.href = u(`papers/${id}/`); a.textContent = r[1]; a.className = 'paper-title';
    const rm = document.createElement('button'); rm.className = 'chip'; rm.type = 'button'; rm.textContent = 'remove'; rm.style.marginLeft = '.4rem';
    rm.addEventListener('click', () => { saved.delete(id); delete decided[String(id)]; persist(); renderSaved(); renderCard(); });
    li.appendChild(a); li.appendChild(rm);
    list.appendChild(li);
  }
}

function csv(): string {
  const head = ['id', 'title', 'authors', 'type', 'track', 'city', 'session', 'theme', 'url'];
  const lines = [head.join(',')];
  for (const id of saved) {
    const i = rows.findIndex((r) => r[0] === id);
    if (i < 0) continue;
    const r = rows[i];
    const sess = lookups.sessions[r[9]];
    const authors = (search.papers[i][0] || []).map((x: number) => search.authors[x]).join('; ');
    const cells = [r[0], r[1], authors, lookups.types[r[8]], lookups.tracks[r[7]],
      sess?.city || '', sess?.label || '', lookups.themes[r[5]]?.label || '', `${location.origin}${u(`papers/${r[0]}/`)}`];
    lines.push(cells.map((x) => `"${String(x ?? '').replaceAll('"', '""')}"`).join(','));
  }
  return lines.join('\n');
}

function markdown(): string {
  const out = ['# My NeurIPS 2026 reading list', ''];
  for (const id of saved) {
    const i = rows.findIndex((r) => r[0] === id);
    if (i < 0) continue;
    const r = rows[i];
    const sess = lookups.sessions[r[9]];
    const abs = `${location.origin}${u(`papers/${r[0]}/`)}`;
    out.push(`- [${r[1]}](${abs}) — ${r[2] || ''}${sess ? ` _(${sess.label})_` : ''}`);
  }
  return out.join('\n') + '\n';
}

function download(name: string, text: string, type: string) {
  const blob = new Blob([text], { type });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function fillTopics() {
  const sel = $('#scope-topic') as HTMLSelectElement;
  const th = ($('#scope-theme') as HTMLSelectElement).value;
  const cur = sel.value;
  sel.innerHTML = '<option value="">All topics</option>';
  for (const t of lookups.topics) {
    if (th && t.theme !== th) continue;
    const o = document.createElement('option'); o.value = t.id; o.textContent = t.label || t.id; sel.appendChild(o);
  }
  if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
}

function swipe(card: HTMLElement) {
  card.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse') return;
    swipeX = e.clientX; card.setPointerCapture(e.pointerId);
    card.style.transition = 'none';
  });
  card.addEventListener('pointermove', (e) => {
    if (!swipeX) return;
    const dx = e.clientX - swipeX;
    card.style.transform = `translateX(${dx}px) rotate(${dx / 40}deg)`;
    card.style.opacity = String(Math.max(0.4, 1 - Math.abs(dx) / 400));
  });
  const end = (e: PointerEvent) => {
    if (!swipeX) return;
    const dx = e.clientX - swipeX;
    card.style.transition = 'transform .18s ease, opacity .18s ease';
    swipeX = 0;
    if (dx > 90) { card.style.transform = 'translateX(140%)'; setTimeout(() => act('keep'), 120); }
    else if (dx < -90) { card.style.transform = 'translateX(-140%)'; setTimeout(() => act('skip'), 120); }
    else { card.style.transform = ''; card.style.opacity = ''; }
  };
  card.addEventListener('pointerup', end);
  card.addEventListener('pointercancel', end);
}

async function boot() {
  load();
  const [i, l, s] = await Promise.all([
    fetch(u('data/index.json')).then((r) => r.json()),
    fetch(u('data/lookups.json')).then((r) => r.json()),
    fetch(u('data/search.json')).then((r) => r.json()),
  ]);
  rows = i.papers; lookups = l; search = s;
  const th = $('#scope-theme') as HTMLSelectElement;
  lookups.themes.forEach((t: any) => { const o = document.createElement('option'); o.value = t.id; o.textContent = t.label; th.appendChild(o); });
  const ty = $('#scope-type') as HTMLSelectElement;
  lookups.types.forEach((t: string) => { if (t) { const o = document.createElement('option'); o.value = t; o.textContent = t; ty.appendChild(o); } });
  fillTopics();
  try {
    const k = localStorage.getItem(SCOPE);
    if (k) {
      const [a, b, c] = k.split('|');
      if (a) th.value = a; fillTopics(); if (b) ($('#scope-topic') as HTMLSelectElement).value = b; if (c) ty.value = c;
    }
  } catch {}
  buildPool();
  renderCard();
  renderSaved();

  th.addEventListener('change', () => { fillTopics(); buildPool(); renderCard(); });
  $('#scope-topic')?.addEventListener('change', () => { buildPool(); renderCard(); });
  ty.addEventListener('change', () => { buildPool(); renderCard(); });
  $('#restart')?.addEventListener('click', () => { buildPool(); renderCard(); });
  for (const b of document.querySelectorAll<HTMLButtonElement>('[data-act]')) {
    b.addEventListener('click', () => act(b.dataset.act as any));
  }
  $('#saved-undo')?.addEventListener('click', undo);
  $('#clear-saved')?.addEventListener('click', () => {
    if (!confirm('Clear all saved papers? This cannot be undone.')) return;
    saved.clear(); decided = {}; history = []; persist(); renderSaved(); buildPool(); renderCard();
  });
  $('#export-md')?.addEventListener('click', () => download('neurips-2026-reading-list.md', markdown(), 'text/markdown'));
  $('#export-csv')?.addEventListener('click', () => download('neurips-2026-reading-list.csv', csv(), 'text/csv'));
  document.addEventListener('keydown', (e) => {
    if ((e.target as HTMLElement)?.tagName === 'INPUT' || (e.target as HTMLElement)?.tagName === 'SELECT') return;
    if (e.key === 'ArrowRight' || e.key === ' ') { e.preventDefault(); act('keep'); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); act('skip'); }
    else if (e.key === 'Enter' || e.key === 'ArrowDown') { e.preventDefault(); act('open'); }
    else if (e.key === 'Backspace') { e.preventDefault(); undo(); }
  });
  const card = $('#tcard');
  if (card) swipe(card);
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
