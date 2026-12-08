/** Client-side lexical search + filters over the slim index. */
type Row = [number, string, string, number, number, number, number, number, number, number, number, number];

const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T | null;
const base = () => (document.documentElement.dataset.base || '/').replace(/\/$/, '');
const u = (p: string) => `${base()}/${p.replace(/^\//, '')}`;

let index: any = null;
let lookups: any = null;
let search: any = null;
let hay: { title: string; one: string; authors: string; insts: string; tags: string }[] = [];
let rows: Row[] = [];
let limit = 60;
let last: Row[] = [];
let lastI: number[] = [];

const TYPE_ORDER: Record<string, number> = { Oral: 0, Spotlight: 1, Poster: 2, '': 3 };

function params() { return new URLSearchParams(location.search); }
function sync() {
  const p = params();
  const q = ($('#q') as HTMLInputElement)?.value.trim() || '';
  const set = (k: string, v: string) => { v ? p.set(k, v) : p.delete(k); };
  set('q', q);
  for (const k of ['track', 'type', 'theme', 'topic', 'ptype', 'city', 'sector']) {
    set(k, (($('#' + k) as HTMLSelectElement)?.value) || '');
  }
  const url = location.pathname + (p.toString() ? '?' + p.toString() : '');
  history.replaceState(null, '', url);
  const map = $('#map-link') as HTMLAnchorElement | null;
  if (map) map.href = u('map/') + (p.toString() ? '?' + p.toString() : '');
}

function option(sel: HTMLSelectElement, value: string, label: string) {
  const o = document.createElement('option');
  o.value = value; o.textContent = label;
  sel.appendChild(o);
}

function fillTopics() {
  const sel = $('#topic') as HTMLSelectElement;
  const themeId = ($('#theme') as HTMLSelectElement).value;
  const current = sel.value;
  sel.innerHTML = '';
  option(sel, '', 'All topics');
  for (const t of lookups.topics) {
    if (themeId && t.theme !== themeId) continue;
    option(sel, t.id, t.label || t.id);
  }
  if ([...sel.options].some((o) => o.value === current)) sel.value = current;
}

function badge(text: string, cls = ''): HTMLSpanElement {
  const s = document.createElement('span');
  s.className = 'badge ' + cls;
  s.textContent = text;
  return s;
}

function render() {
  const q = (($('#q') as HTMLInputElement)?.value || '').toLowerCase().trim();
  const tokens = q.split(/[^a-z0-9+.-]+/).filter((t) => t.length >= 2);
  const f = {
    track: ($('#track') as HTMLSelectElement)?.value || '',
    type: ($('#type') as HTMLSelectElement)?.value || '',
    theme: ($('#theme') as HTMLSelectElement)?.value || '',
    topic: ($('#topic') as HTMLSelectElement)?.value || '',
    ptype: ($('#ptype') as HTMLSelectElement)?.value || '',
    city: ($('#city') as HTMLSelectElement)?.value || '',
    sector: ($('#sector') as HTMLSelectElement)?.value || '',
  };

  const scored: { r: Row; i: number; s: number }[] = [];
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (f.track && lookups.tracks[r[7]] !== f.track) continue;
    if (f.type && lookups.types[r[8]] !== f.type) continue;
    if (f.theme && lookups.themes[r[5]]?.id !== f.theme) continue;
    if (f.topic && lookups.topics[r[6]]?.id !== f.topic) continue;
    if (f.ptype && lookups.paper_types[r[11]] !== f.ptype) continue;
    if (f.sector && lookups.sectors[r[10]] !== f.sector) continue;
    if (f.city) {
      const sess = lookups.sessions[r[9]];
      if (!sess || sess.city !== f.city) continue;
    }
    let score = 0;
    if (tokens.length) {
      const h = hay[i];
      let all = true;
      for (const t of tokens) {
        let s = 0;
        if (h.title.includes(t)) s += 6;
        if (h.tags.includes(t)) s += 4;
        if (h.one.includes(t)) s += 3;
        if (h.authors.includes(t)) s += 2;
        if (h.insts.includes(t)) s += 2;
        if (!s) { all = false; break; }
        score += s;
      }
      if (!all) continue;
    }
    scored.push({ r, i, s: score });
  }

  scored.sort((a, b) => b.s - a.s ||
    (TYPE_ORDER[lookups.types[a.r[8]]] ?? 3) - (TYPE_ORDER[lookups.types[b.r[8]]] ?? 3) ||
    a.r[1].localeCompare(b.r[1]));
  last = scored.map((x) => x.r);
  lastI = scored.map((x) => x.i);

  const count = $('#count');
  if (count) count.textContent = `${last.length.toLocaleString()} paper${last.length === 1 ? '' : 's'}`;
  paint(0);
  sync();
}

