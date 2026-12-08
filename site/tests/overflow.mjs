import { chromium } from 'playwright';
import { spawn } from 'node:child_process';

const port = 4174;
const server = spawn('python3', ['-m', 'http.server', String(port), '--directory', 'dist'], { stdio: 'ignore' });
await new Promise((r) => setTimeout(r, 600));
const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH || undefined });
const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
for (const path of ['/papers/', '/stats/', '/papers/151201/', '/themes/th01/']) {
  await page.goto(`http://127.0.0.1:${port}${path}`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  const bad = await page.evaluate(() => {
    const w = document.documentElement.clientWidth;
    return [...document.querySelectorAll('body *')]
      .filter((el) => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.right > w + 1;
      })
      .slice(0, 8)
      .map((el) => ({
        tag: el.tagName, cls: el.className?.toString().slice(0, 50),
        right: Math.round(el.getBoundingClientRect().right), w: Math.round(el.getBoundingClientRect().width),
        text: (el.textContent || '').trim().slice(0, 50),
      }));
  });
  console.log(path, JSON.stringify(bad, null, 1));
}
await browser.close();
server.kill('SIGTERM');
