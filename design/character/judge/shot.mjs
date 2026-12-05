// Character judge: comparison shots and a frame-cost test for the three concepts (design/character/DECISION.md).
// Serve design/character first:  python3 -m http.server 8014 --bind 127.0.0.1 --directory <hemy>/design/character
// Then:  node shot.mjs compare | extra | context | reduced | perf | all        (writes judge/shots/, prints perf numbers)
import { createRequire } from 'module';
import { mkdirSync, writeFileSync } from 'fs';
import { execFileSync } from 'child_process';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = process.env.JUDGE_OUT || join(HERE, 'shots');   // JUDGE_OUT: write somewhere else (e.g. a scratch folder)
mkdirSync(OUT, { recursive: true });
// JUDGE_BASE: where judge/ is served (default: design/character served on 8014).
// JUDGE_FINAL_SVG / JUDGE_FINAL_JSON: URLs (from that server) of a finished rig; adds a row "final" to every check.
const BASE = process.env.JUDGE_BASE || 'http://127.0.0.1:8014/judge/';
const FINAL = process.env.JUDGE_FINAL_SVG || '';
const FINAL_JSON = process.env.JUDGE_FINAL_JSON || '';
const CONCEPTS = (process.env.JUDGE_CONCEPTS || 'face,porter,keytag').split(',').filter(Boolean).concat(FINAL ? ['final'] : []);
const q = (c) => (c === 'final' ? `&svg=${encodeURIComponent(FINAL)}` + (FINAL_JSON ? `&json=${encodeURIComponent(FINAL_JSON)}` : '') : '');
const HALF_A = 'idle,sleep,listen,talk,think,work,reassure,sad,wake';
const HALF_B = 'greet,goodbye,nod,happy,celebrate,point,wink,surprised,confused';
const REDUCED = 'sleep,wake,greet@sleep,listen,think,work,happy,reassure,sad,celebrate';
const EXTRA = 'greet@sleep,sleep>greet@sleep,greet@sleep>listen,sad+speak,reassure+speak,think+speak,nod@think,listen>think,think>listen';
const mode = process.argv[2] || 'all';

const im = (args) => execFileSync('magick', args, { stdio: 'inherit' });
const label = (file, text, bg) => im([file, '-gravity', 'West', '-background', bg, '-fill', bg === '#4A0F0C' ? '#F3E7DE' : '#FFFFFF',
  '-font', '/usr/share/fonts/noto/NotoSans-Bold.ttf', '-pointsize', '30', '-splice', '150x0', '-annotate', '+14+0', text, file]);

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1800, height: 330 }, deviceScaleFactor: 1.5 });
const page = await ctx.newPage();
page.on('pageerror', (e) => console.log('PAGE ERROR', e.message));

async function cellShot(c, g, st, s, file) {
  await page.goto(`${BASE}cell.html?c=${c}&g=${g}&s=${s}&st=${encodeURIComponent(st)}${q(c)}`);
  await page.waitForSelector('body[data-ready="1"]');
  await page.locator('#row').screenshot({ path: file });
}

if (mode === 'compare' || mode === 'all') {
  for (const g of ['red', 'nightred']) {
    for (const [hn, st] of [['a', HALF_A], ['b', HALF_B]]) {
      const files = [];
      for (const c of CONCEPTS) {
        const f = join(OUT, `cmp-${g}-${hn}-${c}.png`);
        await cellShot(c, g, st, 179, f);
        label(f, c, g === 'red' ? '#DA291C' : '#4A0F0C');
        files.push(f);
      }
      im([...files, '-append', join(OUT, `compare-179-${g}-${hn}.png`)]);
    }
  }
  console.log('compare done');
}

if (mode === 'extra' || mode === 'all') {
  for (const g of ['nightred']) {
    const files = [];
    for (const c of CONCEPTS) {
      const f = join(OUT, `extra-${g}-${c}.png`);
      await cellShot(c, g, EXTRA, 179, f);
      label(f, c, '#4A0F0C');
      files.push(f);
    }
    im([...files, '-append', join(OUT, `extra-179-${g}.png`)]);
  }
  console.log('extra done');
}

