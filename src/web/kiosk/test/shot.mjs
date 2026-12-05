// Screenshots of every kiosk screen and state in mock mode, with automatic layout checks.
// Run:  node src/web/kiosk/test/shot.mjs [outDir] [filter]   (a server must serve the kiosk; BASE env, default http://127.0.0.1:8004/)
// Checks: outside the viewport, text overflowing its box, collisions between blocks, text under 22 px, taps under 88 px,
// Hemy covering text, console errors.
import { createRequire } from 'module';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const BASE = process.env.BASE || 'http://127.0.0.1:8004/';
const OUT = (process.argv[2] || new URL('../../../../design/shots/kiosk/', import.meta.url).pathname).replace(/\/?$/, '/');
const filter = process.argv[3] || '';
const VPS = (process.env.VPS || '1920x1200,1920x1080,1280x800,1280x720').split(',').map((s) => s.split('x').map(Number));
const TIMES = (process.env.TIMES || 'day,night').split(',');
const LANGS = (process.env.LANGS || 'en').split(',');
const SCREENS = (process.env.SCREENS || [
  'attract', 'home', 'ci-find', 'ci-find-results', 'ci-find-none', 'ci-walkin', 'ci-doc', 'ci-doc-read', 'ci-form', 'ci-notice', 'ci-key',
  'ask', 'ask-answer', 'ask-action', 'book', 'book-time', 'book-room', 'book-done', 'checkout', 'breakfast',
  'lk-room', 'lk-q1', 'lk-q3', 'lk-retry', 'lk-type', 'lk-say', 'lk-confirm', 'lk-full', 'lk-limited', 'lk-human', 'desk-help',
  'lk-call', 'lk-call-seen', 'lk-call-coming', 'lk-call-fallback', 'lk-call-key', 'ci-privacy',
].join(',')).split(',');
const REDUCED = !!process.env.REDUCED;
const SETTLE = process.env.SETTLE ? Number(process.env.SETTLE) : null;
// long enough for every entrance; the key screens wait for the mint, the stamp and the sheen to finish
// the night call: the fallback comes after three failed polls (about 4 s), the released key needs the mint
const settleFor = (s) => SETTLE || ({ 'ci-key': 4800, 'lk-full': 4800, 'lk-limited': 4800, 'book-done': 4600, checkout: 2800,
  'lk-call-fallback': 6800, 'lk-call-key': 6400, 'lk-call-coming': 3400, 'lk-call-seen': 3000, 'ci-privacy': 3400 }[s] || 2200);

