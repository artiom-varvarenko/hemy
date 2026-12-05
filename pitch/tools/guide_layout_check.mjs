#!/usr/bin/env node
// guide_layout_check.mjs: the guided deck's layout checker (src/web/guide). Written Sat 5 Dec 2026 at Hack Apertus
// Basel after the captain's screenshots of overlapping focus rings ("fix all of these issues with slides").
//
// It opens the deck in a headless browser, goes through every step of every slide in stage mode and in tour mode (and
// the print view), and finds by measurement what a person would find by looking: rings that cross things, Hemy or the
// bubble over text, text spilling out of its card or cut, overlapping text, lines drawn over text, text too small,
// content leaving the canvas or the 72 px margin, misaligned rows, steps that change nothing or look different after
// Back and Next. It reads only the rendered page (DOM boxes, computed styles, hit tests and screenshots); it does not
// use the deck's own ring code. It changes nothing in the deck.
//
//   node pitch/tools/guide_layout_check.mjs                      all slides, stage + tour + print, report in /tmp
//   node pitch/tools/guide_layout_check.mjs --slides 3,7 --mode present --shots --out /tmp/glc
//   node pitch/tools/guide_layout_check.mjs --help               every option and what it cannot see
//
// Exit code: 0 no defect, 1 at least one defect, 2 the deck did not load or the tool failed. Notes never fail a run.
import { createRequire } from 'module';
import fs from 'fs';
import os from 'os';
import path from 'path';
import zlib from 'zlib';

const HELP = `guide_layout_check.mjs: measures the guided deck for layout defects, step by step.

Options
  --slides 3,7          only these slides (1-based); default all
  --mode M              present | tour | print | both (present + tour) | all (present + tour + print); default all
  --out DIR             where report.json (and with --shots the PNGs) go; default ${path.join(os.tmpdir(), 'guide-layout-check')}
  --base URL            the deck; default http://127.0.0.1:8048/static/guide/index.html (the preview, no backend)
  --shots               keep a PNG per step: DIR/<mode>-sNN-kK.png (print: DIR/print-sNN.png)
  --motion              keep animations (default: ?motion=0, the calm version, so every step settles at once)
  --short               the 5-minute path (?short=1): steps marked short: false are skipped
  --no-backforward      skip the Back-then-Next check on every step (about half the run time)
  --chromium PATH       a browser binary (default: Playwright's own Chromium)
  --dump                also write every raw measurement: DIR/raw-<mode>-sNN-kK.json (to debug a finding)
  --inject-css FILE     add this CSS to the page after it loads (to test that a check catches a fault you provoke)
  --help                this text

What it checks on every step (kind: what)
  ring     focus rings (the deck's ring overlay, or a CSS outline on any element): ring crossing or touching another
           ring (< 4 px), text of another part or a small mark; ring touching its own
           text; ring enclosing text that is not the part; ring around nothing; ring under the bubble or Hemy; ring
           leaving the canvas; a pointed-at part (outside drawings) without a ring; a selector of the step's "at" that
           matches nothing visible
  point    Hemy's eyes do not look toward the part the step points at (angle > 60 degrees, or no gaze at all)
  cover    the bubble or Hemy over any visible text, number, small mark or the step's part (pixels of a screenshot with
           and without the guide layer); in tour mode a slide's own tourBubble over its headline area (the headline,
           a kicker or the brand mark above it, shown or hidden) is a note
  bubble   bubble text outside the bubble or under 4 px from its edge; bubble off the canvas or under 6 px from its
           edge; the tail not pointing at Hemy; Hemy outside the canvas
  text     a text line outside the box of its nearest ancestor that paints a background, border or shadow (spill),
           closer than 4 px to that box's painted edge (touch), cut by an overflow-hidden ancestor or the canvas,
           a line clipped away inside a box that is partly visible
  overlap  two visible text lines of different lines/elements whose glyph boxes overlap
  line     an svg line or path drawn above a text line and crossing it, or drawn over the inside of a card that does
           not hold it (sampled every 6 px along the path, stacking read by hit tests); a line running under text with
           no card between them is a note
  size     visible text under 16 px on the 1920 canvas (defect), under 20 px (note)
  dim      text of the step's part with contrast under 3:1 against what is behind it (defect); other text under 1.6:1 (note)
  break    a word split across two lines ("Booking e-" / "mail"); one orphan word on the last line of a headline
           (>= 60 px) or of the stage bubble (defect); of a 30 px+ body text or the tour bubble (note)
  hidden   text under an element that paints over it (hit test); an element the step marked as shown
           (.is-shown, .rv without .rv-hidden) whose opacity is still 0
  canvas   visible content leaving the canvas or under 6 px from its edge; slide text crossing the 72 px margin by
           more than 3 px (painted boxes: note); content over the source line at the bottom left
  align    a row (or column) of 3+ sibling elements of the same kind whose tops, centres and bottoms (lefts, centres,
           rights) all differ by more than 2 px; unequal gaps (> 4 px) in a row of equal-sized things (not for
           absolutely placed items, whose places come from data, nor inside a turned card)
  state    Back then Next gives a different picture (visible texts, rings, bubble, Hemy's place) than the first arrival;
           a step that changes nothing at all (only the bubble: note); a .g-focus mark left on a part the step does
           not name; a page error
  tour     the tour bar or the voice note over the canvas; the canvas not fully on screen
  print    (print view, end state) everything above that applies to a still page, plus parts of a build still at
           opacity 0, and texts shown on the stage's last step but missing in print (note: the PDF may leave out
           pending numbers on purpose)
  source   a slide with numbers and no source line (note)

Report: DIR/report.json ({ meta, steps: [{ mode, slide, step, findings: [{ severity, kind, what, items, box }] }] })
and a table on stdout: one line per step with a count per kind, then every defect. Boxes are canvas px (1920 x 1080).

What it cannot see (limits)
${'@LIMITS@'}
`;

const LIMITS = [
  'Text and icons inside pictures (screenshots of the robot screen, the kiosk PNGs, the recorded video) are pixels: an icon leaving its tile inside a screenshot, or small print inside it, is not measured.',
  'Glyph boxes come from font metrics (ascent, descent, side bearings of the whole word), not from the drawn glyph outlines: a touch or overlap closer than about 2 px can be missed or reported, italic overhangs are approximate.',
  'Stacking of svg lines over text is read from hit tests on the stroke centre line, sampled every 6 px: a line thinner than one pixel, a crossing shorter than 6 px, strokes with pointer-events tricks, and pseudo-element (::before/::after) paint are not seen; svg <use> pictograms are treated as marks, not as lines.',
  '"Hidden under" counts an element as painting where it has a background colour or image (30%+ alpha), is an image/video/canvas/iframe, or is a filled svg shape; borders alone, box-shadows, masks and clip-paths are not counted as cover. Text under a view that covers half the canvas or more (slide 3\'s live demo view) is treated as not shown and not checked.',
  'Contrast is the text colour (with all ancestor opacities) blended over the nearest ancestor background of 60%+ alpha; gradients and pictures behind text are not read.',
  'It cannot judge meaning: whether a ring marks the right thing for the words in the line, whether a caption or source line is stale, whether a step\'s line names two things while one is ringed. It only checks that every selector of the step\'s "at" finds something visible and that every ring encloses a part.',
  'Hemy\'s pointing is judged by the direction of his eyes (the rig\'s pupils offset); the arm gesture is a short one-shot and is not measured.',
  'Slide 3\'s live demo view (the stage deck\'s slide 3 opened over the canvas at its last step) is measured as it opens, but its own recorded-session steps (driven by Next) and the live kiosk iframe are not stepped through.',
  'Alignment is checked only between sibling elements of the same tag and classes; layouts made of differently classed elements, or svg shapes, are not compared. A deliberate stagger would be reported.',
  'Animations: by default the calm version (?motion=0) is measured after the page settles; with --motion it waits for running finite animations to end, so states in the middle of an animation are not checked.',
  'Only one window size per mode is measured (1920 x 1080 stage, 1920 x 1144 tour, which put the canvas at scale 1); the phone layout of the tour (portrait, text panel under the slide) is not checked.',
  'Clicks are not tested: what Hemy says or shows after a tap on a part is not measured, only the stepped path.',
  'Taste is not measured: an area that looks empty or unfinished, text that is crowded but does not touch (gaps of 2 to 8 px between different blocks), colour and decoration choices.',
  'Turned elements (the key card, the reception sign) are measured by their upright bounding boxes: alignment and "touches its box" are skipped inside them.',
];

// ------------------------------------------------------------------------------------------------ arguments
function parseArgs(argv) {
  const a = { slides: null, mode: 'all', out: path.join(os.tmpdir(), 'guide-layout-check'), base: 'http://127.0.0.1:8048/static/guide/index.html', shots: false, motion: false, short: false, backforward: true, chromium: null, dump: false, inject: null };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    const val = () => { const v = argv[++i]; if (v == null) { console.error('missing value after ' + k); process.exit(2); } return v; };
    if (k === '--help' || k === '-h') { console.log(HELP.replace('@LIMITS@', LIMITS.map((l, j) => '  ' + (j + 1) + '. ' + l).join('\n'))); process.exit(0); }
    else if (k === '--slides') a.slides = val().split(',').map((x) => parseInt(x, 10)).filter((x) => x > 0);
    else if (k === '--mode') a.mode = val();
    else if (k === '--out') a.out = val();
    else if (k === '--base') a.base = val();
    else if (k === '--shots') a.shots = true;
    else if (k === '--motion') a.motion = true;
    else if (k === '--short') a.short = true;
    else if (k === '--no-backforward') a.backforward = false;
    else if (k === '--chromium') a.chromium = val();
    else if (k === '--dump') a.dump = true;
    else if (k === '--inject-css') a.inject = fs.readFileSync(val(), 'utf8');
    else { console.error('unknown option ' + k + ' (see --help)'); process.exit(2); }
  }
  const modes = { present: ['present'], tour: ['tour'], print: ['print'], both: ['present', 'tour'], all: ['present', 'tour', 'print'] }[a.mode];
  if (!modes) { console.error('--mode must be present, tour, print, both or all'); process.exit(2); }
  a.modes = modes;
  return a;
}

// ------------------------------------------------------------------------------------------------ small helpers
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const inside = (outer, b) => b.x >= outer.x - 0.01 && b.y >= outer.y - 0.01 && b.x + b.w <= outer.x + outer.w + 0.01 && b.y + b.h <= outer.y + outer.h + 0.01;
const grow = (r, d) => ({ x: r.x - d, y: r.y - d, w: r.w + 2 * d, h: r.h + 2 * d });
const apart = (a, b) => Math.max(0, a.x - (b.x + b.w), b.x - (a.x + a.w), a.y - (b.y + b.h), b.y - (a.y + a.h));
const inter = (a, b) => { const x = Math.max(a.x, b.x); const y = Math.max(a.y, b.y); const w = Math.min(a.x + a.w, b.x + b.w) - x; const h = Math.min(a.y + a.h, b.y + b.h) - y; return w > 0 && h > 0 ? { x, y, w, h } : null; };
const R1 = (r) => r && ({ x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h) });
const q = (s, n = 48) => { s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
const W = 1920; const H = 1080;

function memAvailableMB() {
  try { const m = /MemAvailable:\s+(\d+)/.exec(fs.readFileSync('/proc/meminfo', 'utf8')); return m ? Math.round(+m[1] / 1024) : Infinity; } catch (e) { return Infinity; }
}

// ------------------------------------------------------------------------------------------------ PNG (screenshots)
function decodePNG(buf) {
  let p = 8; let w = 0; let h = 0; let depth = 8; let type = 6; let lace = 0; const idat = [];
  while (p < buf.length) {
    const len = buf.readUInt32BE(p); const t = buf.toString('ascii', p + 4, p + 8); const d = buf.subarray(p + 8, p + 8 + len);
    if (t === 'IHDR') { w = d.readUInt32BE(0); h = d.readUInt32BE(4); depth = d[8]; type = d[9]; lace = d[12]; }
    else if (t === 'IDAT') idat.push(d);
    else if (t === 'IEND') break;
    p += 12 + len;
  }
  if (depth !== 8 || lace) throw new Error('unsupported PNG (depth ' + depth + ', interlace ' + lace + ')');
  const bpp = { 6: 4, 2: 3, 0: 1, 4: 2 }[type];
  if (!bpp) throw new Error('unsupported PNG colour type ' + type);
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * bpp; const out = new Uint8Array(w * h * 3);
  let prev = new Uint8Array(stride); let cur = new Uint8Array(stride);
  for (let y = 0; y < h; y++) {
    const off = y * (stride + 1); const f = raw[off];
    for (let i = 0; i < stride; i++) {
      const x = raw[off + 1 + i]; const a = i >= bpp ? cur[i - bpp] : 0; const b = prev[i]; const c = i >= bpp ? prev[i - bpp] : 0;
      let v;
      if (f === 0) v = x; else if (f === 1) v = x + a; else if (f === 2) v = x + b; else if (f === 3) v = x + ((a + b) >> 1);
      else { const pp = a + b - c; const pa = Math.abs(pp - a); const pb = Math.abs(pp - b); const pc = Math.abs(pp - c); v = x + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c); }
      cur[i] = v & 255;
    }
    for (let xx = 0; xx < w; xx++) {
      const s = xx * bpp; const o = (y * w + xx) * 3;
      if (bpp >= 3) { out[o] = cur[s]; out[o + 1] = cur[s + 1]; out[o + 2] = cur[s + 2]; } else { out[o] = out[o + 1] = out[o + 2] = cur[s]; }
    }
    const t = prev; prev = cur; cur = t;
  }
  return { w, h, rgb: out };
}

