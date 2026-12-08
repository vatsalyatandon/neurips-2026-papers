/** Canvas map of all papers. No WebGL, batched by colour, 9k points. */
type Row = [number, string, string, number, number, number, number, number, number, number, number, number];
const $ = <T extends HTMLElement>(s: string) => document.querySelector(s) as T | null;
const base = () => (document.documentElement.dataset.base || '/').replace(/\/$/, '');
const u = (p: string) => `${base()}/${p.replace(/^\//, '')}`;

const COLORS: Record<string, string[]> = {
  theme: [],
  type: { Oral: '#d97706', Spotlight: '#7c3aed', Poster: '#2b6cb0', '': '#9aa3b2' } as any,
  track: ['#2b6cb0', '#2f855a', '#b7791f', '#9b2c2c', '#6b46c1', '#4a5568', '#9aa3b2', '#9aa3b2'],
  sector: { academia: '#2f855a', industry: '#c05621', mixed: '#6b46c1', unknown: '#9aa3b2' } as any,
  city: { Sydney: '#0e7490', Atlanta: '#b45309', Paris: '#7c3aed', '': '#9aa3b2' } as any,
};

let rows: Row[] = [];
let lookups: any = null;
let canvas: HTMLCanvasElement;
let ctx: CanvasRenderingContext2D;
let scale = 500, tx = 0, ty = 0;
let colorMode = 'theme';
let visible: boolean[] = [];
let selected: number | null = null;
let hover: number | null = null;
let dragging = false;
let moved = false;
let last = { x: 0, y: 0 };
let pinch = 0;
const pointers = new Map<number, { x: number; y: number }>();

const filter = () => {
  const f = {
    theme: ($('#f-theme') as HTMLSelectElement)?.value || '',
    type: ($('#f-type') as HTMLSelectElement)?.value || '',
    track: ($('#f-track') as HTMLSelectElement)?.value || '',
    city: ($('#f-city') as HTMLSelectElement)?.value || '',
    sector: ($('#f-sector') as HTMLSelectElement)?.value || '',
  };
  const onlySel = ($('#f-selected') as HTMLInputElement)?.checked;
  visible = rows.map((r) => {
    if (f.theme && lookups.themes[r[5]]?.id !== f.theme) return false;
    if (f.type && lookups.types[r[8]] !== f.type) return false;
    if (f.track && lookups.tracks[r[7]] !== f.track) return false;
    if (f.sector && lookups.sectors[r[10]] !== f.sector) return false;
    if (f.city) { const s = lookups.sessions[r[9]]; if (!s || s.city !== f.city) return false; }
    if (onlySel && !['Oral', 'Spotlight'].includes(lookups.types[r[8]])) return false;
    return true;
  });
  const n = visible.filter(Boolean).length;
  const c = $('#shown');
  if (c) c.textContent = `${n.toLocaleString()} of ${rows.length.toLocaleString()} shown`;
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) if (v) p.set(k, v);
  if (onlySel) p.set('selected', '1');
  history.replaceState(null, '', location.pathname + (p.toString() ? '?' + p : ''));
  draw();
};

function resize() {
  const shell = canvas.parentElement!;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const w = shell.clientWidth;
  const h = Math.min(window.innerHeight * 0.72, 720);
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  canvas.style.height = h + 'px';
  if (!tx && !ty) { tx = canvas.width / 2; ty = canvas.height / 2; }
  draw();
}

const world = (x: number, y: number) => ({
  x: tx + x * scale,
  y: ty - y * scale,
});

function colorOf(r: Row): string {
  if (colorMode === 'theme') return lookups.themes[r[5]]?.color || '#9aa3b2';
  if (colorMode === 'type') return COLORS.type[lookups.types[r[8]]] || '#9aa3b2';
  if (colorMode === 'track') return COLORS.track[r[7]] || '#9aa3b2';
  if (colorMode === 'sector') return COLORS.sector[lookups.sectors[r[10]]] || '#9aa3b2';
  if (colorMode === 'city') {
    const s = lookups.sessions[r[9]];
    return COLORS.city[s?.city || ''] || '#9aa3b2';
  }
  return '#9aa3b2';
}