const fs = await import('fs');
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ args: ['--no-sandbox', '--disable-gpu'] });
const problems = [];
let count = 0;
for (const vp of VPS) for (const time of TIMES) for (const lang of LANGS) for (const s of SCREENS) {
  const name = `${s}-${vp[0]}x${vp[1]}-${time}${lang !== 'en' ? '-' + lang : ''}${REDUCED ? '-reduced' : ''}`;
  if (filter && !name.includes(filter)) continue;
  const page = await browser.newPage({ viewport: { width: vp[0], height: vp[1] }, reducedMotion: REDUCED ? 'reduce' : 'no-preference' });
  const errors = [];
  // the character folder may be empty (the placeholder is used then): its 404 is expected
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  page.on('response', (r) => { if (r.status() >= 400 && !/\/character\/character\.json/.test(r.url())) errors.push(`HTTP ${r.status()} ${r.url()}`); });
  page.on('pageerror', (e) => errors.push(String(e)));
  const q = new URLSearchParams({ mock: '1', fast: '1', noidle: '1', screen: s, time, lang });
  if (process.env.REPLAY) q.set('replay', '1');
  await page.goto(`${BASE}?${q}`);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(settleFor(s));
  await page.evaluate((n) => { document.documentElement.dataset.shot = n; }, s);
  const issues = await page.evaluate(() => {
    const out = [];
    const W = innerWidth, H = innerHeight;
    const act = document.querySelector('#stage .screen:last-child');
    if (!act) return ['no screen'];
    const vis = (el) => { const cs = getComputedStyle(el); return cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0.05; };
    const label = (el) => `${el.tagName.toLowerCase()}.${String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className).split(' ').join('.')} "${(el.textContent || '').trim().slice(0, 28)}"`;
    const els = Array.from(act.querySelectorAll('h1,h2,p,button,dd,dt,input,.t-xl,.card,.mark,.tile,.opt,.key,.dots,.ticks,.doc,.route,.stop,.lang'));
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.width === 0 || !vis(el)) continue;
      if (el.closest('.mint')) continue;
      if (r.right > W + 1 || r.bottom > H + 1 || r.left < -1 || r.top < -1) out.push(`out of viewport: ${label(el)} ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
      if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'hidden' && el.tagName !== 'INPUT') out.push(`text overflows: ${label(el)} (${el.scrollWidth} > ${el.clientWidth})`);
      if (el.tagName === 'BUTTON') {
        const rg = document.createRange(); rg.selectNodeContents(el); const tr = rg.getBoundingClientRect();
        if (tr.width > r.width - 8) out.push(`text tight in button (${Math.round(tr.width)} of ${Math.round(r.width)}px): ${label(el)}`);
        if (tr.height > r.height + 1) out.push(`text taller than button: ${label(el)}`);
        const parent = el.parentElement.getBoundingClientRect();
        if (r.right > parent.right + 1) out.push(`button outside its row: ${label(el)}`);
      }
    }
    // collisions between blocks that do not contain each other
    const blocks = Array.from(act.querySelectorAll('h1,h2,p,.t-xl,.langs,.mark,.card,.doc,.dots,.ticks,.row,.btns,.facts,.tiles,.pad,.options,.cards,.sugs,.route,.qcount,.field-foot,.bf-times,.kinds,.times,.answer,.acts,.input-row-wrap,.walk-name,.pairs,.choices'))
      .filter((e) => vis(e) && (!e.closest('.card') || e.classList.contains('card')) && !e.closest('.sheet .sheet') );
    const sheet = act.querySelector('.sheet');
    for (let a = 0; a < blocks.length; a++) for (let b = a + 1; b < blocks.length; b++) {
      const A = blocks[a], B = blocks[b];
      if (A.contains(B) || B.contains(A)) continue;
      if (sheet && (sheet.contains(A) !== sheet.contains(B))) continue;   // the sheet covers the work column on purpose
      const r1 = A.getBoundingClientRect(), r2 = B.getBoundingClientRect();
      const ix = Math.min(r1.right, r2.right) - Math.max(r1.left, r2.left);
      const iy = Math.min(r1.bottom, r2.bottom) - Math.max(r1.top, r2.top);
      if (ix > 2 && iy > 2) out.push(`overlap: ${label(A)} x ${label(B)}`);
    }
    // Hemy never covers text
    const hemy = document.getElementById('hemy');
    if (hemy && vis(hemy)) {
      const hr = hemy.getBoundingClientRect();
      for (const e of blocks) {
        if (sheet && sheet.contains(e)) continue;
        const r = e.getBoundingClientRect();
        const ix = Math.min(r.right, hr.right) - Math.max(r.left, hr.left);
        const iy = Math.min(r.bottom, hr.bottom) - Math.max(r.top, hr.top);
        if (ix > 2 && iy > 2 && hr.width > 0) out.push(`Hemy covers: ${label(e)}`);
      }
    }
    const small = Array.from(act.querySelectorAll('*')).filter((e) => vis(e) && Array.from(e.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 21.5);
    for (const e of small) out.push(`text under 22px: "${e.textContent.trim().slice(0, 30)}" ${getComputedStyle(e).fontSize}`);
    const taps = Array.from(act.querySelectorAll('button,input')).filter((b) => vis(b) && b.getBoundingClientRect().height > 0 && b.getBoundingClientRect().height < 87.5);
    for (const b of taps) out.push(`tap target under 88px: ${label(b)} ${Math.round(b.getBoundingClientRect().height)}`);
    // the sheets the jump opens must be there (INPUTS section 2, finding 4), and the night call must show its state
    const want = { 'lk-type': '.sheet', 'lk-say': '.sheet', 'ci-privacy': '.pv-sheet', 'lk-call': '.call-status.live', 'lk-call-seen': '.call-status.live',
      'lk-call-coming': '.call', 'lk-call-fallback': '.call .phone-num', 'lk-call-key': '[data-screen="lk-key"]' }[document.documentElement.dataset.shot || ''];
    if (want && !document.querySelector(want)) out.push(`missing on this shot: ${want}`);
    return out;
  });
  if (errors.length) issues.push(...errors.map((e) => 'console: ' + e));
  if (issues.length) problems.push(`${name}:\n  ` + issues.join('\n  '));
  await page.screenshot({ path: `${OUT}${name}.png` });
  count++;
  await page.close();
}
await browser.close();
console.log(`${count} shots in ${OUT}`);
console.log(problems.length ? problems.join('\n') : 'no automatic issues found');