// pixels painted by the guide layer: label 1 = bubble (its box and tail), 2 = Hemy (his box); integral images per label
function layerMask(a, b, zones) {
  const w = a.w; const h = a.h;
  const I1 = new Int32Array((w + 1) * (h + 1)); const I2 = new Int32Array((w + 1) * (h + 1));
  const inZ = (zs, x, y) => zs.some((r) => x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h);
  let hx0 = Infinity; let hy0 = Infinity; let hx1 = -1; let hy1 = -1; let n1 = 0; let n2 = 0;
  for (let y = 0; y < h; y++) {
    let r1 = 0; let r2 = 0;
    const by = zones.bubble.some((r) => y >= r.y && y < r.y + r.h); const hy = zones.hemy.some((r) => y >= r.y && y < r.y + r.h);
    for (let x = 0; x < w; x++) {
      let l = 0;
      if (by || hy) {
        const o = (y * w + x) * 3;
        const d = Math.max(Math.abs(a.rgb[o] - b.rgb[o]), Math.abs(a.rgb[o + 1] - b.rgb[o + 1]), Math.abs(a.rgb[o + 2] - b.rgb[o + 2]));
        if (d > 28) {
          if (by && inZ(zones.bubble, x, y)) l = 1; else if (hy && inZ(zones.hemy, x, y)) l = 2;
        }
      }
      if (l === 1) { r1++; n1++; }
      if (l === 2) { r2++; n2++; if (x < hx0) hx0 = x; if (x > hx1) hx1 = x; if (y < hy0) hy0 = y; if (y > hy1) hy1 = y; }
      const i = (y + 1) * (w + 1) + (x + 1);
      I1[i] = I1[i - w - 1] + r1; I2[i] = I2[i - w - 1] + r2;
    }
  }
  const sum = (I, r) => {
    const x0 = Math.max(0, Math.min(w, Math.floor(r.x))); const y0 = Math.max(0, Math.min(h, Math.floor(r.y)));
    const x1 = Math.max(0, Math.min(w, Math.ceil(r.x + r.w))); const y1 = Math.max(0, Math.min(h, Math.ceil(r.y + r.h)));
    if (x1 <= x0 || y1 <= y0) return 0;
    return I[y1 * (w + 1) + x1] - I[y0 * (w + 1) + x1] - I[y1 * (w + 1) + x0] + I[y0 * (w + 1) + x0];
  };
  return {
    n1, n2,
    count(r) { return { bubble: sum(I1, r), hemy: sum(I2, r) }; },
    hemyBox: hx1 >= 0 ? { x: hx0, y: hy0, w: hx1 - hx0 + 1, h: hy1 - hy0 + 1 } : null,
  };
}