if (mode === 'context' || mode === 'all') {
  const cpage = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
  cpage.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
  for (const screen of ['attract-night', 'attract-day', 'home-day', 'question-night', 'checkin-day', 'human-night']) {
    const files = [];
    for (const c of CONCEPTS) {
      const f = join(OUT, `ctx-${screen}-${c}.png`);
      await cpage.goto(`${BASE}context.html?c=${c}&screen=${screen}${q(c)}`);
      await cpage.waitForSelector('body[data-ready="1"]');
      await cpage.screenshot({ path: f });
      files.push(f);
    }
    im([...files.map((f) => [f, '-resize', '960x600']).flat(), '-background', '#888', '-splice', '0x8', '-append', join(OUT, `context-${screen}.png`)]);
  }
  await cpage.close();
  console.log('context done');
}

if (mode === 'reduced' || mode === 'all') {
  // prefers-reduced-motion: every state must still read as a still pose (no blank screen, no leftover sleep z's).
  const rctx = await browser.newContext({ viewport: { width: 1800, height: 330 }, deviceScaleFactor: 1.5, reducedMotion: 'reduce' });
  const rp = await rctx.newPage();
  rp.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
  const files = [];
  for (const c of CONCEPTS) {
    const f = join(OUT, `reduced-nightred-${c}.png`);
    await rp.goto(`${BASE}cell.html?c=${c}&g=nightred&s=179&st=${encodeURIComponent(REDUCED)}${q(c)}`);
    await rp.waitForSelector('body[data-ready="1"]');
    await rp.locator('#row').screenshot({ path: f });
    label(f, c, '#4A0F0C');
    files.push(f);
  }
  im([...files, '-append', join(OUT, 'reduced-179-nightred.png')]);
  await rctx.close();
  console.log('reduced done');
}

if (mode === 'perf' || mode === 'all') {
  const rows = [];
  for (const rate of [1, 6]) {
    for (const c of CONCEPTS) {
      for (const st of ['idle', 'sleep', 'think', 'work', 'listen+speak', 'celebrate']) {
        const p = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
        const cdp = await p.context().newCDPSession(p);
        await cdp.send('Performance.enable');
        await p.goto(`${BASE}perf.html?c=${c}&st=${encodeURIComponent(st)}&s=358${q(c)}`);
        await p.waitForSelector('body[data-ready="1"]', { state: 'attached' });
        await cdp.send('Emulation.setCPUThrottlingRate', { rate });
        await p.waitForTimeout(1200);
        const m = async () => Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((x) => [x.name, x.value]));
        const a = await m();
        const f0 = await p.evaluate(() => window.__frames.length);
        await p.waitForTimeout(4000);
        const b = await m();
        const fr = await p.evaluate((n) => window.__frames.slice(n), f0);
        const cnt = await p.evaluate(() => window.__count());
        const dt = b.Timestamp - a.Timestamp;
        const gaps = fr.slice(1).map((t, i) => t - fr[i]);
        const sorted = gaps.slice().sort((x, y) => x - y);
        const p95 = sorted[Math.floor(sorted.length * 0.95)] || 0;
        rows.push({
          rate, concept: c, state: st, nodes: cnt.nodes, running: cnt.running,
          fps: +(fr.length / dt).toFixed(1),
          p95_ms: +p95.toFixed(1),
          over33: gaps.filter((x) => x > 34).length,
          main_ms_per_s: +(((b.TaskDuration - a.TaskDuration) / dt) * 1000).toFixed(1),
          style_ms_per_s: +(((b.RecalcStyleDuration - a.RecalcStyleDuration) / dt) * 1000).toFixed(1),
          proc_ms_per_s: +(((b.ProcessTime - a.ProcessTime) / dt) * 1000).toFixed(1),
        });
        await p.close();
      }
    }
  }
  console.table(rows);
  writeFileSync(join(OUT, 'perf.json'), JSON.stringify(rows, null, 1));
  const sum = {};
  for (const r of rows) {
    const k = r.rate + 'x ' + r.concept;
    sum[k] = sum[k] || { n: 0, main: 0, proc: 0, fps: 0 };
    sum[k].n++; sum[k].main += r.main_ms_per_s; sum[k].proc += r.proc_ms_per_s; sum[k].fps += r.fps;
  }
  for (const k in sum) console.log(k, 'avg main ms/s', (sum[k].main / sum[k].n).toFixed(1), 'avg process ms/s', (sum[k].proc / sum[k].n).toFixed(1), 'avg fps', (sum[k].fps / sum[k].n).toFixed(1));
}

await browser.close();
