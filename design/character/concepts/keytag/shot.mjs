// Screenshots of the keytag concept. Run: node shot.mjs [quick|all]   (server on 127.0.0.1:8013)
import { createRequire } from 'module';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const BASE = 'http://127.0.0.1:8013/preview.html';
const OUT = new URL('./shots/', import.meta.url).pathname;
const mode = process.argv[2] || 'quick';
const ALL = ['idle', 'sleep', 'listen', 'talk', 'think', 'work', 'reassure', 'sad', 'wake', 'greet', 'goodbye', 'nod', 'happy', 'celebrate', 'point', 'wink', 'surprised', 'confused'];

const browser = await chromium.launch();
const errors = [];
async function shot(name, query, { w = 1920, h = 1200, full = false, settle = 400, reduced = false } = {}) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, reducedMotion: reduced ? 'reduce' : 'no-preference' });
  page.on('pageerror', (e) => errors.push(`${name}: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`${name}: ${m.text()}`); });
  await page.goto(`${BASE}?${query}`);
  await page.waitForFunction(() => window.hmReady === true);
  await page.waitForTimeout(settle);
  await page.screenshot({ path: `${OUT}${name}.png`, fullPage: full });
  await page.close();
  console.log('shot', name);
}

if (mode === 'quick' || mode === 'all') {
  for (const g of ['white', 'red', 'dark', 'nightred']) {
    await shot(`contact-${g}`, `view=sheet&ground=${g}&size=280&freeze=1`, { h: 1040 });
  }
  await shot('contact-160-red', `view=sheet&ground=red&size=160&freeze=1`, { h: 460 });
  await shot('contact-160-nightred', `view=sheet&ground=nightred&size=160&freeze=1`, { h: 460 });
}
if (mode === 'large' || mode === 'all') {
  for (const s of ALL) await shot(`large-${s}`, `view=one&state=${s}&ground=red&size=1000&freeze=1`, { w: 1024, h: 1024 });
  for (const s of ['idle', 'sleep', 'reassure', 'listen']) await shot(`large-${s}-night`, `view=one&state=${s}&ground=nightred&size=1000&freeze=1`, { w: 1024, h: 1024 });
  await shot('large-idle-white', `view=one&state=idle&ground=white&size=1000&freeze=1`, { w: 1024, h: 1024 });
  await shot('large-idle-dark', `view=one&state=idle&ground=dark&size=1000&freeze=1`, { w: 1024, h: 1024 });
}
if (mode === 'motion' || mode === 'all') {
  const strips = [['idle', 'greet'], ['listen', 'talk'], ['listen', 'think'], ['idle', 'sleep'], ['listen', 'sad'], ['listen', 'happy'], ['sleep', 'wake'], ['listen', 'celebrate']];
  for (const [from, to] of strips) {
    const g = to === 'sleep' || to === 'wake' ? 'nightred' : 'red';
    await shot(`motion-${to}`, `view=strip&from=${from}&to=${to}&ground=${g}&size=600&times=0,300,900`, { h: 680 });
  }
}
if (mode === 'grid' || mode === 'all') {
  for (const g of ['white', 'dark', 'red', 'nightred']) {
    await shot(`grid-${g}-1920x1200`, `view=grid&ground=${g}&freeze=1`, { full: false });
    await shot(`grid-${g}-full`, `view=grid&ground=${g}&freeze=1`, { full: true });
  }
  await shot('stage-red', `ground=red&state=idle`, {});
  await shot('stage-nightred-sleep', `ground=nightred&state=sleep`, {});
}
if (mode === 'reduced' || mode === 'all') {
  await shot('reduced-motion-red', `view=sheet&ground=red&size=280`, { h: 1040, reduced: true, settle: 1500 });
}
await browser.close();
if (errors.length) { console.log('ERRORS:\n' + errors.join('\n')); process.exitCode = 1; } else console.log('no page errors');