// ------------------------------------------------------------------------------------------------ in the page
// Everything below MEASURE runs inside the page (Playwright serialises the function): no outer names.
function MEASURE(o) {
  const out = { err: null };
  let sec; let layer;
  if (o.print) { sec = document.querySelectorAll('#stage > .slide')[o.secIndex]; layer = sec && sec.querySelector('.g-layer'); }
  else { const d = window.__deck.state; sec = d.slides[d.cur] && d.slides[d.cur].section; layer = document.querySelector('#stage > .g-layer'); }
  if (!sec) return { err: 'no section for this slide' };
  const sr = sec.getBoundingClientRect(); const z = sr.width / 1920 || 1;
  out.origin = { x: sr.left, y: sr.top, z };
  const C = (r) => ({ x: (r.left - sr.left) / z, y: (r.top - sr.top) / z, w: r.width / z, h: r.height / z });
  const csm = new Map(); const S = (e) => { let c = csm.get(e); if (!c) { c = getComputedStyle(e); csm.set(e, c); } return c; };
  const opm = new Map();
  const eop = (e) => {
    if (!e || e.nodeType !== 1 || e === document.documentElement) return 1;
    if (opm.has(e)) return opm.get(e);
    const c = S(e); let v = c.display === 'none' ? 0 : parseFloat(c.opacity); if (isNaN(v)) v = 1;
    if (v > 0) v *= eop(e.parentElement);
    opm.set(e, v); return v;
  };
  const inLayer = (e) => !!(e && e.closest && e.closest('.g-layer, .g-rings'));
  const vis = (e) => { const c = S(e); return c.visibility === 'visible' && eop(e) >= 0.05; };
  const col = (s) => { const m = /rgba?\(([^)]+)\)/.exec(s || ''); if (!m) return null; const p = m[1].split(/[\s,/]+/).filter(Boolean).map(parseFloat); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const STATE = /^(is-|g-focus$|rv$|rv-hidden$|gd-rv$|gd-dim$|s-)/;
  const desc = (e) => {
    if (!e || e.nodeType !== 1) return '';
    const cls = (typeof e.className === 'string' ? e.className : (e.getAttribute('class') || '')).split(/\s+/).filter((c) => c && c !== 'g-focus').slice(0, 3);
    let s = e.tagName.toLowerCase() + (cls.length ? '.' + cls.join('.') : '');
    if (e.dataset && e.dataset.id) s += '[data-id=' + e.dataset.id + ']';
    else if (e.dataset && e.dataset.col) s += '[data-col=' + e.dataset.col + ']';
    return s;
  };
  const pim = new Map();
  const paint = (e) => {
    if (pim.has(e)) return pim.get(e);
    const c = S(e);
    const bg = col(c.backgroundColor);
    const hasBg = !!((bg && bg.a > 0.05) || (c.backgroundImage && c.backgroundImage !== 'none'));
    const bw = {}; let anyB = false;
    ['Top', 'Right', 'Bottom', 'Left'].forEach((s) => { const wv = parseFloat(c['border' + s + 'Width']) || 0; const cc = col(c['border' + s + 'Color']); const on = wv > 0 && c['border' + s + 'Style'] !== 'none' && c['border' + s + 'Style'] !== 'hidden' && (!cc || cc.a > 0.05); bw[s[0].toLowerCase()] = on ? wv : 0; if (on) anyB = true; });
    const sh = !!(c.boxShadow && c.boxShadow !== 'none');
    const all = hasBg || sh;
    const v = { any: hasBg || anyB || sh, bg: hasBg ? (bg || { r: 0, g: 0, b: 0, a: 1 }) : null, bgOpaque: !!(bg && bg.a >= 0.3) || (c.backgroundImage && c.backgroundImage !== 'none'), sides: { t: all || bw.t > 0, r: all || bw.r > 0, b: all || bw.b > 0, l: all || bw.l > 0 }, bw };
    pim.set(e, v); return v;
  };
  const isInline = (e) => { const d = S(e).display; return d === 'inline' || d === 'contents'; };
  // the canvas text measurer: glyph (ink) boxes from font metrics
  const cv = document.createElement('canvas').getContext('2d');
  const mtm = new Map();
  const metrics = (c, word) => {
    const f = c.fontStyle + ' ' + c.fontWeight + ' ' + c.fontSize + ' ' + c.fontFamily;
    const key = f + '|' + c.letterSpacing + '|' + word;
    let m = mtm.get(key);
    if (m) return m;
    cv.font = f;
    try { cv.letterSpacing = c.letterSpacing === 'normal' ? '0px' : c.letterSpacing; } catch (e) { /* old canvas */ }
    const t = cv.measureText(word);
    m = { fa: t.fontBoundingBoxAscent, fd: t.fontBoundingBoxDescent, aa: t.actualBoundingBoxAscent, ad: t.actualBoundingBoxDescent, al: t.actualBoundingBoxLeft, ar: t.actualBoundingBoxRight, w: t.width, fs: parseFloat(c.fontSize) };
    mtm.set(key, m); return m;
  };
  const inkOf = (r, m, isSvg) => {
    let sc = m.fa + m.fd > 0 ? r.h / (m.fa + m.fd) : 1;
    if (!isSvg && sc > 0.9 && sc < 1.1) sc = 1;
    let x0 = r.x - m.al * sc; let x1 = r.x + m.ar * sc;
    if (Math.abs(r.w - m.w * sc) > 0.08 * r.w + 2) { x0 = r.x; x1 = r.x + r.w; }
    const y0 = r.y + (m.fa - m.aa) * sc; const y1 = r.y + (m.fa + m.ad) * sc;
    return { ink: { x: x0, y: y0, w: Math.max(0.5, x1 - x0), h: Math.max(0.5, y1 - y0) }, fs: m.fs * sc };
  };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const bgBehind = (e) => { for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const b = col(S(n).backgroundColor); if (b && b.a >= 0.6) return b; } return { r: 23, g: 18, b: 17, a: 1 }; };
  const contrast = (e, alphaMul) => {
    const fg = col(S(e).color) || { r: 236, g: 227, b: 219, a: 1 }; const bg = bgBehind(e);
    const a = Math.max(0, Math.min(1, (fg.a == null ? 1 : fg.a) * alphaMul));
    const mix = { r: fg.r * a + bg.r * (1 - a), g: fg.g * a + bg.g * (1 - a), b: fg.b * a + bg.b * (1 - a) };
    const l1 = lum(mix); const l2 = lum(bg);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };
  // the box of the nearest ancestor that paints, and the clipping ancestors, of a block
  const cbm = new Map();
  const containerOf = (e, stop) => {
    if (cbm.has(e)) return cbm.get(e);
    let r = null;
    if (e && e !== stop && e !== sec && e.nodeType === 1) {
      if (!isInline(e) && paint(e).any && !(e.classList && e.classList.contains('slide-body'))) {
        const p = paint(e); r = { el: e, box: C(e.getBoundingClientRect()), sides: p.sides, bw: p.bw, desc: desc(e) };
      } else r = containerOf(e.parentElement, stop);
    }
    cbm.set(e, r); return r;
  };
  const clm = new Map();
  const clipsOf = (e) => {
    if (!e || e.nodeType !== 1) return [];
    if (clm.has(e)) return clm.get(e);
    let list = e === sec ? [] : clipsOf(e.parentElement);
    const c = S(e);
    if (!isInline(e) && (c.overflowX !== 'visible' || c.overflowY !== 'visible')) {
      const b = C(e.getBoundingClientRect());
      const bl = (parseFloat(c.borderLeftWidth) || 0) / 1; const bt = (parseFloat(c.borderTopWidth) || 0);
      const br = (parseFloat(c.borderRightWidth) || 0); const bb = (parseFloat(c.borderBottomWidth) || 0);
      const box = { x: b.x + bl, y: b.y + bt, w: b.w - bl - br, h: b.h - bt - bb };
      list = list.concat([{ box, desc: e === sec ? 'the canvas' : desc(e), x: c.overflowX !== 'visible', y: c.overflowY !== 'visible', canvas: e === sec }]);
    }
    clm.set(e, list); return list;
  };
  const rotm = new Map();
  const rotated = (e) => {
    if (!e || e.nodeType !== 1 || e === sec) return false;
    if (rotm.has(e)) return rotm.get(e);
    const t = S(e).transform; let r = false;
    if (t && t !== 'none') { const v = t.slice(t.indexOf('(') + 1, -1).split(',').map(parseFloat); r = t.indexOf('matrix3d') === 0 ? Math.abs(v[1]) > 0.01 || Math.abs(v[4]) > 0.01 : Math.abs(v[1]) > 0.01 || Math.abs(v[2]) > 0.01; }
    if (!r && S(e).rotate && S(e).rotate !== 'none') r = true;
    r = r || rotated(e.parentElement);
    rotm.set(e, r); return r;
  };
  const blm = new Map();
  const blockOf = (e, root) => { if (blm.has(e)) return blm.get(e); let b = e; while (b && b !== root && b.nodeType === 1 && isInline(b) && !(b instanceof SVGElement)) b = b.parentElement; blm.set(e, b); return b; };

  // ---- text lines (words with glyph boxes, grouped per block into lines)
  function gather(root, o2) {
    const lines = []; const splits = []; const blocks = new Map();
    const range = document.createRange();
    const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let bid = 0; const bids = new Map();
    for (let t = tw.nextNode(); t; t = tw.nextNode()) {
      const s = t.nodeValue; if (!s || !s.trim()) continue;
      const p = t.parentElement; if (!p) continue;
      if (!o2.bubble && inLayer(p)) continue;
      if (p.closest('defs, symbol, title, desc, style, script, noscript, template')) continue;
      const op = eop(p);
      if (!o2.bubble && (S(p).visibility !== 'visible' || op < 0.05)) continue;
      if (o2.bubble && op < 0.05) continue;
      const c = S(p); const fc = col(c.color); if (!o2.bubble && fc && fc.a * op < 0.05) continue;
      const svgText = p instanceof SVGElement;
      const block = svgText ? (p.closest('text') || p) : blockOf(p, root);
      if (!bids.has(block)) bids.set(block, ++bid);
      const B = bids.get(block);
      if (!blocks.has(B)) blocks.set(B, { el: block, lines: [] });
      const blk = blocks.get(B);
      const words = [];
      if (svgText) {
        const r = C(p.getBoundingClientRect()); if (r.w < 1 || r.h < 1) continue;
        const m = metrics(c, s.trim()); const k = inkOf(r, m, true);
        words.push({ t: s.trim(), r, ink: k.ink, fs: k.fs });
      } else {
        const re = /\S+/g; let mm;
        while ((mm = re.exec(s))) {
          range.setStart(t, mm.index); range.setEnd(t, mm.index + mm[0].length);
          const rs = Array.prototype.slice.call(range.getClientRects()).filter((x) => x.width > 0.5 && x.height > 0.5).map(C);
          if (!rs.length) continue;
          // fragments on different lines: the word is broken across lines
          const frags = [];
          rs.forEach((r) => { const f = frags.find((g) => Math.abs((g.y + g.h / 2) - (r.y + r.h / 2)) < Math.max(4, r.h * 0.4)); if (f) { const x0 = Math.min(f.x, r.x); f.w = Math.max(f.x + f.w, r.x + r.w) - x0; f.x = x0; } else frags.push(Object.assign({}, r)); });
          if (frags.length > 1) {
            // which characters went to which line: find the break by narrowing the range
            let cut = 1;
            for (let j = 1; j < mm[0].length; j++) { range.setStart(t, mm.index); range.setEnd(t, mm.index + j); const rr = range.getClientRects(); if (rr.length > 1) { cut = j - 1; break; } cut = j; }
            const a1 = mm[0].slice(0, Math.max(1, cut)); const a2 = mm[0].slice(Math.max(1, cut));
            splits.push({ t: mm[0], parts: [a1, a2], box: frags[0], block: B, el: desc(p) });
            frags.forEach((f, j) => { const m = metrics(c, j === 0 ? a1 : a2); const k = inkOf(f, m, false); words.push({ t: j === 0 ? a1 : a2, r: f, ink: k.ink, fs: k.fs, frag: true }); });
          } else {
            const m = metrics(c, mm[0]); const k = inkOf(frags[0], m, false);
            words.push({ t: mm[0], r: frags[0], ink: k.ink, fs: k.fs });
          }
        }
      }
      const focus = !!p.closest('.g-focus');
      const chrome = !!p.closest('.chrome');
      const src = !!p.closest('.chrome-src');
      const ctr = o2.bubble ? null : contrast(p, op);
      words.forEach((wd) => {
        wd.el = p; wd.op = op; wd.focus = focus; wd.chrome = chrome; wd.src = src; wd.contrast = ctr; wd.svg = svgText;
        const L = blk.lines.find((ln) => { const ov = Math.min(ln.y1, wd.r.y + wd.r.h) - Math.max(ln.y0, wd.r.y); return ov > 0.5 * Math.min(ln.y1 - ln.y0, wd.r.h); });
        if (L) { L.words.push(wd); L.y0 = Math.min(L.y0, wd.r.y); L.y1 = Math.max(L.y1, wd.r.y + wd.r.h); } else blk.lines.push({ words: [wd], y0: wd.r.y, y1: wd.r.y + wd.r.h });
      });
    }
    blocks.forEach((blk, B) => {
      const nl = blk.lines.length;
      blk.lines.sort((a, b) => a.y0 - b.y0);
      blk.lines.forEach((ln, li) => {
        ln.words.sort((a, b) => a.r.x - b.r.x);
        const u = (k) => { const xs = ln.words.map((w) => w[k]); const x0 = Math.min.apply(null, xs.map((r) => r.x)); const y0 = Math.min.apply(null, xs.map((r) => r.y)); return { x: x0, y: y0, w: Math.max.apply(null, xs.map((r) => r.x + r.w)) - x0, h: Math.max.apply(null, xs.map((r) => r.y + r.h)) - y0 }; };
        const w0 = ln.words[0];
        const ctr = containerOf(blk.el instanceof SVGElement ? (blk.el.ownerSVGElement || blk.el).parentElement : blk.el, o2.stop);
        const clips = clipsOf(blk.el instanceof SVGElement ? (blk.el.ownerSVGElement || blk.el).parentElement : blk.el);
        const blockBox = C(blk.el.getBoundingClientRect());
        lines.push({
          i: lines.length, block: B, li, nl, t: ln.words.map((w) => w.t).join(' '),
          ink: u('ink'), box: u('r'), fs: Math.max.apply(null, ln.words.map((w) => w.fs)), fsMin: Math.min.apply(null, ln.words.map((w) => w.fs)),
          words: ln.words.map((w) => ({ t: w.t, ink: w.ink, frag: !!w.frag })),
          el: desc(w0.el), blockEl: desc(blk.el), focus: ln.words.some((w) => w.focus), chrome: w0.chrome, src: w0.src, svg: w0.svg,
          op: Math.min.apply(null, ln.words.map((w) => w.op)), contrast: w0.contrast,
          container: ctr ? { box: ctr.box, sides: ctr.sides, bw: ctr.bw, desc: ctr.desc } : null,
          clips: clips.map((c) => ({ box: c.box, desc: c.desc, x: c.x, y: c.y, canvas: c.canvas })), blockBox,
          head: !!(blk.el.closest && blk.el.closest('h1, h2, .hl-h, .t-l')), rot: rotated(blk.el instanceof SVGElement ? (blk.el.ownerSVGElement || blk.el) : blk.el),
        });
        // keep the elements for the hit tests below (not returned)
        lines[lines.length - 1]._els = ln.words.map((w) => w.el);
      });
    });
    return { lines, splits };
  }

  const pe = document.createElement('style');
  pe.textContent = '#stage, #stage * { pointer-events: auto !important; } .g-layer, .g-layer *, .g-rings, .g-rings * { pointer-events: none !important; }';
  const T = gather(sec, { stop: sec });
  out.lines = T.lines; out.splits = T.splits;

  // ---- small marks (icons, dots), painted boxes, pictures
  out.marks = []; out.painted = [];
  const all = sec.querySelectorAll('*');
  for (let i = 0; i < all.length; i++) {
    const e = all[i];
    if (inLayer(e)) continue;
    const isSvgRoot = e.tagName.toLowerCase() === 'svg' && !e.ownerSVGElement;
    if (e instanceof SVGElement && !isSvgRoot) continue;
    if (e.closest('defs, symbol')) continue;
    if (!vis(e)) continue;
    const b = C(e.getBoundingClientRect());
    if (b.w < 2 || b.h < 2) continue;
    const tag = e.tagName.toLowerCase();
    const pic = isSvgRoot || tag === 'img' || tag === 'video' || tag === 'canvas' || tag === 'iframe';
    const p = pic ? null : paint(e);
    const focus = !!e.closest('.g-focus');
    const chrome = !!e.closest('.chrome');
    if ((pic && b.w <= 160 && b.h <= 160) || (!pic && p.any && b.w <= 48 && b.h <= 48 && !e.textContent.trim() && !e.children.length)) out.marks.push({ box: b, desc: desc(e), focus, chrome });
    if (pic || (p && p.any)) {
      const edge = b.x <= 1 || b.y <= 1 || b.x + b.w >= 1919 || b.y + b.h >= 1079;
      const bleed = edge && (b.w >= 480 || b.h >= 270);   // a band or field that runs off the canvas on purpose
      out.painted.push({ box: b, desc: desc(e), pic, bg: !!(p && p.bg), chrome, focus, bleed, text: q2(txt(e)) });
    }
  }
  function txt(e) { const parts = []; const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); for (let t = w.nextNode(); t; t = w.nextNode()) if (t.nodeValue.trim()) parts.push(t.nodeValue.trim()); return parts.join(' '); }
  function q2(s) { s = (s || '').replace(/\s+/g, ' ').trim(); return s.length > 40 ? s.slice(0, 39) + '…' : s; }

  // ---- the parts the step points at, the rings, highlight classes, things marked as shown
  out.focus = Array.prototype.slice.call(sec.querySelectorAll('.g-focus')).map((e) => ({ box: C(e.getBoundingClientRect()), desc: desc(e), svg: e instanceof SVGElement, shown: vis(e), matches: o.at ? safeMatches(e, o.at) : false, text: q2(txt(e)) }));
  function safeMatches(e, s) { try { return e.matches(s); } catch (x) { return false; } }
  out.atParts = [];
  if (o.at) {
    splitSel(o.at).forEach((s) => {
      let list = []; try { list = Array.prototype.slice.call(sec.querySelectorAll(s)); } catch (x) { out.atParts.push({ sel: s, n: 0, shown: 0, bad: true }); return; }
      const shown = list.filter((e) => vis(e) && (() => { const b = C(e.getBoundingClientRect()); return b.w > 1 && b.h > 1; })());
      out.atParts.push({ sel: s, n: list.length, shown: shown.length, box: shown.length ? C(shown[0].getBoundingClientRect()) : null });
    });
  }
  function splitSel(s) { const outS = []; let d = 0; let cur = ''; let qch = null; for (const ch of s) { if (qch) { cur += ch; if (ch === qch) qch = null; continue; } if (ch === '"' || ch === "'") { qch = ch; cur += ch; continue; } if (ch === '(' || ch === '[') d++; if (ch === ')' || ch === ']') d--; if (ch === ',' && d === 0) { outS.push(cur.trim()); cur = ''; continue; } cur += ch; } if (cur.trim()) outS.push(cur.trim()); return outS; }
  const ringHost = document.querySelector('#stage > .g-rings');
  out.ringsAway = !!(ringHost && (ringHost.classList.contains('is-away') || parseFloat(S(ringHost).opacity) < 0.05));
  out.rings = o.print ? [] : Array.prototype.slice.call(document.querySelectorAll('#stage > .g-rings > .g-ring')).map((e) => ({ box: C(e.getBoundingClientRect()), bw: parseFloat(S(e).borderTopWidth) || 0, inset: e.classList.contains('is-inset'), op: eop(e), how: 'overlay' }));
  // a ring drawn as a CSS outline on a part (how the deck drew rings before 09:25, or a slide's own marking) is a ring too
  if (!o.print) for (let i = 0; i < all.length; i++) {
    const e = all[i]; if (inLayer(e) || e instanceof SVGElement) continue;
    const c = S(e); const wv = parseFloat(c.outlineWidth) || 0;
    if (c.outlineStyle === 'none' || wv <= 0 || !vis(e)) continue;
    const oc = col(c.outlineColor); if (oc && oc.a < 0.05) continue;
    const off = parseFloat(c.outlineOffset) || 0; const b = C(e.getBoundingClientRect());
    out.rings.push({ box: { x: b.x - off - wv, y: b.y - off - wv, w: b.w + 2 * (off + wv), h: b.h + 2 * (off + wv) }, bw: wv, inset: off < 0, op: eop(e), how: 'outline on ' + desc(e) });
  }
  out.highlights = [];
  sec.querySelectorAll('[class*="is-"]').forEach((e) => {
    if (inLayer(e)) return;
    const cls = (typeof e.className === 'string' ? e.className : '').split(/\s+/).filter((c) => /^is-(on|active|picked|hl|lit|sel|selected|current|hot)$/.test(c));
    if (cls.length && vis(e)) out.highlights.push({ desc: desc(e), cls: cls.join(' '), matches: o.at ? safeMatches(e, o.at) || !!e.closest('.g-focus') || !!e.querySelector('.g-focus') : false, box: C(e.getBoundingClientRect()) });
  });
  out.shownInvisible = [];
  sec.querySelectorAll(o.print ? '.gd-rv, .rv' : '.is-shown, .rv:not(.rv-hidden)').forEach((e) => {
    if (inLayer(e)) return;
    const own = parseFloat(S(e).opacity); const par = eop(e.parentElement);
    if (par >= 0.05 && S(e).display !== 'none' && (own < 0.05 || S(e).visibility === 'hidden')) out.shownInvisible.push({ desc: desc(e), op: own, box: C(e.getBoundingClientRect()), text: q2(txt(e)) });
  });

  // ---- the guide layer: bubble, tail, Hemy, his eyes
  out.layer = null;
  if (layer) {
    const away = layer.classList.contains('is-away') || parseFloat(S(layer).opacity) < 0.05 || layer.hidden;
    const bub = layer.querySelector('.g-bubble'); const tail = bub && bub.querySelector('.g-tail'); const host = layer.querySelector('.g-hemy');
    const L = { away, bubble: null, hemy: host ? C(host.getBoundingClientRect()) : null, gaze: null, rig: !!(host && host.querySelector('svg')) };
    if (bub && !bub.hidden && S(bub).display !== 'none') {
      const bt = gather(bub, { bubble: true, stop: layer });
      L.bubble = { box: C(bub.getBoundingClientRect()), tail: tail && S(tail).display !== 'none' ? C(tail.getBoundingClientRect()) : null, side: bub.dataset.tail || 'right', lines: bt.lines, splits: bt.splits, over: bub.scrollHeight > bub.clientHeight + 1, text: q2(bub.textContent).slice(0, 80), full: (bub.textContent || '').trim() };
      L.bubble.lines.forEach((l) => { delete l._els; });
    }
    const pup = host && (host.querySelector('.hm-pupils') || host.querySelector('.hm-eyes'));
    if (pup) { const tr = S(pup).translate || ''; const m = /(-?[\d.]+)px\s*(-?[\d.]+)?px?/.exec(tr); L.gaze = m ? { x: parseFloat(m[1]), y: parseFloat(m[2] || 0) } : { x: 0, y: 0 }; }
    out.layer = L;
  }
  const bar = document.querySelector('.g-tour'); const vn = document.getElementById('g-voicenote'); const st = document.getElementById('stage');
  const vr = (e) => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
  out.screen = { w: innerWidth, h: innerHeight, stage: st ? vr(st) : null, bar: bar && S(bar).display !== 'none' ? vr(bar) : null, note: vn && !vn.hidden && S(vn).display !== 'none' ? vr(vn) : null };
  out.source = (sec.querySelector('.chrome-src') || { textContent: '' }).textContent.trim();
  // the headline's area, shown or not (a tour step may hide the headline under its long bubble)
  const hs = Array.prototype.slice.call(sec.querySelectorAll('.hl, h1, .hl-h')).filter((e) => !inLayer(e)).map((e) => C(e.getBoundingClientRect())).filter((b) => b.w > 1 && b.h > 1);
  out.headBox = hs.length ? hs.reduce((u, b) => { const x = Math.min(u.x, b.x); const y = Math.min(u.y, b.y); return { x, y, w: Math.max(u.x + u.w, b.x + b.w) - x, h: Math.max(u.y + u.h, b.y + b.h) - y }; }) : null;

  // ---- sibling groups (alignment)
  out.groups = [];
  const parents = [sec].concat(Array.prototype.slice.call(all));
  parents.forEach((pa) => {
    if (pa instanceof SVGElement || inLayer(pa) || pa.children.length < 3 || !vis(pa)) return;
    const g = new Map();
    Array.prototype.forEach.call(pa.children, (e) => {
      if (e instanceof SVGElement || !vis(e) || isInline(e)) return;
      const k = e.tagName + '.' + (typeof e.className === 'string' ? e.className : '').split(/\s+/).filter((c) => c && !STATE.test(c)).sort().join('.');
      if (!g.has(k)) g.set(k, []);
      g.get(k).push(e);
    });
    g.forEach((list, k) => {
      if (list.length < 3) return;
      const boxes = list.map((e) => C(e.getBoundingClientRect())).filter((b) => b.w >= 8 && b.h >= 8);
      if (boxes.length < 3) return;
      out.groups.push({ key: k.toLowerCase(), parent: desc(pa), boxes, descs: list.map(desc), abs: list.some((e) => S(e).position === 'absolute' || S(e).position === 'fixed'), rot: rotated(pa) || list.some(rotated) });
    });
  });

  // ---- hit tests: text under something that paints; svg lines over text
  document.head.append(pe);
  try {
    const V = (x, y) => [sr.left + x * z, sr.top + y * z];
    const painter = (e) => {
      if (inLayer(e)) return false;
      if (!vis(e)) return false;
      if (e instanceof SVGElement) {
        const tg = e.tagName.toLowerCase();
        if (tg === 'svg' || tg === 'g' || tg === 'text' || tg === 'tspan' || eop(e) < 0.3) return false;
        if (tg === 'image' || tg === 'use') return true;
        const c = S(e); const f = col(c.fill); const st = col(c.stroke);
        const fillOn = c.fill && c.fill !== 'none' && (!f || f.a > 0.05) && (parseFloat(c.fillOpacity) || 0) > 0.05;
        const strokeOn = c.stroke && c.stroke !== 'none' && (!st || st.a > 0.05) && (parseFloat(c.strokeWidth) || 0) > 0;
        return !!(fillOn || strokeOn);
      }
      const tag = e.tagName.toLowerCase();
      if (tag === 'img' || tag === 'video' || tag === 'canvas' || tag === 'iframe') return eop(e) >= 0.3;
      const p = paint(e); return !!(p.bg && p.bgOpaque && eop(e) >= 0.3);
    };
    out.under = [];
    T.lines.forEach((ln) => {
      const pick = [0, Math.floor(ln.words.length / 2), ln.words.length - 1].filter((v, i, a) => a.indexOf(v) === i);
      for (const j of pick) {
        const wd = ln.words[j]; const own = ln._els[j];
        const [vx, vy] = V(wd.ink.x + wd.ink.w / 2, wd.ink.y + wd.ink.h / 2);
        if (vx < 0 || vy < 0 || vx >= innerWidth || vy >= innerHeight) continue;
        const list = document.elementsFromPoint(vx, vy);
        const over = [];
        for (const e of list) {
          if (e === own || e.contains(own)) break;
          if (own.contains(e)) continue;
          if (painter(e) && !(e instanceof SVGElement && (S(e).fill === 'none' || /rgba\(0, 0, 0, 0\)/.test(S(e).fill)))) over.push(e);   // lines over text: see "line" below
        }
        if (!over.length) continue;
        // under a view over the whole canvas (slide 3's live demo view): the text is simply not shown
        if (over.some((e) => { const pb = C(e.getBoundingClientRect()); return pb.w * pb.h >= 0.5 * 1920 * 1080; }) || over.some((e) => e.closest('.g3-livewrap') && !own.closest('.g3-livewrap'))) { ln.gone = true; return; }
        out.under.push({ line: ln.i, by: desc(over[0]), at: { x: wd.ink.x + wd.ink.w / 2, y: wd.ink.y + wd.ink.h / 2 }, word: wd.t }); return;
      }
    });
    // svg strokes: sample along each stroked shape; where a sample falls in a word's glyph box, read the stacking
    out.cross = []; out.overBox = [];
    const grid = new Map(); const G = 64;
    T.lines.forEach((ln) => ln.gone || ln.words.forEach((wd, j) => {
      const b = grow2(wd.ink, -1.5); if (b.w <= 0 || b.h <= 0) return;
      for (let gx = Math.floor(b.x / G); gx <= Math.floor((b.x + b.w) / G); gx++) for (let gy = Math.floor(b.y / G); gy <= Math.floor((b.y + b.h) / G); gy++) { const k = gx + ',' + gy; if (!grid.has(k)) grid.set(k, []); grid.get(k).push({ ln, j, b }); }
    }));
    function grow2(r, d) { return { x: r.x - d, y: r.y - d, w: r.w + 2 * d, h: r.h + 2 * d }; }
    const seen = new Set();
    sec.querySelectorAll('line, polyline, path, polygon').forEach((g) => {
      if (inLayer(g) || g.closest('defs, symbol, marker, clipPath, mask, pattern')) return;
      if (!vis(g)) return;
      const c = S(g); if (!c.stroke || c.stroke === 'none') return;
      const sw = parseFloat(c.strokeWidth); if (!(sw > 0)) return;
      const sc = col(c.stroke); if (sc && sc.a * (parseFloat(c.strokeOpacity) || 1) < 0.05) return;
      const rb = C(g.getBoundingClientRect()); if (rb.w < 24 && rb.h < 24) return;
      let bb; try { bb = g.getBBox(); } catch (x) { return; }
      let kx = bb.width > 0 ? rb.w / bb.width : 0; let ky = bb.height > 0 ? rb.h / bb.height : 0;
      if (!kx) kx = ky; if (!ky) ky = kx; if (!kx) return;
      let len = 0; try { len = g.getTotalLength(); } catch (x) { return; }
      if (!(len > 0)) return;
      const n = Math.min(600, Math.ceil(len * kx / 6));
      for (let s = 0; s <= n; s++) {
        const pt = g.getPointAtLength(len * s / n);
        const cx = rb.x + (pt.x - bb.x) * kx; const cy = rb.y + (pt.y - bb.y) * ky;
        // every third sample: is the line drawn over the inside of a box that paints (a card) and does not hold it?
        if (s % 3 === 0) {
          const [vx, vy] = V(cx, cy);
          if (vx >= 0 && vy >= 0 && vx < innerWidth && vy < innerHeight) {
            const list = document.elementsFromPoint(vx, vy); const iG = list.indexOf(g);
            if (iG >= 0) {
              for (let j = iG + 1; j < list.length; j++) {
                const e = list[j];
                if (e === sec) break;
                if (e.contains(g) && !(e instanceof SVGElement) && painter(e)) break;   // the line sits on its own card: what lies below is hidden
                if (e.contains(g) || e instanceof SVGElement) continue;   // the line's own svg and wrappers; other drawings
                if (!painter(e)) continue;
                const eb = C(e.getBoundingClientRect());
                if (eb.w * eb.h >= 0.5 * 1920 * 1080) break;
                if (cx > eb.x + 6 && cx < eb.x + eb.w - 6 && cy > eb.y + 6 && cy < eb.y + eb.h - 6) {
                  const key = 'box|' + desc(g) + '#' + Array.prototype.indexOf.call(all, g) + '|' + Array.prototype.indexOf.call(all, e);
                  if (!seen.has(key)) { seen.add(key); out.overBox.push({ path: desc(g), box: desc(e), at: { x: cx, y: cy }, text: q2(txt(e)) }); }
                }
                break;
              }
            }
          }
        }
        const cell = grid.get(Math.floor(cx / G) + ',' + Math.floor(cy / G)); if (!cell) continue;
        for (const hw of cell) {
          if (cx < hw.b.x || cx > hw.b.x + hw.b.w || cy < hw.b.y || cy > hw.b.y + hw.b.h) continue;
          const key = desc(g) + '#' + Array.prototype.indexOf.call(all, g) + '|' + hw.ln.i;
          if (seen.has(key)) continue;
          const own = hw.ln._els[hw.j];
          const [vx, vy] = V(cx, cy);
          if (vx < 0 || vy < 0 || vx >= innerWidth || vy >= innerHeight) continue;
          const list = document.elementsFromPoint(vx, vy);
          const iG = list.indexOf(g); const iT = list.findIndex((e) => e === own || e.contains(own));
          if (iG < 0 || iT < 0) continue;
          seen.add(key);
          if (iG < iT) out.cross.push({ line: hw.ln.i, path: desc(g), over: true, at: { x: cx, y: cy } });
          else {
            // a card that holds the text (and not the line) hides the line under it
            const between = list.slice(iT, iG).some((e) => !e.contains(g) && painter(e));
            if (!between) out.cross.push({ line: hw.ln.i, path: desc(g), over: false, at: { x: cx, y: cy } });
          }
        }
      }
    });
  } finally { pe.remove(); }
  T.lines.forEach((l) => { delete l._els; });
  return out;
}

