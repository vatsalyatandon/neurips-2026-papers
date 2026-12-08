import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
const port = 4175;
const server = spawn('python3', ['-m', 'http.server', String(port), '--directory', 'dist'], { stdio: 'ignore' });
await new Promise((r) => setTimeout(r, 700));
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH || undefined });
const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
page.on('console', (m) => { if (m.type() === 'error') console.log('console', m.text()); });
page.on('pageerror', (e) => console.log('pageerror', String(e)));

await page.goto(`http://127.0.0.1:${port}/papers/`, { waitUntil: 'networkidle' });
await page.waitForSelector('#results .card-paper');
await page.waitForTimeout(300);
console.log('papers overflow', await page.evaluate(() => {
  const w = document.documentElement.clientWidth;
  return [...document.querySelectorAll('body *')].filter((el) => {
    const r = el.getBoundingClientRect(); return r.width > 0 && r.right > w + 1;
  }).slice(0, 10).map((el) => `${el.tagName}.${el.className} right=${Math.round(el.getBoundingClientRect().right)} w=${Math.round(el.getBoundingClientRect().width)} text=${(el.textContent||'').trim().slice(0,40)}`);
}));

await page.goto(`http://127.0.0.1:${port}/map/`, { waitUntil: 'networkidle' });
await page.waitForFunction(() => (document.querySelector('#shown')?.textContent || '').includes('shown'), null, { timeout: 20000 });
const info = await page.evaluate(() => {
  const b = document.querySelector('#zoom-in');
  const r = b.getBoundingClientRect();
  const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  const top = document.elementFromPoint(cx, cy);
  return { box: { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) },
    scrollY, top: top ? `${top.tagName}#${top.id}.${top.className}` : null,
    shown: document.querySelector('#shown')?.textContent };
});
console.log('map', info);
try {
  await page.click('#zoom-in', { force: true, timeout: 5000 });
  console.log('js-forced click ok');
} catch (e) { console.log('forced click failed', String(e).slice(0,200)); }
await browser.close();
server.kill('SIGTERM');
