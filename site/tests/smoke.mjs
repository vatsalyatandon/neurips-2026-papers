// Browser smoke test. Run from site/ after `npm run build`.
// Local: CHROME_PATH=/path/to/Chromium node tests/smoke.mjs
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';

const port = Number(process.env.PORT || 4173);
const base = process.env.BASE || '/';
const server = spawn('python3', ['-m', 'http.server', String(port), '--directory', 'dist'], {
  stdio: 'ignore',
});
const nav = (path) => `http://127.0.0.1:${port}${base.replace(/\/$/, '')}/${String(path).replace(/^\//, '')}`;
const errors = [];
const failures = [];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function check(page, path, fn) {
  const before = errors.length;
  await page.goto(nav(path), { waitUntil: 'networkidle' });
  await sleep(250);
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth > document.documentElement.clientWidth + 2);
  if (overflow) failures.push(`${path}: horizontal overflow at 390px`);
  if (fn) await fn();
  if (errors.length > before) failures.push(`${path}: console errors: ${errors.slice(before).join(' | ')}`);
}

let browser;
try {
  await sleep(600);
  browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || undefined,
  });
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));

  await check(page, '/', async () => {
    const h1 = await page.textContent('h1');
    if (!h1) failures.push('/: no h1');
  });

  await check(page, '/papers/', async () => {
    await page.waitForSelector('#results .card-paper', { timeout: 15000 });
    const n = await page.locator('#results .card-paper').count();
    if (n < 10) failures.push(`/papers/: only ${n} results`);
  });

  await check(page, '/papers/151201/', async () => {
    await page.waitForSelector('h1');
    const sents = await page.locator('.abstract .s').count();
    if (!sents) failures.push('/papers/151201/: no abstract sentences');
  });

  await check(page, '/map/', async () => {
    await page.waitForSelector('#shown', { timeout: 15000 });
    const text = await page.textContent('#shown');
    if (!text || !text.includes('shown')) failures.push('/map/: no counts');
    await page.click('#zoom-in', { force: true });
    await page.click('#map-fit', { force: true });
  });

  await check(page, '/stats/', async () => {
    const rows = await page.locator('table tr').count();
    if (rows < 5) failures.push('/stats/: too few table rows');
  });

  await check(page, '/institutions/', async () => {
    await page.waitForFunction(() => document.querySelector('#inst-count')?.textContent !== 'Loading…', null, { timeout: 15000 });
  });

  await check(page, '/triage/', async () => {
    await page.waitForSelector('#tcard h3', { timeout: 15000 });
    await page.click('[data-act="keep"]');
    const saved = await page.textContent('#saved-count');
    if (!saved || !/1 saved/.test(saved)) failures.push(`/triage/: keep did not save (${saved})`);
  });

  // planner with one saved paper injected
  await page.addInitScript(() => {
    try { localStorage.setItem('n26-saved-v1', JSON.stringify([151201])); } catch {}
  });
  await check(page, '/planner/', async () => {
    await page.waitForSelector('.hub', { timeout: 15000 });
    const items = await page.locator('.plan-item').count();
    if (items < 1) failures.push('/planner/: no itinerary items');
    const icsText = await page.evaluate(() => {
      const b = document.getElementById('download-ics');
      return b ? 'ok' : 'missing';
    });
    if (icsText !== 'ok') failures.push('/planner/: no ics button');
  });
} catch (e) {
  failures.push(`fatal: ${e}`);
} finally {
  if (browser) await browser.close();
  server.kill('SIGTERM');
}

if (failures.length) {
  console.error('SMOKE FAILURES\n' + failures.join('\n'));
  process.exit(1);
}
console.log('smoke ok: home, papers, paper, map, stats, institutions, triage, planner');