// a light picture of the step, for Back/Next and "nothing new": visible texts, rings, bubble, Hemy's place
function SIGNATURE() {
  const d = window.__deck.state; const s = d.slides[d.cur]; const sec = s && s.section;
  if (!sec) return { at: [d.cur, -1], items: [] };
  const sr = sec.getBoundingClientRect(); const z = sr.width / 1920 || 1;
  const R4 = (v) => Math.round(v / 4) * 4;
  const box = (r) => R4((r.left - sr.left) / z) + ',' + R4((r.top - sr.top) / z) + ' ' + R4(r.width / z) + 'x' + R4(r.height / z);
  const op = new Map();
  const eop = (e) => { if (!e || e.nodeType !== 1 || e === document.documentElement) return 1; if (op.has(e)) return op.get(e); const c = getComputedStyle(e); let v = c.display === 'none' ? 0 : parseFloat(c.opacity); if (v > 0) v *= eop(e.parentElement); op.set(e, v); return v; };
  const items = [];
  const tw = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT); const range = document.createRange();
  for (let t = tw.nextNode(); t; t = tw.nextNode()) {
    if (!t.nodeValue.trim()) continue; const p = t.parentElement;
    if (!p || p.closest('.g-layer') || getComputedStyle(p).visibility !== 'visible' || eop(p) < 0.05) continue;
    range.selectNodeContents(t); const r = range.getBoundingClientRect(); if (r.width < 1) continue;
    items.push('text "' + t.nodeValue.trim().replace(/\s+/g, ' ').slice(0, 50) + '" at ' + box(r) + (eop(p) < 0.6 ? ' (dimmed)' : ''));
  }
  const rh = document.querySelector('#stage > .g-rings');
  if (!(rh && rh.classList.contains('is-away'))) document.querySelectorAll('#stage > .g-rings > .g-ring').forEach((e) => items.push('ring at ' + box(e.getBoundingClientRect())));
  const lay = document.querySelector('#stage > .g-layer');
  const away = !lay || lay.classList.contains('is-away');
  const b = lay && lay.querySelector('.g-bubble');
  const bubble = b && !b.hidden && !away ? 'bubble "' + b.textContent.trim().slice(0, 60) + '" at ' + box(b.getBoundingClientRect()) : 'no bubble';
  const h = lay && lay.querySelector('.g-hemy');
  if (h && !away) items.push('Hemy at ' + box(h.getBoundingClientRect()));
  sec.querySelectorAll('svg, img, video').forEach((e) => { if (e.ownerSVGElement || e.closest('.g-layer') || eop(e) < 0.05 || getComputedStyle(e).visibility !== 'visible') return; const r = e.getBoundingClientRect(); if (r.width < 2) return; items.push('<' + e.tagName.toLowerCase() + ' ' + (e.getAttribute('class') || '').split(' ')[0] + '> at ' + box(r)); });
  return { at: [d.cur, s.gk == null ? d.step : s.gk], items, bubble };
}

