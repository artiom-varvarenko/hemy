// Screenshots of every screen. Run: node shot.mjs [filter]   (static server on :8005 serving this folder)
import { createRequire } from 'module';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const BASE = 'http://127.0.0.1:8005/index.html';
const OUT = new URL('./shots/', import.meta.url).pathname;
const filter = process.argv[2] || '';

const jobs = [];
const big = [1920, 1200];
const all = ['attract', 'home', 'checkin-scan', 'checkin-key', 'lostkey-room', 'lostkey-question', 'lostkey-full', 'lostkey-human'];
for (const s of all) jobs.push({ s, vp: big });                     // default time per screen
for (const s of ['attract', 'home', 'checkin-key']) jobs.push({ s, vp: big, time: 'night' });
for (const s of ['lostkey-question']) jobs.push({ s, vp: big, time: 'day' });
jobs.push({ s: 'home', vp: big, lang: 'de' });
jobs.push({ s: 'checkin-key', vp: big, lang: 'de' });
jobs.push({ s: 'lostkey-question', vp: big, lang: 'de' });
for (const vp of [[1280, 800], [1920, 1080], [1280, 720]]) for (const s of all) jobs.push({ s, vp });
jobs.push({ s: 'lostkey-question', vp: [1280, 720], lang: 'de' });
jobs.push({ s: 'home', vp: [1280, 720], lang: 'de' });

const browser = await chromium.launch({ args: ['--no-sandbox', '--disable-gpu'] });
const problems = [];
for (const j of jobs) {
  const name = `${j.s}-${j.time || 'default'}${j.lang ? '-' + j.lang : ''}-${j.vp[0]}x${j.vp[1]}`;
  if (filter && !name.includes(filter)) continue;
  const page = await browser.newPage({ viewport: { width: j.vp[0], height: j.vp[1] } });
  const q = new URLSearchParams({ screen: j.s });
  if (j.time) q.set('time', j.time);
  if (j.lang) q.set('lang', j.lang);
  await page.goto(`${BASE}?${q}`);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(2900);
  // automatic checks: anything outside the viewport, text overflowing its box, collisions between text blocks
  const issues = await page.evaluate(() => {
    const out = [];
    const W = innerWidth, H = innerHeight;
    const act = document.querySelector('.screen.active');
    const els = Array.from(act.querySelectorAll('h1,h2,p,button,dd,dt,.t-xl,.card,.mark,.tile,.opt,.key,.phone,.dots,.ticks,.doc'));
    for (const el of els) {
      const r = el.getBoundingClientRect();
      if (r.width === 0) continue;
      if (el.closest('.mint')) continue;
      if (r.right > W + 1 || r.bottom > H + 1 || r.left < -1 || r.top < -1) out.push(`out of viewport: ${el.className || el.tagName} "${(el.textContent || '').trim().slice(0, 30)}" ${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}`);
      if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflow !== 'hidden') out.push(`text overflows: ${el.className || el.tagName} "${(el.textContent || '').trim().slice(0, 30)}"`);
      if (el.tagName === 'BUTTON') {
        const rg = document.createRange(); rg.selectNodeContents(el); const tr = rg.getBoundingClientRect();
        if (tr.width > r.width - 12) out.push(`text tight in button (${Math.round(tr.width)} of ${Math.round(r.width)}px): "${el.textContent.trim().slice(0, 30)}"`);
        const parent = el.parentElement.getBoundingClientRect();
        if (r.right > parent.right + 1 && !el.closest('.mocknav')) out.push(`button outside its row: "${el.textContent.trim().slice(0, 30)}"`);
      }
    }
    const texts = Array.from(act.querySelectorAll('h1,h2,p,.t-xl,.langs,.mark,.card,.doc,.dots,.ticks,.row,.facts,.read,.phone,.tiles,.pad,.options,.field-note'))
      .filter((e) => !e.closest('.card') || e.classList.contains('card'));
    for (let a = 0; a < texts.length; a++) for (let b = a + 1; b < texts.length; b++) {
      const A = texts[a], B = texts[b];
      if (A.contains(B) || B.contains(A)) continue;
      const r1 = A.getBoundingClientRect(), r2 = B.getBoundingClientRect();
      const ix = Math.min(r1.right, r2.right) - Math.max(r1.left, r2.left);
      const iy = Math.min(r1.bottom, r2.bottom) - Math.max(r1.top, r2.top);
      if (ix > 2 && iy > 2) out.push(`overlap: ${A.className || A.tagName} x ${B.className || B.tagName}`);
    }
    const small = Array.from(act.querySelectorAll('*')).filter((e) => e.childNodes.length && Array.from(e.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 22);
    for (const e of small) out.push(`text under 22px: "${e.textContent.trim().slice(0, 30)}" ${getComputedStyle(e).fontSize}`);
    const taps = Array.from(act.querySelectorAll('button')).filter((b) => b.getBoundingClientRect().height < 88 && b.getBoundingClientRect().height > 0);
    for (const b of taps) out.push(`tap target under 88px: "${b.textContent.trim().slice(0, 30)}" ${Math.round(b.getBoundingClientRect().height)}`);
    return out;
  });
  if (issues.length) problems.push(`${name}:\n  ` + issues.join('\n  '));
  await page.screenshot({ path: `${OUT}${name}.png` });
  await page.close();
}
await browser.close();
console.log(problems.length ? problems.join('\n') : 'no automatic issues found');
