// node shot.mjs [part...]   parts: sheet, states, grid, seq, strip (default: all)
// Needs the folder served on :8011 (python3 -m http.server 8011 --directory <this folder>).
import { createRequire } from 'module';
import { readFileSync } from 'fs';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const BASE = 'http://127.0.0.1:8011/preview.html';
const OUT = new URL('./shots/', import.meta.url).pathname;
const LOOPS = ['idle','sleep','listen','talk','think','work','reassure','sad'];
const SHOTS = ['wake','greet','goodbye','nod','happy','celebrate','point','wink','surprised','confused'];
const parts = process.argv.slice(2);
const want = p => !parts.length || parts.includes(p);

const browser = await chromium.launch({ args: ['--no-sandbox'] });
const errors = [];
async function page(w, h) {
  const p = await browser.newPage({ viewport: { width: w, height: h } });
  p.on('pageerror', e => errors.push(e.message));
  p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  return p;
}
async function go(p, qs) {
  await p.goto(BASE + '?' + qs);
  await p.waitForSelector('body[data-ready="1"]', { timeout: 15000 });
  await p.waitForTimeout(60);
}

if (want('sheet')) {
  const p = await page(1920, 1200);
  for (const g of ['day', 'night', 'red', 'rednight']) {
    await go(p, `view=sheet&ground=${g}`);
    await p.screenshot({ path: OUT + `sheet-${g}-1920x1200.png`, fullPage: true });
  }
  await p.close();
}
if (want('states')) {
  const p = await page(900, 900);
  for (const s of [...LOOPS, ...SHOTS]) {
    await go(p, `view=one&state=${s}&size=900`);
    await p.screenshot({ path: OUT + `state-${s}.png` });
  }
  for (const s of ['idle', 'sleep', 'sad', 'reassure', 'happy']) {
    await go(p, `view=one&state=${s}&size=900&ground=night`);
    await p.screenshot({ path: OUT + `state-${s}-night.png` });
  }
  for (const [s, g] of [['idle', 'red'], ['greet', 'red'], ['work', 'red'], ['sleep', 'rednight'], ['reassure', 'rednight']]) {
    await go(p, `view=one&state=${s}&size=900&ground=${g}`);
    await p.screenshot({ path: OUT + `state-${s}-${g}.png` });
  }
  await p.close();
}
if (want('grid')) {
  const p = await page(1920, 1200);
  for (const g of ['day', 'night', 'red', 'rednight']) {
    await go(p, `view=grid&ground=${g}&freeze=1`);
    await p.screenshot({ path: OUT + `grid-${g}-1920x1200.png` });
    await p.screenshot({ path: OUT + `grid-${g}-full.png`, fullPage: true });
  }
  await p.close();
}
const SEQ = [ ['idle','greet'], ['idle','talk'], ['idle','think'], ['idle','sleep'], ['listen','sad'], ['listen','happy'] ];
const TS = [0, 300, 900];
if (want('seq')) {
  const p = await page(700, 700);
  for (const [from, to] of SEQ) for (const t of TS) {
    await go(p, `view=seq&from=${from}&to=${to}&t=${t}&size=700`);
    await p.screenshot({ path: OUT + `seq-${to}-${String(t).padStart(4, '0')}ms.png` });
  }
  await p.close();
}
if (want('strip') || want('seq')) {
  // one motion contact sheet of the seq frames
  const p = await page(1920, 1200);
  const img = f => 'data:image/png;base64,' + readFileSync(OUT + f).toString('base64');
  const rows = SEQ.map(([from, to]) => `<div class="r"><b>${from} &rarr; ${to}</b>${TS.map(t => `<figure><img src="${img(`seq-${to}-${String(t).padStart(4, '0')}ms.png`)}"><figcaption>${t} ms</figcaption></figure>`).join('')}</div>`).join('');
  await p.setContent(`<style>body{margin:0;font:600 18px system-ui;background:#fff}.w{display:grid;grid-template-columns:1fr 1fr;gap:6px 20px;padding:12px}
    .r{display:flex;align-items:center;gap:6px}.r b{width:120px}figure{margin:0;text-align:center;font-weight:400;font-size:14px}img{width:250px;height:250px;display:block;border:1px solid #eee}</style><div class="w">${rows}</div>`);
  await p.screenshot({ path: OUT + 'motion-contact-sheet.png', fullPage: true });
  await p.close();
}
await browser.close();
console.log(errors.length ? 'ERRORS:\n' + errors.join('\n') : 'no page errors');