function draw() {
  if (!ctx || !lookups) return;
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const r = Math.max(1.4, Math.min(4, 1.2 + scale / 600)) * dpr;

  const groups = new Map<string, number[]>();
  for (let i = 0; i < rows.length; i++) {
    if (!visible[i]) continue;
    const row = rows[i];
    const x = Math.round(tx + (row[3] / 32767) * scale);
    const y = Math.round(ty - (row[4] / 32767) * scale);
    if (x < -6 || y < -6 || x > W + 6 || y > H + 6) continue;
    const c = colorOf(row);
    let a = groups.get(c);
    if (!a) groups.set(c, (a = []));
    a.push(x, y);
  }
  ctx.globalAlpha = 0.9;
  for (const [color, pts] of groups) {
    ctx.fillStyle = color;
    for (let j = 0; j < pts.length; j += 2) {
      ctx.fillRect(pts[j] - r / 2, pts[j + 1] - r / 2, r, r);
    }
  }
  ctx.globalAlpha = 1;

  // Orals and spotlights on top when not filtering by type.
  if (!($('#f-type') as HTMLSelectElement)?.value) {
    ctx.fillStyle = '#111';
    ctx.globalAlpha = 0.75;
    for (let i = 0; i < rows.length; i++) {
      if (!visible[i]) continue;
      const t = lookups.types[rows[i][8]];
      if (t !== 'Oral' && t !== 'Spotlight') continue;
      const x = tx + (rows[i][3] / 32767) * scale;
      const y = ty - (rows[i][4] / 32767) * scale;
      if (t === 'Oral') ctx.fillRect(x - r, y - r, r * 2, r * 2);
    }
    ctx.globalAlpha = 1;
  }

  if (selected != null) {
    const row = rows[selected];
    const p = world(row[3] / 32767, row[4] / 32767);
    ctx.strokeStyle = '#111'; ctx.lineWidth = 2 * dpr;
    ctx.beginPath(); ctx.arc(p.x, p.y, 7 * dpr, 0, Math.PI * 2); ctx.stroke();
  }
  labels();
}

function labels() {
  const W = canvas.width, H = canvas.height;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const drawLabel = (text: string, x: number, y: number, size: number, color: string, bold = false) => {
    ctx.font = `${bold ? '700 ' : ''}${size * dpr}px system-ui, -apple-system, sans-serif`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 3 * dpr;
    ctx.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue('--panel') || '#fff';
    ctx.strokeText(text, x, y);
    ctx.fillStyle = color;
    ctx.fillText(text, x, y);
  };
  const placed: { x: number; y: number; w: number; h: number }[] = [];
  const fits = (x: number, y: number, w: number, h: number) => {
    for (const p of placed) {
      if (Math.abs(x - p.x) < (w + p.w) / 2 && Math.abs(y - p.y) < (h + p.h) / 2) return false;
    }
    placed.push({ x, y, w, h });
    return true;
  };

  // Theme labels at all zooms.
  for (const t of lookups.themes) {
    if (!t.center) continue;
    if (($('#f-theme') as HTMLSelectElement)?.value && ($('#f-theme') as HTMLSelectElement).value !== t.id) continue;
    const p = world(t.center[0], t.center[1]);
    if (p.x < 20 || p.y < 20 || p.x > W - 20 || p.y > H - 20) continue;
    const fs = Math.max(11, Math.min(16, 11 + scale / 900)) * dpr;
    const w = t.label.length * fs * 0.55;
    if (!fits(p.x, p.y, w, fs + 8)) continue;
    drawLabel(t.label, p.x, p.y, fs / dpr, t.color || '#334', true);
  }
  if (scale > 900) {
    for (const t of lookups.topics) {
      if (!t.center || (t.label || '').length < 3) continue;
      const p = world(t.center[0], t.center[1]);
      if (p.x < 10 || p.y < 10 || p.x > W - 10 || p.y > H - 10) continue;
      const fs = 10 * dpr;
      const w = t.label.length * fs * 0.55;
      if (!fits(p.x, p.y, w, fs + 6)) continue;
      drawLabel(t.label, p.x, p.y, 10, '#445', false);
    }
  }
}

function nearest(mx: number, my: number): number | null {
  let best = -1, bd = 100;
  for (let i = 0; i < rows.length; i++) {
    if (!visible[i]) continue;
    const x = tx + (rows[i][3] / 32767) * scale;
    const y = ty - (rows[i][4] / 32767) * scale;
    const d = (x - mx) ** 2 + (y - my) ** 2;
    if (d < bd) { bd = d; best = i; }
  }
  return best >= 0 ? best : null;
}