function SETTLE_PROBE() {
  let busy = 0;
  try {
    document.getAnimations().forEach((a) => {
      if (a.playState !== 'running') return;
      let fin = false; try { fin = isFinite(a.effect.getComputedTiming().endTime); } catch (e) { fin = false; }
      if (fin) busy++;
    });
  } catch (e) { busy = 0; }
  const d = window.__deck && window.__deck.state; const s = d && d.slides[d.cur]; const sec = s && s.section;
  const rings = Array.prototype.map.call(document.querySelectorAll('#stage > .g-rings > .g-ring'), (e) => e.style.cssText).join(';');
  const b = document.querySelector('#stage > .g-layer .g-bubble');
  return busy + '|' + (d ? d.cur + ':' + (s && s.gk) : '') + '|' + rings + '|' + (b ? b.textContent.length + ':' + b.offsetHeight : '') + '|' + (sec ? sec.innerText.length + ':' + sec.querySelectorAll('.is-shown').length : '');
}

// ------------------------------------------------------------------------------------------------ checks (node side)
function checkStep(m, ctx) {
  // ctx: { mode, slide, step, guide: { at, ring, tourBubble }, mask, prevSig, sig, bf }
  const F = [];
  const add = (severity, kind, what, items, box) => F.push({ severity, kind, what, items: items || [], box: box ? R1(box) : null });
  const D = (...a) => add('defect', ...a); const N = (...a) => add('note', ...a);
  const print = ctx.mode === 'print';
  const L = m.layer; const away = !L || L.away;
  const allLines = m.lines; const lines = m.lines.filter((l) => !l.gone); const mask = ctx.mask;
  const own = (ln) => ln.focus;
  const lineName = (ln) => '"' + q(ln.t, 60) + '"' + (ln.src ? ' (source line)' : '');
  const hasDigit = (s) => /\d/.test(s);

  // ---------- text: spill, touch, cut, size, dim, breaks
  for (const ln of lines) {
    const ink = ln.ink;
    const c = ln.container;
    if (c && !ln.svg && !ln.rot) {
      const b = c.box; const s = c.sides; const bw = c.bw;
      const gaps = { l: ink.x - (b.x + (bw.l || 0)), r: (b.x + b.w - (bw.r || 0)) - (ink.x + ink.w), t: ink.y - (b.y + (bw.t || 0)), b: (b.y + b.h - (bw.b || 0)) - (ink.y + ink.h) };
      const out = Object.keys(gaps).filter((k) => s[k] && gaps[k] < -0.5);
      const near = Object.keys(gaps).filter((k) => s[k] && gaps[k] >= -0.5 && gaps[k] < 4);
      if (out.length) D('text', 'text spills out of its box ' + c.desc + ' (' + out.map((k) => k + ' ' + gaps[k].toFixed(1) + ' px').join(', ') + ')', [lineName(ln), ln.el], ink);
      else if (near.length) D('text', 'text touches the edge of its box ' + c.desc + ' (' + near.map((k) => ({ l: 'left', r: 'right', t: 'top', b: 'bottom' }[k]) + ' ' + gaps[k].toFixed(1) + ' px').join(', ') + ')', [lineName(ln), ln.el], ink);
    }
    for (const cl of ln.clips) {
      const iv = inter(cl.box, grow(ink, -0.5));
      if (!iv) {
        const bv = inter(cl.box, ln.blockBox);
        if (bv && !cl.canvas) D('text', 'a line of text is clipped away by ' + cl.desc + ' (its box is partly visible)', [lineName(ln), ln.el], ink);
        else if (cl.canvas) D('canvas', 'text lies outside the canvas', [lineName(ln)], ink);
        break;
      }
      if (!inside(cl.box, grow(ink, -0.5))) { D(cl.canvas ? 'canvas' : 'text', cl.canvas ? 'text is cut by the canvas edge' : 'text is cut by ' + cl.desc + ' (overflow hidden)', [lineName(ln), ln.el], ink); break; }
    }
    if (ln.fsMin < 15.5) D('size', 'text is ' + ln.fsMin.toFixed(1) + ' px on the canvas (floor 16)', [lineName(ln), ln.el], ink);
    else if (ln.fsMin < 19.5) N('size', 'text is ' + ln.fsMin.toFixed(1) + ' px on the canvas (under 20)', [lineName(ln), ln.el], ink);
    if (!print && ln.contrast != null) {
      if (own(ln) && ln.contrast < 3) D('dim', 'the step\'s own text is dimmed to contrast ' + ln.contrast.toFixed(2) + ':1', [lineName(ln), ln.el], ink);
      else if (ln.contrast < 1.6) N('dim', 'text dimmed to contrast ' + ln.contrast.toFixed(2) + ':1', [lineName(ln), ln.el], ink);
    }
    if (ln.nl >= 2 && ln.li === ln.nl - 1 && ln.words.length === 1 && !ln.words[0].frag && !ln.svg) {
      if (ln.fs >= 59.5 || ln.head) D('break', 'one word alone on the last line of a headline', [lineName(ln), ln.blockEl], ink);
      else if (ln.fs >= 29.5) N('break', 'one word alone on the last line', [lineName(ln), ln.blockEl], ink);
    }
  }
  for (const s of m.splits) D('break', 'a word is split across two lines: "' + s.parts[0] + '" / "' + s.parts[1] + '"', [s.el], s.box);

  // ---------- text over text
  const byPair = new Set();
  for (let a = 0; a < lines.length; a++) {
    for (let b = a + 1; b < lines.length; b++) {
      const A = lines[a]; const B = lines[b];
      if (!hit(A.ink, B.ink)) continue;
      const same = A.block === B.block;
      let worst = null;
      for (const wa of A.words) for (const wb of B.words) {
        const iv = inter(grow(wa.ink, -0.5), grow(wb.ink, -0.5));
        if (!iv) continue;
        const minH = Math.min(wa.ink.h, wb.ink.h);
        if (iv.w < 2 || iv.h < 2) continue;
        if (same && iv.h < 0.2 * minH) continue;
        if (!worst || iv.w * iv.h > worst.w * worst.h) worst = iv;
      }
      if (worst) { const k = a + ':' + b; if (!byPair.has(k)) { byPair.add(k); D('overlap', 'two text lines overlap (' + Math.round(worst.w) + ' x ' + Math.round(worst.h) + ' px)', [lineName(A), lineName(B)], worst); } }
    }
  }
  // ---------- svg lines and text; text under something
  for (const x of m.cross) {
    const ln = allLines[x.line];
    if (x.over) D('line', 'a line (' + x.path + ') is drawn over text', [lineName(ln)], { x: x.at.x - 3, y: x.at.y - 3, w: 6, h: 6 });
    else N('line', 'a line (' + x.path + ') runs under text with nothing between', [lineName(ln)], { x: x.at.x - 3, y: x.at.y - 3, w: 6, h: 6 });
  }
  for (const x of (m.overBox || [])) D('line', 'a line (' + x.path + ') is drawn over a box (' + x.box + ')', [x.text ? '"' + x.text + '"' : ''], { x: x.at.x - 3, y: x.at.y - 3, w: 6, h: 6 });
  for (const u of m.under) { const ln = allLines[u.line]; D('hidden', 'text is hidden under ' + u.by, [lineName(ln), 'word "' + q(u.word, 24) + '"'], { x: u.at.x - 4, y: u.at.y - 4, w: 8, h: 8 }); }
  for (const e of m.shownInvisible) D(print ? 'print' : 'hidden', print ? 'part of a build is still invisible in the print view' : 'an element marked as shown is still at opacity ' + e.op, [e.desc, e.text ? '"' + e.text + '"' : ''], e.box);

  // ---------- canvas, margin, the source line
  const src = lines.filter((l) => l.src);
  const body = lines.filter((l) => !l.chrome);
  for (const ln of lines) {
    const k = ln.ink;
    if (k.x < -0.5 || k.y < -0.5 || k.x + k.w > W + 0.5 || k.y + k.h > H + 0.5) continue;   // reported above (clips)
    const e = Math.min(k.x, k.y, W - k.x - k.w, H - k.y - k.h);
    if (e < 6) D('canvas', 'text ' + e.toFixed(1) + ' px from the canvas edge', [lineName(ln)], k);
  }
  for (const ln of body) {
    const k = ln.ink; const over = [];
    if (k.x < 72 - 3) over.push('left ' + (72 - k.x).toFixed(0) + ' px');
    if (k.x + k.w > W - 72 + 3) over.push('right ' + (k.x + k.w - (W - 72)).toFixed(0) + ' px');
    if (k.y < 72 - 3) over.push('top ' + (72 - k.y).toFixed(0) + ' px');
    if (k.y + k.h > H - 72 + 3) over.push('bottom ' + (k.y + k.h - (H - 72)).toFixed(0) + ' px');
    if (over.length) D('canvas', 'text crosses the 72 px margin (' + over.join(', ') + ')', [lineName(ln), ln.el], k);
  }
  for (const p of m.painted) {
    if (p.chrome || p.bleed) continue;
    const b = p.box;
    if (b.x < -0.5 || b.y < -0.5 || b.x + b.w > W + 0.5 || b.y + b.h > H + 0.5) { D('canvas', 'an element leaves the canvas', [p.desc, p.text ? '"' + p.text + '"' : ''], b); continue; }
    const e = Math.min(b.x, b.y, W - b.x - b.w, H - b.y - b.h);
    if (e < 6) { D('canvas', 'an element is ' + e.toFixed(1) + ' px from the canvas edge', [p.desc], b); continue; }
    const over = [];
    if (b.x < 72 - 4) over.push('left ' + (72 - b.x).toFixed(0) + ' px');
    if (b.x + b.w > W - 72 + 4) over.push('right ' + (b.x + b.w - (W - 72)).toFixed(0) + ' px');
    if (b.y < 72 - 4) over.push('top ' + (72 - b.y).toFixed(0) + ' px');
    if (b.y + b.h > H - 72 + 4) over.push('bottom ' + (b.y + b.h - (H - 72)).toFixed(0) + ' px');
    if (over.length) N('canvas', 'a box crosses the 72 px margin (' + over.join(', ') + ')', [p.desc, p.text ? '"' + p.text + '"' : ''], b);
  }
  if (src.length) {
    const sb = src.map((l) => l.ink);
    for (const ln of body) for (const s of sb) if (hit(grow(s, 2), ln.ink)) { D('canvas', 'slide text over the source line', [lineName(ln)], inter(grow(s, 2), ln.ink)); break; }
    for (const p of m.painted) {
      if (p.chrome || p.bleed) continue;
      for (const s of sb) if (hit(grow(s, 2), p.box) && !inside(p.box, grow(s, 4))) { D('canvas', 'an element is over the source line', [p.desc, p.text ? '"' + p.text + '"' : ''], inter(grow(s, 2), p.box)); break; }
    }
    for (const mk of m.marks) { if (mk.chrome) continue; for (const s of sb) if (hit(grow(s, 2), mk.box)) { D('canvas', 'a mark is over the source line', [mk.desc], mk.box); break; } }
  }
  if (!m.source && body.some((l) => hasDigit(l.t) && !l.svg)) N('source', 'the slide shows numbers and has no source line', []);

  // ---------- alignment
  for (const g of m.groups) {
    if (g.rot) continue;   // a turned card: its parts are not on the canvas grid
    const bs = g.boxes; const n = bs.length;
    const spread = (f) => { const v = bs.map(f); return Math.max.apply(null, v) - Math.min.apply(null, v); };
    const rowBand = Math.max.apply(null, bs.map((b) => b.y)) < Math.min.apply(null, bs.map((b) => b.y + b.h));
    const colBand = Math.max.apply(null, bs.map((b) => b.x)) < Math.min.apply(null, bs.map((b) => b.x + b.w));
    if (rowBand && !colBand) {
      const s = [...bs].sort((a, b) => a.x - b.x);
      if (s.some((b, i) => i && b.x < s[i - 1].x + s[i - 1].w - 1)) continue;
      const al = Math.min(spread((b) => b.y), spread((b) => b.y + b.h / 2), spread((b) => b.y + b.h));
      if (al > 2) D('align', 'a row of ' + n + ' ' + g.key + ' is not aligned (tops, centres and bottoms differ by ' + al.toFixed(1) + ' px or more)', [g.parent], unionAll(bs));
      const eq = spread((b) => b.w) <= 0.06 * Math.max.apply(null, bs.map((b) => b.w));
      const gaps = s.slice(1).map((b, i) => b.x - (s[i].x + s[i].w));
      const gs = Math.max.apply(null, gaps) - Math.min.apply(null, gaps);
      if (eq && gs > 4 && !g.abs) D('align', 'unequal gaps in a row of ' + n + ' equal ' + g.key + ' (' + gaps.map((v) => v.toFixed(0)).join(', ') + ' px)', [g.parent], unionAll(bs));
    } else if (colBand && !rowBand) {
      const s = [...bs].sort((a, b) => a.y - b.y);
      if (s.some((b, i) => i && b.y < s[i - 1].y + s[i - 1].h - 1)) continue;
      const al = Math.min(spread((b) => b.x), spread((b) => b.x + b.w / 2), spread((b) => b.x + b.w));
      if (al > 2) D('align', 'a column of ' + n + ' ' + g.key + ' is not aligned (lefts, centres and rights differ by ' + al.toFixed(1) + ' px or more)', [g.parent], unionAll(bs));
      const eq = spread((b) => b.h) <= 0.06 * Math.max.apply(null, bs.map((b) => b.h));
      const gaps = s.slice(1).map((b, i) => b.y - (s[i].y + s[i].h));
      const gs = Math.max.apply(null, gaps) - Math.min.apply(null, gaps);
      if (eq && gs > 4 && !g.abs) D('align', 'unequal gaps in a column of ' + n + ' equal ' + g.key + ' (' + gaps.map((v) => v.toFixed(0)).join(', ') + ' px)', [g.parent], unionAll(bs));
    }
  }

  // ---------- the guide layer: bubble, tail, Hemy (present, tour, print)
  if (L && !away) {
    const bub = L.bubble;
    const hemyBox = (mask && mask.hemyBox) || (L.hemy && grow(L.hemy, -30));
    if (bub) {
      const bb = bub.tail ? unionAll([bub.box, bub.tail]) : bub.box;
      if (bb.x < 0 || bb.y < 0 || bb.x + bb.w > W || bb.y + bb.h > H) D('bubble', 'the bubble leaves the canvas', ['"' + bub.text + '"'], bb);
      else if (Math.min(bb.x, bb.y, W - bb.x - bb.w, H - bb.y - bb.h) < 6) D('bubble', 'the bubble is under 6 px from the canvas edge', ['"' + bub.text + '"'], bb);
      for (const ln of bub.lines) {
        const g = { l: ln.ink.x - bub.box.x, r: bub.box.x + bub.box.w - ln.ink.x - ln.ink.w, t: ln.ink.y - bub.box.y, b: bub.box.y + bub.box.h - ln.ink.y - ln.ink.h };
        const lo = Math.min(g.l, g.r, g.t, g.b);
        if (lo < -0.5) D('bubble', 'bubble text spills out of the bubble', [lineName(ln)], ln.ink);
        else if (lo < 4) D('bubble', 'bubble text is ' + lo.toFixed(1) + ' px from the bubble edge', [lineName(ln)], ln.ink);
        if (ln.nl >= 2 && ln.li === ln.nl - 1 && ln.words.length === 1 && !ln.words[0].frag) {
          if (ctx.mode === 'tour') N('break', 'one word alone on the last line of the bubble', [lineName(ln)], ln.ink);
          else D('break', 'one word alone on the last line of the bubble', [lineName(ln)], ln.ink);
        }
        if (ln.fsMin < 19.5) D('size', 'bubble text is ' + ln.fsMin.toFixed(1) + ' px', [lineName(ln)], ln.ink);
      }
      for (const s of bub.splits) D('break', 'a word in the bubble is split across two lines: "' + s.parts[0] + '" / "' + s.parts[1] + '"', [], s.box);
      // the tail points at Hemy
      if (bub.tail && hemyBox) {
        const t = bub.tail; const side = bub.side;
        const tip = side === 'right' ? { x: t.x + t.w, y: t.y + t.h / 2 } : side === 'left' ? { x: t.x, y: t.y + t.h / 2 } : side === 'down' ? { x: t.x + t.w / 2, y: t.y + t.h } : { x: t.x + t.w / 2, y: t.y };
        const hc = { x: hemyBox.x + hemyBox.w / 2, y: hemyBox.y + hemyBox.h / 2 };
        const dist = apart({ x: tip.x, y: tip.y, w: 0.1, h: 0.1 }, hemyBox);
        const dirOk = side === 'right' ? hc.x > tip.x && tip.y > hemyBox.y - 80 && tip.y < hemyBox.y + hemyBox.h + 80
          : side === 'left' ? hc.x < tip.x && tip.y > hemyBox.y - 80 && tip.y < hemyBox.y + hemyBox.h + 80
            : side === 'down' ? hc.y > tip.y && tip.x > hemyBox.x - 80 && tip.x < hemyBox.x + hemyBox.w + 80
              : hc.y < tip.y && tip.x > hemyBox.x - 80 && tip.x < hemyBox.x + hemyBox.w + 80;
        if (!dirOk || dist > 170) D('bubble', 'the bubble\'s tail (' + side + ') does not point at Hemy (tip ' + Math.round(tip.x) + ',' + Math.round(tip.y) + ', Hemy ' + Math.round(dist) + ' px away)', [], { x: tip.x - 5, y: tip.y - 5, w: 10, h: 10 });
      }
    }
    if (hemyBox && (hemyBox.x < 0 || hemyBox.y < 0 || hemyBox.x + hemyBox.w > W || hemyBox.y + hemyBox.h > H)) D('bubble', 'Hemy leaves the canvas', [], hemyBox);
    if (mask && !mask.hemyBox && L.hemy) N('bubble', 'Hemy is not drawn (the rig did not load?)', [], L.hemy);
    // the layer over the slide's text, marks and the step's part
    if (mask) {
      const who = (c) => (c.bubble >= c.hemy ? 'the bubble' : 'Hemy');
      const heads = lines.filter((l) => l.head && !l.chrome);
      const headBottom = Math.max(heads.length ? Math.max(...heads.map((l) => l.ink.y + l.ink.h)) : 0, m.headBox ? m.headBox.y + m.headBox.h : 0);
      for (const ln of lines) {
        let c = { bubble: 0, hemy: 0 };
        for (const wd of ln.words) { const k = mask.count(grow(wd.ink, -1)); c.bubble += k.bubble; c.hemy += k.hemy; }
        const n = c.bubble + c.hemy;
        if (n < 8) continue;
        const what = who(c) + ' covers ' + (ln.src ? 'the source line' : hasDigit(ln.t) ? 'a number' : 'text') + ' (' + n + ' px)';
        if (ctx.mode === 'tour' && ctx.guide.tourBubble && c.bubble >= c.hemy && (ln.fs >= 59.5 || ln.head || (headBottom && ln.ink.y + ln.ink.h <= headBottom + 2))) N('cover', 'the tour bubble (tourBubble) runs over the headline area, as the slide asks (' + n + ' px)', [lineName(ln)], ln.ink);
        else D('cover', what, [lineName(ln)], ln.ink);
      }
      for (const mk of m.marks) { const c = mask.count(grow(mk.box, -1)); const n = c.bubble + c.hemy; if (n >= 8) D('cover', who(c) + ' covers a mark ' + mk.desc + ' (' + n + ' px)', [mk.desc], mk.box); }
      if (!print) for (const f of m.focus) { if (!f.shown || f.box.w < 2) continue; const c = mask.count(f.box); const n = c.bubble + c.hemy; if (n >= 30) D('cover', who(c) + ' covers the part the step is about (' + n + ' px)', [f.desc, f.text ? '"' + q(f.text, 40) + '"' : ''], f.box); }
    }
  }

  // ---------- rings and pointing (present, tour)
  if (!print && !away && !m.ringsAway) {
    const rings = m.rings.filter((r) => r.op > 0.05 && r.box.w > 2);
    const RL = (i) => 'ring ' + i + (rings[i].how && rings[i].how !== 'overlay' ? ' (' + rings[i].how + ')' : '');
    const texts = lines.flatMap((ln) => ln.words.map((wd) => ({ ink: wd.ink, ln, t: wd.t })));
    const marks = m.marks;
    rings.forEach((rg, a) => {
      const r = rg.box; const hole = grow(r, -rg.bw);
      for (let b = a + 1; b < rings.length; b++) { const d = apart(r, rings[b].box); if (d < 4) D('ring', d === 0 && hit(r, rings[b].box) ? 'two rings cross' : 'two rings touch (' + d.toFixed(1) + ' px apart)', [RL(a), RL(b)], unionAll([r, rings[b].box])); }
      const crossed = new Set(); const touched = new Set(); const enclosed = new Set();
      // this ring's own parts: the pointed-at parts it encloses; text inside one of their boxes is its own text
      const mine = m.focus.filter((f) => f.shown && f.box.w > 2 && f.box.h > 2 && (() => { const iv = inter(grow(r, 1), f.box); return iv && iv.w * iv.h >= 0.5 * f.box.w * f.box.h; })());
      for (const x of texts) {
        const k = grow(x.ink, -0.5);
        if (!hit(grow(r, 2), k)) continue;
        const inHole = inside(hole, k);
        const deep = inside(grow(hole, -2), k);
        const foreign = !mine.some((f) => inside(grow(f.box, 1), k));
        if (!inHole) (foreign ? crossed : touched).add(x.ln.i + '|' + (foreign ? 'f' : 'o'));
        else if (!deep) touched.add(x.ln.i + '|' + (foreign ? 'f' : 'o'));
        else if (foreign && !m.focus.some((f) => f.shown && inside(grow(f.box, 1), k))) enclosed.add(x.ln.i);
      }
      crossed.forEach((k) => { const ln = allLines[+k.split('|')[0]]; D('ring', 'the ring crosses text that is not its part' + (ln.focus ? ' (another pointed-at part)' : ''), [RL(a), lineName(ln)], ln.ink); });
      touched.forEach((k) => { const [i, f] = k.split('|'); const ln = allLines[+i]; D('ring', f === 'o' ? 'the ring touches or crosses its own part\'s text (under 2 px)' : 'the ring touches text that is not its part (under 2 px)', [RL(a), lineName(ln)], ln.ink); });
      enclosed.forEach((i) => { const ln = allLines[i]; D('ring', 'the ring encloses text that is not part of what the step points at', [RL(a), lineName(ln)], ln.ink); });
      for (const mk of marks) {
        if (mine.some((f) => inside(grow(f.box, 1), mk.box))) continue;
        const k = grow(mk.box, -0.5);
        if (!hit(grow(r, 2), k)) continue;
        if (!inside(grow(hole, -2), k)) D('ring', 'the ring crosses or touches a mark ' + mk.desc, [RL(a), mk.desc], mk.box);
        else N('ring', 'the ring encloses a mark that is not part of the step\'s target ' + mk.desc, [RL(a)], mk.box);
      }
      if (r.x < 0 || r.y < 0 || r.x + r.w > W || r.y + r.h > H) D('ring', 'the ring leaves the canvas', [RL(a)], r);
      else if (Math.min(r.x, r.y, W - r.x - r.w, H - r.y - r.h) < 2) D('ring', 'the ring touches the canvas edge', [RL(a)], r);
      if (ctx.mask) {
        const c1 = ctx.mask.count(r); const c2 = ctx.mask.count(hole);
        const cb = c1.bubble - c2.bubble; const ch = c1.hemy - c2.hemy;
        if (cb >= 15) D('ring', 'the ring lies under the bubble (' + cb + ' px of it)', [RL(a)], r);
        if (ch >= 15) D('ring', 'the ring lies under Hemy (' + ch + ' px of it)', [RL(a)], r);
      }
      const enc = m.focus.filter((f) => f.shown && !f.svg && f.box.w > 2 && f.box.h > 2).some((f) => { const iv = inter(grow(r, 1), f.box); return iv && iv.w * iv.h >= 0.5 * f.box.w * f.box.h; });
      if (!enc) D('ring', 'the ring surrounds no part the step points at', [RL(a)], r);
    });
    // parts without a ring, selectors without a part
    const want = ctx.guide.ring;
    const html = m.focus.filter((f) => f.shown && !f.svg && f.box.w > 2 && f.box.h > 2);
    for (const f of html) {
      const ok = rings.some((rg) => { const iv = inter(grow(rg.box, 6), f.box); return iv && iv.w * iv.h >= 0.5 * f.box.w * f.box.h; });
      if (!ok) { if (want === false || want === 'none') N('ring', 'the part has no ring (the step asks for none)', [f.desc]); else D('ring', 'a part the step points at has no ring', [f.desc, f.text ? '"' + q(f.text, 40) + '"' : ''], f.box); }
    }
    if (ctx.guide.at) {
      for (const p of m.atParts) {
        if (p.bad) D('ring', 'the step\'s selector does not parse', [p.sel]);
        else if (!p.n) D('ring', 'a selector of the step\'s "at" finds nothing on the slide', [p.sel]);
        else if (!p.shown) D('ring', 'the step points at a part that is not visible', [p.sel]);
      }
      for (const f of m.focus) if (!f.matches) D('state', 'a part is still marked (.g-focus) though the step does not name it', [f.desc], f.box);
      // Hemy looks toward the part
      const parts = m.focus.filter((f) => f.shown && f.box.w > 1);
      const hb = (ctx.mask && ctx.mask.hemyBox) || (L && L.hemy);
      if (parts.length && L && L.gaze && hb && L.rig) {
        const u = unionAll(parts.map((f) => f.box));
        const hc = { x: hb.x + hb.w / 2, y: hb.y + hb.h * 0.45 };
        const tv = { x: u.x + u.w / 2 - hc.x, y: u.y + u.h / 2 - hc.y }; const tl = Math.hypot(tv.x, tv.y);
        const gl = Math.hypot(L.gaze.x, L.gaze.y);
        if (tl > 60) {
          if (gl < 1.5) D('point', 'Hemy does not look toward the part (his eyes are centred)', [], u);
          else { const cos = (tv.x * L.gaze.x + tv.y * L.gaze.y) / (tl * gl); const ang = Math.acos(Math.max(-1, Math.min(1, cos))) * 180 / Math.PI; if (ang > 60) D('point', 'Hemy looks ' + Math.round(ang) + ' degrees away from the part', [], u); }
        }
      }
    }
    if (ctx.prevAt && m.highlights.length) {
      for (const hl of m.highlights) if (!hl.matches && hl.prevMatched) N('state', 'still highlighted (' + hl.cls + ') from the step before', [hl.desc], hl.box);
    }
  }
  // ---------- tour bar
  if (ctx.mode === 'tour' && m.screen && m.screen.stage) {
    const st = m.screen.stage;
    if (m.screen.bar && hit(m.screen.bar, st)) D('tour', 'the tour bar lies over the slide', [], inter(m.screen.bar, st));
    if (m.screen.note && hit(m.screen.note, st)) D('tour', 'the voice note lies over the slide', [], inter(m.screen.note, st));
    if (st.x < -0.5 || st.y < -0.5 || st.x + st.w > m.screen.w + 0.5 || st.y + st.h > m.screen.h + 0.5) D('tour', 'the slide is not fully on screen', [], st);
  }
  return groupNotes(F);
}

