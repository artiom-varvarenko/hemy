// Renders every sign to PDF and PNG with headless Chromium (Playwright).
// Run from anywhere: node /home/user/projects/hack-apertus-basel/hemy/design/signage/render.mjs [name ...]
import { createRequire } from 'module';
import path from 'path';
import { fileURLToPath } from 'url';
const require = createRequire('/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const DIR = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(DIR, 'out');
const MM = 96 / 25.4;
// name, html, page size in mm (print) or px (screen), outputs
const JOBS = [
  { name: 'hotel-apertus-A3', html: 'hotel-a3.html', mm: [297, 420], pdf: true, png: 2, a4: 'hotel-apertus-A4' },
  { name: 'impostors-wanted-A3', html: 'impostors-a3.html', mm: [297, 420], pdf: true, png: 2, a4: 'impostors-wanted-A4' },
  { name: 'table-labels-A5', html: 'labels-a5.html', mm: [210, 148], pdf: true, png: 3, pages: { 'minibar-A5': '#minibar', 'bar-A5': '#bar' } },
  { name: 'table-tents-A4', html: 'tents-a4.html', mm: [210, 297], pdf: true, png: 0 },
  { name: 'hotel-apertus-1920x1080', html: 'hotel-screen.html', px: [1920, 1080], png: 1 },
  { name: 'hotel-apertus-1920x1080-night', html: 'hotel-screen.html?night', px: [1920, 1080], png: 1 },
];
const only = process.argv.slice(2);
const browser = await chromium.launch();
for (const job of JOBS) {
  if (only.length && !only.some(o => job.name.includes(o))) continue;
  const w = job.mm ? Math.round(job.mm[0] * MM) : job.px[0];
  const h = job.mm ? Math.round(job.mm[1] * MM) : job.px[1];
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: job.png || 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const [file, query] = job.html.split('?');
  await page.goto('file://' + path.join(DIR, file) + (query ? '?' + query : ''));
  await page.waitForFunction(() => document.body.dataset.ready === '1');
  // collisions: report any two placed text boxes or card/slot that overlap, and anything outside the page
  const report = await page.evaluate(() => {
    const out = [];
    for (const pageEl of document.querySelectorAll('.page')) {
    const P = pageEl.getBoundingClientRect();
    const els = [...pageEl.querySelectorAll('.abs, .mint, .slot, .pict, .lmark')];
    for (const e of els) {
      const r = e.getBoundingClientRect();
      if (r.left < P.left - 0.5 || r.top < P.top - 0.5 || r.right > P.right + 0.5 || r.bottom > P.bottom + 0.5)
        out.push(`outside page: ${e.className} "${(e.textContent || '').trim().slice(0, 30)}"`);
    }
    // every pair of placed things (text boxes, card, slot, pictogram, mark) must keep apart; gap = smallest distance in px
    const things = [...pageEl.querySelectorAll('.abs, .mint, .page > .card, .slot, .pict, .lmark')];
    const name = e => (e.className.baseVal !== undefined ? 'pictogram' : e.className.split(' ')[0]) + ' "' + (e.textContent || '').trim().slice(0, 18) + '"';
    for (let i = 0; i < things.length; i++) for (let j = i + 1; j < things.length; j++) {
      const a = things[i].getBoundingClientRect(), b = things[j].getBoundingClientRect();
      const gx = Math.max(b.left - a.right, a.left - b.right), gy = Math.max(b.top - a.bottom, a.top - b.bottom);
      const isSlotPair = (things[i].classList.contains('slot') || things[j].classList.contains('slot')) && (things[i].classList.contains('mint') || things[j].classList.contains('mint'));
      if (gx < 0 && gy < 0 && !isSlotPair) out.push(`overlap: ${name(things[i])} / ${name(things[j])}`);
    }
    }
    return out;
  });
  if (job.pdf) await page.pdf({ path: path.join(OUT, job.name + '.pdf'), preferCSSPageSize: true, printBackground: true });
  if (job.a4) {
    // the same poster scaled to A4 (A3 and A4 share the ratio 1:1.414), for venues with an A4 printer only
    await page.addStyleTag({ content: '@page { size: 210mm 297mm; margin: 0; }' });
    await page.pdf({ path: path.join(OUT, job.a4 + '.pdf'), width: '210mm', height: '297mm', preferCSSPageSize: false, scale: 210 / 297, printBackground: true });
  }
  if (job.pages) {
    // one PDF and one PNG per page as well
    let i = 1;
    for (const [nm, sel] of Object.entries(job.pages)) {
      if (job.pdf) await page.pdf({ path: path.join(OUT, nm + '.pdf'), preferCSSPageSize: true, printBackground: true, pageRanges: String(i) });
      await page.locator(sel).screenshot({ path: path.join(OUT, nm + '.png') });
      i++;
    }
  } else if (job.png) await page.screenshot({ path: path.join(OUT, job.name + '.png'), fullPage: false });
  else if (job.pdf) await page.screenshot({ path: path.join(OUT, job.name + '.png'), fullPage: true });
  console.log(job.name, errors.length ? 'ERRORS ' + errors.join(' | ') : 'ok', report.length ? '\n  ' + report.join('\n  ') : '');
  await ctx.close();
}
await browser.close();
// one A4 file with everything for a venue printer: both posters, both table tents
if (!only.length) {
  const { execFileSync } = await import('child_process');
  const f = n => path.join(OUT, n);
  execFileSync('qpdf', ['--empty', '--pages', f('hotel-apertus-A4.pdf'), f('impostors-wanted-A4.pdf'), f('table-tents-A4.pdf'), '--', f('print-all-A4.pdf')]);
  console.log('print-all-A4 ok');
}