function hoverAt(clientX: number, clientY: number) {
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const mx = (clientX - rect.left) * dpr;
  const my = (clientY - rect.top) * dpr;
  const i = nearest(mx, my);
  if (i === hover) return;
  hover = i;
  const tip = $('#map-tip');
  if (!tip) return;
  if (i == null) { tip.style.display = 'none'; return; }
  const r = rows[i];
  tip.innerHTML = '';
  const b = document.createElement('b'); b.textContent = r[1]; tip.appendChild(b);
  if (r[2]) {
    const s = document.createElement('span'); s.textContent = r[2]; s.className = 'small muted'; tip.appendChild(s);
  }
  tip.style.display = 'block';
  const shell = canvas.parentElement!;
  const x = Math.min(clientX - rect.left + 14, shell.clientWidth - 310);
  const y = Math.min(clientY - rect.top + 14, shell.clientHeight - 90);
  tip.style.left = Math.max(6, x) + 'px';
  tip.style.top = Math.max(6, y) + 'px';
}

function selectAt(clientX: number, clientY: number) {
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  const i = nearest((clientX - rect.left) * dpr, (clientY - rect.top) * dpr);
  selected = i;
  const side = $('#map-side');
  if (!side) return;
  if (i == null) { side.classList.remove('show'); draw(); return; }
  const r = rows[i];
  const theme = lookups.themes[r[5]];
  const sess = lookups.sessions[r[9]];
  const type = lookups.types[r[8]];
  side.innerHTML = '';
  const h = document.createElement('b'); h.textContent = r[1]; side.appendChild(h);
  if (r[2]) { const p = document.createElement('p'); p.className = 'small muted'; p.textContent = r[2]; side.appendChild(p); }
  const meta = document.createElement('p'); meta.className = 'small';
  meta.textContent = [type, theme?.label, sess?.label].filter(Boolean).join(' · ');
  side.appendChild(meta);
  const a = document.createElement('a'); a.className = 'btn small primary'; a.href = u(`papers/${r[0]}/`); a.textContent = 'Open paper →';
  side.appendChild(a);
  side.classList.add('show');
  draw();
}

function boot() {
  canvas = document.getElementById('map') as HTMLCanvasElement;
  if (!canvas) return;
  ctx = canvas.getContext('2d', { alpha: true })!;
  const params = new URLSearchParams(location.search);
  Promise.all([
    fetch(u('data/index.json')).then((r) => r.json()),
    fetch(u('data/lookups.json')).then((r) => r.json()),
  ]).then(([i, l]) => {
    rows = i.papers; lookups = l;
    if (!lookups.themes.length) {
      $('#map-empty')?.removeAttribute('hidden');
      return;
    }
    // populate filters
    const th = $('#f-theme') as HTMLSelectElement;
    lookups.themes.forEach((t: any) => { const o = document.createElement('option'); o.value = t.id; o.textContent = t.label; th.appendChild(o); });
    const typeSel = $('#f-type') as HTMLSelectElement;
    lookups.types.forEach((t: string) => { if (t) { const o = document.createElement('option'); o.value = t; o.textContent = t; typeSel.appendChild(o); } });
    const tr = $('#f-track') as HTMLSelectElement;
    lookups.tracks.forEach((t: string) => { if (t) { const o = document.createElement('option'); o.value = t; o.textContent = t; tr.appendChild(o); } });
    const ci = $('#f-city') as HTMLSelectElement;
    lookups.cities.forEach((t: string) => { const o = document.createElement('option'); o.value = t; o.textContent = t; ci.appendChild(o); });
    const se = $('#f-sector') as HTMLSelectElement;
    lookups.sectors.forEach((t: string) => { const o = document.createElement('option'); o.value = t; o.textContent = t; se.appendChild(o); });

    for (const k of ['theme', 'type', 'track', 'city', 'sector']) {
      const v = params.get(k) || '';
      const el = $('#f-' + k) as HTMLSelectElement | null;
      if (el && [...el.options].some((o) => o.value === v)) el.value = v;
    }
    if (params.get('selected')) ($('#f-selected') as HTMLInputElement).checked = true;
    colorMode = params.get('color') || 'theme';
    const cm = $('#color') as HTMLSelectElement;
    if (cm) cm.value = colorMode;

    tx = 0; ty = 0; scale = 0;
    resize();
    fit();
    updateLegend();
    filter();
  });
  window.addEventListener('resize', resize);
}

function fit() {
  let minx = 1e9, maxx = -1e9, miny = 1e9, maxy = -1e9;
  for (const r of rows) {
    const x = r[3] / 32767, y = r[4] / 32767;
    minx = Math.min(minx, x); maxx = Math.max(maxx, x);
    miny = Math.min(miny, y); maxy = Math.max(maxy, y);
  }
  const W = canvas.width, H = canvas.height;
  const s = Math.min(W / Math.max(0.001, maxx - minx), H / Math.max(0.001, maxy - miny)) * 0.9;
  scale = s;
  tx = W / 2 - ((minx + maxx) / 2) * s;
  ty = H / 2 + ((miny + maxy) / 2) * s;
  draw();
}

