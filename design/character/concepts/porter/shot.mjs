// Screenshots for the porter concept. Serve this folder on 8012 first:
//   python3 -m http.server 8012 --bind 127.0.0.1 --directory <this folder>
// then: node shot.mjs [quick|sheet|large|frames|grid|all]
import { createRequire } from 'module';
import { execFileSync } from 'child_process';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const BASE = 'http://127.0.0.1:8012/preview.html';
const OUT = new URL('./shots/', import.meta.url).pathname;
const mode = process.argv[2] || 'all';
const only = process.argv[3] ? process.argv[3].split(',') : null;
// moment (ms after the one-shot starts) that shows each one-shot best
const PEAK = { wake: 650, greet: 850, goodbye: 800, nod: 210, happy: 650, celebrate: 520, point: 950, wink: 420, surprised: 330, confused: 800 };
const LOOPS = ['idle', 'sleep', 'listen', 'talk', 'think', 'work', 'reassure', 'sad'];
const SHOTS = Object.keys(PEAK);

const browser = await chromium.launch();
const errors = [];
async function newPage(w, h) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(e.message));
  return page;
}
async function open(page, qs) {
  await page.goto(BASE + qs);
  await page.waitForFunction(() => window.HM && window.HM.ready);
  await page.waitForTimeout(250);
}
// start every one-shot so that all reach their peak at the same moment, then shoot
async function peakAll(page) {
  const wait = await page.evaluate((PEAK) => {
    const max = Math.max(...Object.values(PEAK));
    window.HM.rigs.forEach((r) => {
      if (!r.loopShot) return;
      setTimeout(() => r.play(r.loopShot), max - PEAK[r.loopShot]);
    });
    return max;
  }, PEAK);
  await page.waitForTimeout(wait + 30);
}

async function sheet() {
  for (const [set, file] of [['kiosk', 'contact-sheet.png'], ['neutral', 'contact-sheet-white-black.png']]) {
    const page = await newPage(1920, 1200);
    await open(page, '?view=sheet&still=1&set=' + set);
    await page.waitForTimeout(900);
    await peakAll(page);
    await page.screenshot({ path: OUT + file, fullPage: true });
    await page.close();
  }
}

async function large(names, ground) {
  const page = await newPage(1000, 1000);
  for (const s of names) {
    await open(page, `?view=one&state=${s}&ground=${ground}&size=1000`);
    if (PEAK[s]) {
      await page.waitForTimeout(700);
      await page.evaluate((s) => window.HM.one.play(s), s);
      await page.waitForTimeout(PEAK[s]);
    } else {
      await page.waitForTimeout(1300);
    }
    await page.screenshot({ path: `${OUT}state-${s}-${ground}.png` });
  }
  await page.close();
}

// frames at 0, 300, 900 ms (and 1500) after the change, side by side
async function frames(name, from, times = [0, 300, 900, 1500], ground = 'red') {
  const page = await newPage(560, 560);
  const files = [];
  await open(page, `?view=one&state=${from}&ground=${ground}&size=560`);
  await page.waitForTimeout(900);
  const t0 = Date.now();
  await page.evaluate((n) => { const r = window.HM.one; if (window.HM.SHOTS[n]) r.play(n); else r.setState(n); }, name);
  for (const t of times) {
    const dt = t - (Date.now() - t0);
    if (dt > 0) await page.waitForTimeout(dt);
    const f = `${OUT}_f-${name}-${t}.png`;
    await page.screenshot({ path: f });
    files.push(f);
  }
  await page.close();
  const labelled = files.map((f, i) => {
    const o = f.replace('.png', '-l.png');
    execFileSync('magick', [f, '-gravity', 'north', '-background', '#ffffff', '-splice', '0x40', '-pointsize', '24', '-fill', '#333',
      '-annotate', '+0+8', `${name}  +${times[i]} ms  (from ${from})`, o]);
    return o;
  });
  execFileSync('magick', [...labelled, '-bordercolor', '#d8d8d8', '-border', '1', '+append', `${OUT}frames-${name}.png`]);
  execFileSync('rm', ['-f', ...files, ...labelled]);
}

async function grid(ground) {
  const page = await newPage(1920, 1200);
  await open(page, `?view=grid&ground=${ground}&sizes=160,320,520&still=1`);
  await page.waitForTimeout(900);
  await peakAll(page);
  await page.screenshot({ path: `${OUT}grid-${ground}-1920x1200.png` });
  await page.screenshot({ path: `${OUT}grid-${ground}-full.png`, fullPage: true });
  await page.close();
}

async function main() {
  const page = await newPage(1920, 1200);
  await open(page, '');
  await page.waitForTimeout(1200);
  await page.mouse.move(1500, 200);
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${OUT}preview-page-1920x1200.png` });
  await page.close();
}

if (mode === 'quick' || mode === 'sheet' || mode === 'all') await sheet();
if (mode === 'large' || mode === 'all') {
  await large(only || [...LOOPS, ...SHOTS], 'red');
  await large(only || ['idle', 'sleep', 'listen', 'think', 'talk', 'reassure', 'sad', 'greet', 'happy', 'wake'], 'nightred');
  await large(only || ['idle', 'greet', 'happy'], 'day');
  await large(only || ['idle', 'sleep', 'reassure'], 'night');
}
if (mode === 'frames' || mode === 'all') {
  const plan = [['greet', 'listen'], ['talk', 'listen'], ['think', 'listen'], ['sleep', 'idle'], ['sad', 'listen'], ['happy', 'idle'], ['wake', 'sleep'], ['celebrate', 'idle']];
  for (const [n, f] of plan) if (!only || only.includes(n)) await frames(n, f, undefined, (n === 'sleep' || n === 'wake') ? 'nightred' : 'red');
}
if (mode === 'grid' || mode === 'all') { for (const g of ['red', 'nightred', 'day', 'night']) await grid(g); }
if (mode === 'main' || mode === 'all') await main();
await browser.close();
console.log(errors.length ? 'ERRORS:\n' + errors.join('\n') : 'no page errors');
