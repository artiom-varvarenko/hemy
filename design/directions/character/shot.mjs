// Screenshots of the character mockup. Needs a static server: python -m http.server 8006 --directory <this folder>
// run: node shot.mjs [filter]      (filter = substring of the file name, optional)
import { createRequire } from 'module';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = process.env.BASE || 'http://127.0.0.1:8006/index.html';
const filter = process.argv[2] || '';
const screens = ['attract', 'home', 'checkin-scan', 'checkin-key', 'lostkey-room', 'lostkey-question', 'lostkey-full', 'lostkey-human'];
const jobs = [];
for (const s of screens) {
  jobs.push({ s, time: 'day', w: 1920, h: 1200 });
  jobs.push({ s, time: 'night', w: 1920, h: 1200 });
  jobs.push({ s, time: 'day', w: 1280, h: 800 });
}
jobs.push({ s: 'checkin-scan', time: 'day', w: 1920, h: 1200, extra: '&state=read', tag: '-read' });
for (const s of ['home', 'lostkey-question', 'lostkey-human', 'checkin-key']) jobs.push({ s, time: 'day', w: 1920, h: 1200, lang: 'de' });
for (const s of ['home', 'checkin-scan', 'checkin-key', 'lostkey-question', 'lostkey-human']) {
  jobs.push({ s, time: 'night', w: 1920, h: 1080 });
  jobs.push({ s, time: 'day', w: 1280, h: 720 });
}

const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', args: ['--no-sandbox', '--hide-scrollbars'] });
const errors = [];
for (const j of jobs) {
  const name = `${j.s}-${j.time}-${j.w}x${j.h}${j.lang ? '-' + j.lang : ''}${j.tag || ''}.png`;
  if (filter && !name.includes(filter)) continue;
  const page = await browser.newPage({ viewport: { width: j.w, height: j.h } });
  page.on('pageerror', (e) => errors.push(`${name}: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`${name}: ${m.text()}`); });
  await page.goto(`${BASE}?screen=${j.s}&time=${j.time}&lang=${j.lang || 'en'}&still=1${j.extra || ''}`);
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  await page.waitForTimeout(250);
  // overflow check: any element whose box leaves the viewport or the parent card
  const over = await page.evaluate(() => {
    const out = [];
    const W = innerWidth, H = innerHeight;
    document.querySelectorAll('#stage *').forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || String(el.className).indexOf('face-slot') >= 0) return;
      if (r.right > W + 1 || r.bottom > H + 1 || r.left < -1 || r.top < -1) out.push(`viewport: ${el.className || el.tagName} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
      if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).overflow !== 'visible') out.push(`clipped-x: ${el.className || el.tagName}`);
    });
    return out.slice(0, 8);
  });
  if (over.length) errors.push(`${name}: ${over.join(' | ')}`);
  await page.screenshot({ path: join(HERE, 'shots', name) });
  await page.close();
  console.log('shot', name);
}
await browser.close();
if (errors.length) { console.log('ISSUES:\n' + errors.join('\n')); }