// notes of one kind and wording on one step become one note with a count (defects stay one by one)
function groupNotes(F) {
  const out = []; const by = new Map();
  for (const f of F) {
    if (f.severity !== 'note') { out.push(f); continue; }
    const key = f.kind + '|' + f.what.replace(/[\d.:]+/g, '#');
    const g = by.get(key);
    if (!g) { const c = Object.assign({}, f, { count: 1 }); by.set(key, c); out.push(c); }
    else { g.count++; if (g.items.length < 6 && f.items[0]) g.items.push(f.items[0]); if (g.box && f.box) g.box = R1(unionAll([g.box, f.box])); }
  }
  out.forEach((f) => { if (f.count > 1) f.what += ' (' + f.count + ' times)'; });
  return out;
}

function unionAll(bs) { const x = Math.min(...bs.map((b) => b.x)); const y = Math.min(...bs.map((b) => b.y)); return { x, y, w: Math.max(...bs.map((b) => b.x + b.w)) - x, h: Math.max(...bs.map((b) => b.y + b.h)) - y }; }

// ------------------------------------------------------------------------------------------------ the run
async function main() {
  const A = parseArgs(process.argv.slice(2));
  try { os.setPriority(0, 10); } catch (e) { /* not allowed: run under nice yourself */ }
  fs.mkdirSync(A.out, { recursive: true });
  const require = createRequire(process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
  let chromium;
  try { ({ chromium } = require('playwright')); } catch (e) { console.error('Playwright not found (set PLAYWRIGHT_DIR to its node_modules folder): ' + e.message); process.exit(2); }
  for (let i = 0; memAvailableMB() < 3000; i++) {
    if (i >= 12) { console.error('less than 3000 MB of memory available for 3 minutes: not starting a browser'); process.exit(2); }
    console.error('waiting for memory (' + memAvailableMB() + ' MB available, want 3000)');
    await sleep(15000);
  }
  const browser = await chromium.launch(A.chromium ? { executablePath: A.chromium } : {});
  const startedAt = new Date();
  const result = { meta: { startedAt: startedAt.toString(), base: A.base, modes: A.modes, slides: A.slides, motion: A.motion, short: A.short, backforward: A.backforward, limits: LIMITS }, pageErrors: [], steps: [] };
  const lastStage = {};   // slide -> visible texts of the stage's last step (for the print comparison)
  let failed = false;
  try {
    for (const mode of A.modes) {
      const ok = mode === 'print' ? await runPrint(browser, A, result, lastStage) : await runSteps(browser, A, mode, result, lastStage);
      if (!ok) failed = true;
    }
  } finally { await browser.close(); }
  result.meta.endedAt = new Date().toString();
  fs.writeFileSync(path.join(A.out, 'report.json'), JSON.stringify(result, null, 1));
  printTable(result, A);
  const defects = result.steps.reduce((n, s) => n + s.findings.filter((f) => f.severity === 'defect').length, 0);
  console.log('\nreport: ' + path.join(A.out, 'report.json'));
  process.exit(failed ? 2 : defects ? 1 : 0);
}

async function openDeck(browser, A, mode, extra) {
  const ctx = await browser.newContext({ viewport: { width: 1920, height: mode === 'tour' ? 1144 : 1080 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on('console', (msg) => { if (msg.type() === 'error') errs.push(msg.text().slice(0, 300)); });
  page.on('pageerror', (e) => errs.push('pageerror: ' + String(e.message).slice(0, 300)));
  const qs = [mode === 'tour' ? 'tour=1' : '', mode === 'print' ? 'print=1' : '', A.motion || mode === 'print' ? '' : 'motion=0', A.short && mode !== 'print' ? 'short=1' : '', extra || ''].filter(Boolean).join('&');
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      await page.goto(A.base + (qs ? '?' + qs : ''), { waitUntil: 'load', timeout: 30000 });
      await page.waitForFunction(() => document.documentElement.dataset.deckReady === '1' || document.documentElement.dataset.deckReady === 'error', null, { timeout: 30000 });
      const r = await page.evaluate(() => document.documentElement.dataset.deckReady);
      if (r === '1') {
        if (A.inject) { await page.addStyleTag({ content: A.inject }); await page.waitForTimeout(300); }
        await page.mouse.move(0, 0); return { ctx, page, errs };
      }
      console.error('the deck reports a load error (attempt ' + (attempt + 1) + '): ' + errs.slice(-2).join(' | '));
    } catch (e) { console.error('the deck did not load (attempt ' + (attempt + 1) + '): ' + e.message.split('\n')[0] + (errs.length ? ' | ' + errs.slice(-2).join(' | ') : '')); }
    await sleep(15000);
  }
  await ctx.close();
  return null;
}

async function settle(page, A) {
  await page.waitForTimeout(A.motion ? 2200 : 450);   // motion: slide 3 opens its live view 1.6 s after its last step
  const t0 = Date.now(); let last = null; let same = 0;
  while (Date.now() - t0 < (A.motion ? 6000 : 4000)) {
    let s;
    try { s = await page.evaluate(SETTLE_PROBE); } catch (e) { s = String(Math.random()); }
    if (s === last && s.startsWith('0|')) { if (++same >= 2) return; } else same = 0;
    last = s;
    await page.waitForTimeout(130);
  }
}

async function shots(page, region) {
  const clip = { x: region.x, y: region.y, width: 1920, height: 1080 };
  const a = await page.screenshot({ clip });
  await page.evaluate((print) => { document.querySelectorAll(print ? '.g-layer.is-print' : '#stage > .g-layer').forEach((e) => { e.dataset.glcVis = e.style.visibility; e.style.visibility = 'hidden'; }); }, region.print);
  let b;
  try { b = await page.screenshot({ clip }); } finally {
    await page.evaluate((print) => { document.querySelectorAll(print ? '.g-layer.is-print' : '#stage > .g-layer').forEach((e) => { e.style.visibility = e.dataset.glcVis || ''; delete e.dataset.glcVis; }); }, region.print);
  }
  return { a, b };
}

function maskFor(m, s) {
  const L = m.layer;
  if (!L || L.away) return null;
  const zones = { bubble: [], hemy: [] };
  if (L.bubble) { zones.bubble.push(L.bubble.box); if (L.bubble.tail) zones.bubble.push(L.bubble.tail); }
  if (L.hemy) zones.hemy.push(grow(L.hemy, 4));
  if (!zones.bubble.length && !zones.hemy.length) return null;
  const A = decodePNG(s.a); const B = decodePNG(s.b);
  if (A.w !== 1920 || A.h !== 1080 || B.w !== A.w || B.h !== A.h) return null;
  return layerMask(A, B, zones);
}

async function guideInfo(page) {
  return page.evaluate(() => {
    const d = window.__deck.state; const s = d.slides[d.cur]; const g = (s.impl.guide || [])[s.gk] || {};
    const ring = g.ring === undefined ? null : g.ring;
    return { cur: d.cur, gk: s.gk == null ? d.step : s.gk, key: s.key, steps: (s.impl.guide || [null]).length, at: typeof g.at === 'string' ? g.at : null, ring, tourBubble: !!(g.tourBubble || s.impl.tourBubble), short: g.short };
  });
}

async function runSteps(browser, A, mode, result, lastStage) {
  const o = await openDeck(browser, A, mode);
  if (!o) { result.steps.push({ mode, slide: 0, step: 0, findings: [{ severity: 'defect', kind: 'state', what: 'the deck did not load', items: [], box: null }] }); return false; }
  const { page, errs } = o;
  const n = await page.evaluate(() => window.__deck.state.slides.length);
  console.log('\n' + mode + ': ' + n + ' slides');
  let errSeen = 0;
  for (let i = 0; i < n; i++) {
    if (A.slides && !A.slides.includes(i + 1)) continue;
    let cur = await page.evaluate(() => window.__deck.state.cur);
    if (cur !== i) { await page.evaluate((i) => window.__deck.show(i, 0), i); await settle(page, A); }
    else {
      const gk = (await guideInfo(page)).gk;
      if (gk !== 0) { await page.evaluate(() => window.__deck.remount()); await settle(page, A); }
    }
    let prevSig = null; let prevAt = null; let prevHL = [];
    const seenSteps = new Set();
    for (let guard = 0; guard < 40; guard++) {
      const g = await guideInfo(page);
      if (g.cur !== i || seenSteps.has(g.gk)) break;
      seenSteps.add(g.gk);
      const k = g.gk;
      const t0 = Date.now();
      const sig = await page.evaluate(SIGNATURE);
      const m = await page.evaluate(MEASURE, { print: false, at: g.at, ring: g.ring });
      const findings = [];
      if (m.err) findings.push({ severity: 'defect', kind: 'state', what: 'could not measure: ' + m.err, items: [], box: null });
      let mask = null;
      if (!m.err) {
        const s = await shots(page, { x: 0, y: 0, print: false });
        if (A.shots) fs.writeFileSync(path.join(A.out, mode + '-s' + String(i + 1).padStart(2, '0') + '-k' + k + '.png'), s.a);
        if (A.dump) fs.writeFileSync(path.join(A.out, 'raw-' + mode + '-s' + String(i + 1).padStart(2, '0') + '-k' + k + '.json'), JSON.stringify(m));
        try { mask = maskFor(m, s); } catch (e) { findings.push({ severity: 'note', kind: 'state', what: 'screenshot not readable: ' + e.message, items: [], box: null }); }
        m.highlights.forEach((hl) => { hl.prevMatched = prevHL.includes(hl.desc); });
        findings.push(...checkStep(m, { mode, slide: i + 1, step: k, guide: g, mask, prevAt }));
      }
      // state: nothing new against the step before
      if (prevSig) {
        const a = new Set(prevSig.items); const b = new Set(sig.items);
        const sameItems = a.size === b.size && [...a].every((x) => b.has(x));
        if (sameItems && prevSig.bubble === sig.bubble) findings.push({ severity: 'defect', kind: 'state', what: 'the step shows nothing new (same texts, rings and bubble as the step before)', items: [], box: null });
        else if (sameItems) findings.push({ severity: 'note', kind: 'state', what: 'the step changes only the bubble line', items: [], box: null });
      }
      // state: Back, then Next again
      if (A.backforward) {
        await page.keyboard.press('ArrowLeft'); await settle(page, A);
        const back = await page.evaluate(SIGNATURE);
        const moved = back.at[0] !== i || back.at[1] !== k;
        const changed = moved || back.bubble !== sig.bubble || back.items.join('\n') !== sig.items.join('\n');
        if (!changed) { /* Back did nothing here (the first slide's first step) */ }
        else {
          if (moved) { await page.keyboard.press('ArrowRight'); await settle(page, A); }
          const again = await page.evaluate(SIGNATURE);
          if (again.at[0] !== i || again.at[1] !== k || !moved) {
            findings.push({ severity: 'note', kind: 'state', what: moved ? 'Back then Next does not return to this step (now at slide ' + (again.at[0] + 1) + ' step ' + again.at[1] + ')' : 'Back is taken by the slide itself here (the picture changed, the step did not)', items: [], box: null });
            await page.evaluate((i) => { if (window.__deck.state.cur !== i) window.__deck.show(i, 0); else window.__deck.remount(); }, i);
            await settle(page, A);
            for (let j = 0; j < 40; j++) { const gg = await guideInfo(page); if (gg.cur !== i || gg.gk >= k) break; await page.keyboard.press('ArrowRight'); await settle(page, A); }
          } else {
            const a = new Set(sig.items); const b = new Set(again.items);
            const lost = [...a].filter((x) => !b.has(x)); const extra = [...b].filter((x) => !a.has(x));
            if (sig.bubble !== again.bubble) lost.push(sig.bubble), extra.push(again.bubble);
            if (lost.length || extra.length) findings.push({ severity: 'defect', kind: 'state', what: 'Back then Next gives a different picture than the first arrival (' + lost.length + ' gone, ' + extra.length + ' new)', items: lost.slice(0, 4).map((x) => '- ' + x).concat(extra.slice(0, 4).map((x) => '+ ' + x)), box: null });
          }
        }
      }
      if (errs.length > errSeen) { errs.slice(errSeen).forEach((e) => { result.pageErrors.push({ mode, slide: i + 1, step: k, error: e }); findings.push({ severity: 'defect', kind: 'state', what: 'page error: ' + q(e, 160), items: [], box: null }); }); errSeen = errs.length; }
      result.steps.push({ mode, slide: i + 1, key: g.key, step: k, ms: Date.now() - t0, rings: m.rings ? m.rings.length : 0, away: !!(m.layer && m.layer.away), bubble: m.layer && m.layer.bubble ? m.layer.bubble.full : null, findings });
      const dn = findings.filter((f) => f.severity === 'defect').length; const nn = findings.length - dn;
      process.stdout.write('  ' + mode.padEnd(7) + ' s' + String(i + 1).padStart(2) + ' k' + k + '  defects ' + String(dn).padStart(2) + '  notes ' + String(nn).padStart(2) + '\n');
      if (!(m.layer && m.layer.away) && (mode === 'present' || !lastStage[i + 1] || lastStage[i + 1].mode !== 'present')) lastStage[i + 1] = { mode, step: k, texts: (m.lines || []).filter((l) => !l.chrome).map((l) => l.t) };
      prevSig = sig; prevAt = g.at; prevHL = (m.highlights || []).filter((h) => h.matches).map((h) => h.desc);
      // next step
      await page.keyboard.press('ArrowRight');
      await settle(page, A);
      const after = await guideInfo(page);
      if (after.cur !== i) break;
      if (after.gk === k) { // the slide took Next itself (slide 3's live demo view): its own steps are not stepped
        break;
      }
    }
  }
  await o.ctx.close();
  return true;
}

async function runPrint(browser, A, result, lastStage) {
  const o = await openDeck(browser, A, 'print', A.slides ? 'only=' + A.slides.join(',') : '');
  if (!o) { result.steps.push({ mode: 'print', slide: 0, step: 0, findings: [{ severity: 'defect', kind: 'print', what: 'the print view did not load', items: [], box: null }] }); return false; }
  const { page, errs } = o;
  await page.waitForTimeout(800);
  const secs = await page.evaluate(() => Array.prototype.map.call(document.querySelectorAll('#stage > .slide'), (s) => ({ stem: s.dataset.slide, key: s.dataset.key })));
  console.log('\nprint: ' + secs.length + ' pages');
  for (let j = 0; j < secs.length; j++) {
    const n = parseInt(secs[j].stem, 10) || j + 1;
    const top = await page.evaluate((j) => { const s = document.querySelectorAll('#stage > .slide')[j]; s.scrollIntoView({ block: 'start' }); return s.getBoundingClientRect().top; }, j);
    await page.waitForTimeout(150);
    const m = await page.evaluate(MEASURE, { print: true, secIndex: j });
    const findings = [];
    if (m.err) findings.push({ severity: 'defect', kind: 'print', what: 'could not measure: ' + m.err, items: [], box: null });
    else {
      const s = await shots(page, { x: m.origin.x, y: m.origin.y, print: true });
      if (A.shots) fs.writeFileSync(path.join(A.out, 'print-s' + String(n).padStart(2, '0') + '.png'), s.a);
      if (A.dump) fs.writeFileSync(path.join(A.out, 'raw-print-s' + String(n).padStart(2, '0') + '.json'), JSON.stringify(m));
      let mask = null;
      try { mask = maskFor(m, s); } catch (e) { findings.push({ severity: 'note', kind: 'print', what: 'screenshot not readable: ' + e.message, items: [], box: null }); }
      findings.push(...checkStep(m, { mode: 'print', slide: n, step: 'end', guide: {}, mask }).map((f) => (f.kind === 'state' ? f : Object.assign(f, { what: f.what }))));
      const st = lastStage[n];
      if (st) {
        const have = new Set(m.lines.filter((l) => !l.chrome && !l.gone).map((l) => l.t));
        const miss = [...new Set(st.texts)].filter((t) => !have.has(t));
        if (miss.length) findings.push({ severity: 'note', kind: 'print', what: miss.length + ' text line(s) of the stage\'s last step are not in the print view (a different wrap, or left out on purpose?)', items: miss.slice(0, 6).map((t) => '"' + q(t, 60) + '"'), box: null });
      }
    }
    void top;
    result.steps.push({ mode: 'print', slide: n, key: secs[j].key, step: 'end', findings });
    const dn = findings.filter((f) => f.severity === 'defect').length;
    process.stdout.write('  print   s' + String(n).padStart(2) + ' end defects ' + String(dn).padStart(2) + '  notes ' + String(findings.length - dn).padStart(2) + '\n');
  }
  errs.forEach((e) => result.pageErrors.push({ mode: 'print', error: e }));
  if (errs.length) result.steps.push({ mode: 'print', slide: 0, step: 'load', findings: errs.map((e) => ({ severity: 'defect', kind: 'state', what: 'page error: ' + q(e, 160), items: [], box: null })) });
  await o.ctx.close();
  return true;
}

// ------------------------------------------------------------------------------------------------ the table
function printTable(result, A) {
  const kinds = ['ring', 'point', 'cover', 'bubble', 'text', 'overlap', 'line', 'size', 'dim', 'break', 'hidden', 'canvas', 'align', 'state', 'tour', 'print', 'source'];
  console.log('\nDefects per step and kind (notes in the last column). Canvas px, 1920 x 1080.');
  console.log('mode    slide step  ' + kinds.map((k) => k.padStart(Math.max(4, k.length))).join(' ') + '  notes');
  for (const s of result.steps) {
    const c = {}; let notes = 0;
    s.findings.forEach((f) => { if (f.severity === 'defect') c[f.kind] = (c[f.kind] || 0) + 1; else notes++; });
    console.log(String(s.mode).padEnd(7) + ' ' + String(s.slide).padStart(5) + ' ' + String(s.step).padStart(4) + '  ' + kinds.map((k) => String(c[k] || '.').padStart(Math.max(4, k.length))).join(' ') + '  ' + String(notes).padStart(5));
  }
  const all = [];
  result.steps.forEach((s) => s.findings.forEach((f) => { if (f.severity === 'defect') all.push({ s, f }); }));
  console.log('\nDefects (' + all.length + '):');
  for (const { s, f } of all) console.log('  ' + s.mode + ' s' + s.slide + ' k' + s.step + '  [' + f.kind + '] ' + f.what + (f.items.filter(Boolean).length ? ': ' + f.items.filter(Boolean).join(' · ') : '') + (f.box ? '  @ ' + f.box.x + ',' + f.box.y + ' ' + f.box.w + 'x' + f.box.h : ''));
  const byKind = {};
  all.forEach(({ f }) => { byKind[f.kind] = (byKind[f.kind] || 0) + 1; });
  const notes = result.steps.reduce((n, s) => n + s.findings.filter((f) => f.severity === 'note').length, 0);
  console.log('\nTotal: ' + all.length + ' defects (' + Object.keys(byKind).map((k) => k + ' ' + byKind[k]).join(', ') + '), ' + notes + ' notes, ' + result.steps.length + ' steps, ' + result.pageErrors.length + ' page errors.');
}

main().catch((e) => { console.error(e && e.stack || e); process.exit(2); });
