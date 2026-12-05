// Final present-state screenshots of the stage deck (pitch/shots/final/).
// Each slide is opened fresh and stepped with the deck's own next() until the next step would leave the slide; the
// shot is the last state before that. Then slide 8's other tabs and slide 9's Swiss-provider state (key C).
//
// Usage:  node pitch/tools/shoot_final.mjs <outdir> [slide numbers...]
// Env:    BASE        deck URL (default http://127.0.0.1:8047/static/stage/index.html, i.e. pitch/tools/serve_static.sh:
//                     no backend, so the deck shows its recordings and the bundled results.json)
//         RM=1        reduced motion
//         PLAYWRIGHT  folder whose node_modules holds playwright (default: the mise install on the team laptop)
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';

const PW = process.env.PLAYWRIGHT || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const require = createRequire(PW.endsWith('/') ? PW : PW + '/');
const { chromium } = require('playwright');

const [,, outdir, ...only] = process.argv;
if (!outdir) { console.error('usage: node shoot_final.mjs <outdir> [slides...]'); process.exit(2); }
fs.mkdirSync(outdir, { recursive: true });
const base = process.env.BASE || 'http://127.0.0.1:8047/static/stage/index.html';
const KEYS = ['lockout', 'evening', 'live', 'porter', 'attacks', 'companion', 'dataflow', 'results', 'cost', 'morning'];
const WAITS = { 3: 14000, 6: 14000, 10: 5000 };   // slides whose step starts a longer replay
const MAX_STEPS = { 10: 2 };                       // the last slide has no "next slide" to detect
const list = only.length ? only.map(Number) : [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1, reducedMotion: process.env.RM ? 'reduce' : 'no-preference' });
const page = await ctx.newPage();
const errs = [];
page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/api\/health|404/.test(m.text())) errs.push('console: ' + m.text()); });

async function open(n) {
  await page.goto('about:blank');
  await page.goto(base + '?r=' + n + '#' + n, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__deckReady === true, null, { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(3000);
}
const file = (n, extra) => path.join(outdir, String(n).padStart(2, '0') + '-' + KEYS[n - 1] + (extra ? '-' + extra : '') + '.png');

for (const n of list) {
  await open(n);
  let buf = await page.screenshot();
  let k = 0;
  while (k < (MAX_STEPS[n] || 12)) {
    const cur = await page.evaluate(() => window.__deck.state.cur);
    await page.evaluate(() => window.__deck.next());
    await page.waitForTimeout(WAITS[n] || 3500);
    if ((await page.evaluate(() => window.__deck.state.cur)) !== cur) break;
    buf = await page.screenshot();
    k++;
  }
  fs.writeFileSync(file(n), buf);
  console.log(n, 'steps', k, file(n));
  if (n === 8) {
    for (const [tab, extra] of [['Red team', 'redteam'], ['Fine-tune', 'finetune']]) {
      await open(8);
      const b = page.locator('button.r8-tab', { hasText: tab });
      if (await b.count()) { await b.first().click(); await page.waitForTimeout(2500); await page.screenshot({ path: file(8, extra) }); console.log(8, tab, file(8, extra)); }
      else console.log(8, tab, 'tab not shown (its results are missing)');
    }
  }
  if (n === 9) {
    await open(9);
    await page.keyboard.press('c');
    await page.waitForTimeout(3000);
    await page.screenshot({ path: file(9, 'swiss-provider') });
    console.log(9, 'C', file(9, 'swiss-provider'));
  }
}
if (errs.length) console.log(errs.slice(0, 20).join('\n'));
await browser.close();
