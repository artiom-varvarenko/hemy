// Screenshots of the signage mockup. Needs a static server: python -m http.server 8007 --directory <this folder>
// Run: node shot.mjs [filter]   (Playwright 1.65.1 under mise)
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
import path from 'path';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const here = path.dirname(fileURLToPath(import.meta.url));
const base = 'http://127.0.0.1:8007/index.html';
const screens = ['attract', 'home', 'checkin-scan', 'checkin-key', 'lostkey-room', 'lostkey-question', 'lostkey-full', 'lostkey-human'];
const filter = process.argv[2] || '';
const jobs = [];
for (const s of screens) {
  jobs.push({ s, w: 1920, h: 1200, time: 'day' });
  jobs.push({ s, w: 1920, h: 1200, time: 'night' });
  jobs.push({ s, w: 1280, h: 800, time: 'day' });
  jobs.push({ s, w: 1280, h: 720, time: 'night' });
  jobs.push({ s, w: 1920, h: 1080, time: 'day' });
}
for (const s of ['home', 'lostkey-room', 'lostkey-question']) {
  jobs.push({ s, w: 1920, h: 1200, time: 'day', lang: 'de' });
  jobs.push({ s, w: 1280, h: 720, time: 'day', lang: 'de' });
}
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const errors = [];
for (const j of jobs) {
  const name = `${j.s}-${j.w}x${j.h}-${j.time}${j.lang ? '-' + j.lang : ''}`;
  if (filter && !name.includes(filter)) continue;
  const page = await browser.newPage({ viewport: { width: j.w, height: j.h } });
  page.on('pageerror', (e) => errors.push(`${name}: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`${name}: ${m.text()}`); });
  await page.goto(`${base}?screen=${j.s}&time=${j.time}&motion=off${j.lang ? '&lang=' + j.lang : ''}`);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  // overflow check: any element whose box leaves the viewport or its screen
  const over = await page.evaluate(() => {
    const out = [];
    const scr = document.querySelector('.screen.on');
    for (const el of scr.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (!r.width || el.closest('.pole') || el.closest('.door')) continue;
      if (r.right > innerWidth + 1 || r.bottom > innerHeight + 1 || r.left < -1 || r.top < -1) out.push(`${el.tagName}.${el.className && el.className.baseVal === undefined ? el.className : ''} ${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.right)}x${Math.round(r.bottom)}`);
      if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow === 'visible' && el.clientWidth && !(el instanceof SVGElement)) out.push(`text overflow ${el.tagName}.${el.className} ${el.scrollWidth}>${el.clientWidth}`);
    }
    return out.slice(0, 6);
  });
  if (over.length) console.log('OVERFLOW', name, JSON.stringify(over));
  await page.screenshot({ path: path.join(here, 'shots', name + '.png') });
  await page.close();
}
// one motion check: mid-animation frames of the key moments
for (const [s, t] of [['lostkey-full', 1300], ['checkin-key', 900], ['home', 380]]) {
  if (filter && !s.includes(filter)) continue;
  const page = await browser.newPage({ viewport: { width: 1920, height: 1200 } });
  page.on('pageerror', (e) => errors.push(`${s} motion: ${e.message}`));
  await page.goto(`${base}?screen=${s}&time=night`);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(t);
  await page.screenshot({ path: path.join(here, 'shots', `motion-${s}-${t}ms.png`) });
  await page.close();
}
await browser.close();
console.log(errors.length ? 'ERRORS\n' + errors.join('\n') : 'no page errors');