let rendered = 0;
function paint(appendFrom: number) {
  const box = $('#results');
  if (!box) return;
  if (appendFrom === 0) { box.innerHTML = ''; rendered = 0; }
  const slice = last.slice(rendered, rendered + limit);
  for (let k = 0; k < slice.length; k++) {
    const r = slice[k];
    const i = lastI[rendered + k];
    const s = search.papers[i];
    const a = document.createElement('a');
    a.className = 'card-paper';
    a.href = u(`papers/${r[0]}/`);
    const t = document.createElement('span'); t.className = 't'; t.textContent = r[1];
    a.appendChild(t);
    if (r[2]) {
      const l = document.createElement('span'); l.className = 'l';
      l.textContent = r[2];
      const mark = document.createElement('span'); mark.className = 'ai-mark'; mark.title = 'AI-generated from the abstract'; mark.textContent = ' ✦';
      l.appendChild(mark);
      a.appendChild(l);
    }
    const f = document.createElement('span'); f.className = 'f';
    const ty = lookups.types[r[8]];
    if (ty) f.appendChild(badge(ty, 't-' + ty.toLowerCase()));
    const theme = lookups.themes[r[5]];
    if (theme) f.appendChild(badge(theme.label, ''));
    const sess = lookups.sessions[r[9]];
    if (sess?.city) f.appendChild(badge(sess.city, ''));
    const firstInst = (s?.[1] || [])
      .map((x: number) => search.institutions[x]).find(Boolean);
    if (firstInst) f.appendChild(badge(firstInst, ''));
    a.appendChild(f);
    const authors = (s?.[0] || []).slice(0, 4).map((x: number) => search.authors[x]).join(', ');
    if (authors) {
      const au = document.createElement('span'); au.className = 'paper-meta'; au.textContent = authors;
      a.appendChild(au);
    }
    box.appendChild(a);
  }
  rendered += slice.length;
  const more = $('#more') as HTMLButtonElement | null;
  if (more) more.hidden = rendered >= last.length;
}

function reset() {
  for (const k of ['q', 'track', 'type', 'theme', 'topic', 'ptype', 'city', 'sector']) {
    const el = $('#' + k) as HTMLInputElement | HTMLSelectElement | null;
    if (el) el.value = '';
  }
  fillTopics();
  render();
}

async function boot() {
  const p = params();
  const [i, l, s] = await Promise.all([
    fetch(u('data/index.json')).then((r) => r.json()),
    fetch(u('data/lookups.json')).then((r) => r.json()),
    fetch(u('data/search.json')).then((r) => r.json()),
  ]);
  index = i; lookups = l; search = s;
  rows = index.papers as Row[];
  hay = rows.map((r, i) => ({
    title: r[1].toLowerCase(),
    one: (r[2] || '').toLowerCase(),
    authors: (s.papers[i][0] || []).map((x: number) => s.authors[x]).join(' ').toLowerCase(),
    insts: (s.papers[i][1] || []).map((x: number) => s.institutions[x]).join(' ').toLowerCase(),
    tags: (s.papers[i][2] || []).map((x: number) => s.tags[x]).join(' ').toLowerCase(),
  }));

  const track = $('#track') as HTMLSelectElement;
  option(track, '', 'All tracks');
  lookups.tracks.forEach((t: string) => option(track, t, t || 'Not listed'));
  const type = $('#type') as HTMLSelectElement;
  option(type, '', 'All types');
  lookups.types.forEach((t: string) => option(type, t, t || 'Not listed'));
  const theme = $('#theme') as HTMLSelectElement;
  option(theme, '', 'All themes');
  lookups.themes.forEach((t: any) => option(theme, t.id, t.label || t.id));
  const ptype = $('#ptype') as HTMLSelectElement;
  option(ptype, '', 'All paper types');
  lookups.paper_types.forEach((t: string) => { if (t) option(ptype, t, t.replaceAll('_', ' ')); });
  const city = $('#city') as HTMLSelectElement;
  option(city, '', 'All hubs');
  lookups.cities.forEach((t: string) => option(city, t, t));
  const sector = $('#sector') as HTMLSelectElement;
  option(sector, '', 'All institution types');
  lookups.sectors.forEach((t: string) => option(sector, t, t));
  fillTopics();

  const q = $('#q') as HTMLInputElement;
  q.value = p.get('q') || '';
  for (const k of ['track', 'type', 'theme', 'ptype', 'city', 'sector']) {
    const v = p.get(k) || '';
    const el = $('#' + k) as HTMLSelectElement | null;
    if (el && [...el.options].some((o) => o.value === v)) el.value = v;
  }
  fillTopics();
  const tv = p.get('topic') || '';
  const topicEl = $('#topic') as HTMLSelectElement;
  if ([...topicEl.options].some((o) => o.value === tv)) topicEl.value = tv;

  let timer = 0;
  q.addEventListener('input', () => {
    clearTimeout(timer);
    timer = window.setTimeout(render, 120);
  });
  for (const k of ['track', 'type', 'theme', 'ptype', 'city', 'sector', 'topic']) {
    $('#' + k)?.addEventListener('change', () => {
      if (k === 'theme') fillTopics();
      render();
    });
  }
  $('#reset')?.addEventListener('click', reset);
  $('#more')?.addEventListener('click', () => paint(rendered));
  render();
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
