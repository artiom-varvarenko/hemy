// Render every caption of the film as a transparent PNG band (1920x220, the bottom of the frame) with the product's
// fonts, for tools/assemble.py to burn in. The captions are the spoken words themselves (WORK/narration.json, made by
// tools/narrate.py from the voices' own word timings, plus the guests' words). Also counts the lines (at most two).
//   node pitch/video/tools/captions.mjs --work DIR [--src DIR]
// The page is pitch/video/web/caption.html; everything is served from disk (no server needed).
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const PW_DIR = process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/';
const require = createRequire(PW_DIR);
const { chromium } = require('playwright');
const HERE = path.dirname(fileURLToPath(import.meta.url));
const VIDEO = path.resolve(HERE, '..');
const HEMY = path.resolve(VIDEO, '..', '..');
const args = Object.fromEntries(process.argv.slice(2).reduce((a, x, i, l) => (x.startsWith('--') ? a.concat([[x.slice(2), l[i + 1] && !l[i + 1].startsWith('--') ? l[i + 1] : '1']]) : a), []));
const WORK = args.work;
const SRC_WEB = path.join(args.src || path.join(HEMY, 'src'), 'web');
const ORIGIN = 'http://film.local/';
const SC = JSON.parse(fs.readFileSync(path.join(VIDEO, 'scenes.json'), 'utf8'));
const NAR = JSON.parse(fs.readFileSync(path.join(WORK, 'narration.json'), 'utf8'));
const BAND = 220;
const out = path.join(WORK, 'captions');
fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });

const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const browser = await chromium.launch({ args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: SC.width, height: SC.height } });
await ctx.route(ORIGIN + '**', (route) => {
  const u = new URL(route.request().url());
  let f = null;
  if (u.pathname.startsWith('/video/')) f = path.join(VIDEO, 'web', decodeURIComponent(u.pathname.slice(7)));
  else if (u.pathname.startsWith('/static/')) f = path.join(SRC_WEB, decodeURIComponent(u.pathname.slice(8)));
  if (!f || !fs.existsSync(f)) return route.fulfill({ status: 404 });
  return route.fulfill({ path: f });
});
const page = await ctx.newPage();
await page.goto(ORIGIN + 'video/caption.html');
await page.evaluate(() => document.fonts.ready);
const list = NAR.captions.map((c, i) => ({ scene: c.who || 'line', i, start: c.start, end: c.end, text: c.text, who: c.who }));
for (const c of list) {
  // a speaker's name in front (Lena: “...”) is set in the caption's accent colour
  const html = esc(c.text).replace(/^(Lena|Night manager|Stranger): /, '<em>$1:</em> ');
  const lines = await page.evaluate((h) => {
    const el = document.getElementById('caption');
    el.style.webkitLineClamp = 'unset';
    el.innerHTML = h;
    el.classList.add('on');
    const lh = parseFloat(getComputedStyle(el).lineHeight);
    const pad = parseFloat(getComputedStyle(el).paddingTop) + parseFloat(getComputedStyle(el).paddingBottom);
    return Math.round((el.getBoundingClientRect().height - pad) / lh);
  }, html);
  await page.waitForTimeout(60);
  c.lines = lines;
  c.png = path.join(out, `cap-${String(c.i).padStart(2, '0')}.png`);
  await page.screenshot({ path: c.png, omitBackground: true, clip: { x: 0, y: SC.height - BAND, width: SC.width, height: BAND } });
}
// the frame's honest notes (waits cut, a scene shown faster): small labels under the robot screen, full-frame PNGs
const badges = (NAR.badges || []).map((b, i) => Object.assign({ i }, b));
if (badges.length) {
  const bp = await ctx.newPage();
  await bp.setContent(`<html><head><link rel="stylesheet" href="${ORIGIN}static/shared/tokens.css"></head><body style="margin:0;width:1920px;height:1080px;background:transparent">
    <div id="b" style="position:absolute;top:866px;padding:5px 14px;border-radius:8px;background:rgba(12,9,8,.88);color:#E0D3C9;font:600 21px/1.2 var(--f-text);box-shadow:0 0 0 2px #3A2E2B"></div></body></html>`);
  await bp.evaluate(() => document.fonts.ready);
  for (const b of badges) {
    await bp.evaluate(([t, kind]) => { const el = document.getElementById('b'); el.textContent = t;
      el.style.left = kind === 'speed' ? '60px' : (kind === 'hold' ? '600px' : '320px'); }, [b.text, b.kind || 'skip']);
    b.png = path.join(out, `badge-${String(b.i).padStart(2, '0')}.png`);
    await bp.screenshot({ path: b.png, omitBackground: true });
  }
}
await browser.close();
fs.writeFileSync(path.join(WORK, 'captions.json'), JSON.stringify({ band: BAND, captions: list, badges }, null, 1));
const bad = list.filter((c) => c.lines > 2 || c.end - c.start < 1.95);
console.log(`captions: ${list.length} rendered` + (bad.length ? `; PROBLEMS: ${bad.map((c) => `#${c.i} (${c.lines} lines, ${(c.end - c.start).toFixed(1)} s): ${c.text.slice(0, 40)}`).join(', ')}` : '; all at most two lines and at least 2 s'));