function peek() {
  // A tiny deterministic pan so the layout does not look perfectly centred.
  tx += 0; ty += 0;
}

document.addEventListener('DOMContentLoaded', () => {
  boot();
  const cm = $('#color') as HTMLSelectElement | null;
  cm?.addEventListener('change', () => { colorMode = cm.value; updateLegend(); draw(); });
  $('#f-theme')?.addEventListener('change', filter);
  $('#f-type')?.addEventListener('change', filter);
  $('#f-track')?.addEventListener('change', filter);
  $('#f-city')?.addEventListener('change', filter);
  $('#f-sector')?.addEventListener('change', filter);
  $('#f-selected')?.addEventListener('change', filter);
  $('#map-reset')?.addEventListener('click', () => {
    (['#f-theme', '#f-type', '#f-track', '#f-city', '#f-sector'] as string[]).forEach((s) => {
      const el = $(s) as HTMLSelectElement | null; if (el) el.value = '';
    });
    const cb = $('#f-selected') as HTMLInputElement | null; if (cb) cb.checked = false;
    selected = null; $('#map-side')?.classList.remove('show'); fit(); filter();
  });
  $('#zoom-in')?.addEventListener('click', () => zoomAt(canvas.width / 2, canvas.height / 2, 1.5));
  $('#zoom-out')?.addEventListener('click', () => zoomAt(canvas.width / 2, canvas.height / 2, 1 / 1.5));
  $('#map-fit')?.addEventListener('click', fit);

  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinch = Math.hypot(a.x - b.x, a.y - b.y);
    } else {
      dragging = true; moved = false; last = { x: e.clientX, y: e.clientY };
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    if (pointers.has(e.pointerId)) pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      const mx = ((a.x + b.x) / 2 - rect.left) * dpr;
      const my = ((a.y + b.y) / 2 - rect.top) * dpr;
      if (pinch) zoomAt(mx, my, d / pinch);
      pinch = d;
      return;
    }
    if (dragging) {
      const dx = e.clientX - last.x, dy = e.clientY - last.y;
      if (Math.abs(dx) + Math.abs(dy) > 1) moved = true;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      tx += dx * dpr; ty += dy * dpr; last = { x: e.clientX, y: e.clientY };
      draw();
    }
    hoverAt(e.clientX, e.clientY);
  });
  canvas.addEventListener('pointerup', (e) => {
    pointers.delete(e.pointerId);
    pinch = 0;
    if (dragging && !moved) selectAt(e.clientX, e.clientY);
    dragging = false;
  });
  canvas.addEventListener('pointerleave', () => { const t = $('#map-tip'); if (t) t.style.display = 'none'; });
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    zoomAt((e.clientX - rect.left) * dpr, (e.clientY - rect.top) * dpr, Math.exp(-e.deltaY * 0.0015));
  }, { passive: false });
});

function updateLegend() {
  const box = $('#legend');
  if (!box || !lookups) return;
  box.innerHTML = '';
  let items: [string, string][] = [];
  if (colorMode === 'theme') items = lookups.themes.map((t: any) => [t.label, t.color || '#9aa3b2']);
  else if (colorMode === 'type') items = [['Oral', COLORS.type.Oral], ['Spotlight', COLORS.type.Spotlight], ['Poster', COLORS.type.Poster]];
  else if (colorMode === 'track') items = lookups.tracks.filter(Boolean).map((t: string, i: number) => [t, COLORS.track[i] || '#9aa3b2']);
  else if (colorMode === 'sector') items = lookups.sectors.map((t: string) => [t, COLORS.sector[t] || '#9aa3b2']);
  else if (colorMode === 'city') items = lookups.cities.map((t: string) => [t, COLORS.city[t] || '#9aa3b2']);
  for (const [label, color] of items) {
    const s = document.createElement('span');
    const i = document.createElement('i'); i.style.background = color;
    s.appendChild(i); s.appendChild(document.createTextNode(label));
    box.appendChild(s);
  }
  box.appendChild(Object.assign(document.createElement('span'), { className: 'zoom-note', textContent: 'Larger square = oral' }));
}

function zoomAt(x: number, y: number, factor: number) {
  const next = Math.max(40, Math.min(60000, scale * factor));
  const f = next / scale;
  tx = x - (x - tx) * f;
  ty = y - (y - ty) * f;
  scale = next;
  draw();
}
