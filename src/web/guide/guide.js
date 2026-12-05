// Hemy as the guide: one Hemy (the real rig through /static/shared/character.js, CONTRACT section 11) and its speech
// bubble over every slide of the guided deck. Written Sat 5 Dec 2026 for the captain's request: "a character that walks
// us through the use case".
//
// A slide module gives `guide`, one entry per step (index 0 = on entry):
//   { line: 'short line for the stage', tour: 'the full explanation for someone alone', say: 'what the captain says',
//     state: 'listen', play: 'nod', at: '.css-selector-of-the-part-it-talks-about', look: [x, y],
//     ring: false | 'each' | 'inset' | { pad: n }  (how `at` is ringed; default: see "the focus ring" below),
//     hemy: { x, y, size }, bubble: { x, y | b, w, tail }, voice: false }
// and optionally `hemy` and `bubble` defaults for the whole slide (canvas px, 1920 x 1080).
// The shell (deck.js) calls entered() on a slide change and show() on every step; ctx.say() puts a line from a click.
//
// Present: the bubble holds the short line; the captain talks. Tour (?tour=1): the bubble holds the full explanation,
// Next and Back are on screen, and a line plays its sound file when one exists (assets/voice/manifest.json, written by
// pitch/tools/guide_voice.py), after the first click, as browsers require. The mouth moves while a line appears.

let mod = null;
let opts = {};
let layer = null; let host = null; let bubble = null; let bText = null; let bTyped = null; let bRest = null;
let hm = null; let hmReady = null;
let cur = null;              // { s, k }
let typing = null; let audio = null; let audioCtx = null; let analyser = null; let mouthTimer = null;
let voice = null;            // the manifest, or null
let unlocked = false;        // the first user gesture happened (sound may play)
let soundOn = true;
let tourBar = null; let panel = null; let pText = null; let pos = null; let soundBtn = null; let nextBtn = null; let backBtn = null;
let focused = [];
let place = null;            // where Hemy stands now (canvas px)

const DEFAULT_HEMY = { x: 1610, y: 760, size: 250 };
const DEFAULT_BUBBLE = { x: 1010, b: 900, w: 600, tail: 'right' };
const VOICE_URL = 'assets/voice/manifest.json';

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
const reduced = () => (opts.reduced ? opts.reduced() : false);

function characterModule() {
  if (!mod) mod = import(new URL('../shared/character.js', opts.base || location.href).href).catch(() => null);
  return mod;
}

export function hemy() { return hm; }

export function init(o) {
  opts = o || {};
  if (opts.print) return;
  const stage = document.getElementById('stage');
  layer = el('div', 'g-layer');
  host = el('div', 'g-hemy hemy');
  bubble = el('div', 'g-bubble');
  bubble.setAttribute('aria-live', 'polite');
  bText = el('p', 'g-btext');
  bTyped = el('span', 'g-typed');
  bRest = el('span', 'g-rest');
  bText.append(bTyped, bRest);
  bubble.append(bText, el('i', 'g-tail'));
  layer.append(bubble, host);
  stage.append(layer);
  rings = el('div', 'g-rings');
  stage.insertBefore(rings, layer);
  addEventListener('resize', queueRings);
  // a tap on a part of the slide (Hemy then talks about that part): remembered for say(), see "the focus ring"
  stage.addEventListener('click', (e) => { tapEl = e.target && e.target.closest ? e.target.closest('[data-tap], button, [role="button"]') : null; tapAt = performance.now(); }, true);
  stage.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { tapEl = e.target && e.target.nodeType === 1 ? e.target : null; tapAt = performance.now(); } }, true);
  stage.addEventListener('transitionend', (e) => { if (ringSec && e.target && e.target.nodeType === 1 && ringSec.contains(e.target)) queueRings(); });
  place = Object.assign({}, DEFAULT_HEMY);
  placeHost(place, false);
  hmReady = characterModule().then(async (m) => {
    if (!m || typeof m.mountCharacter !== 'function') return null;
    try { hm = await m.mountCharacter(host, { state: 'idle', placement: 'hero' }); } catch (e) { console.warn('guide: Hemy failed', e); hm = null; }
    if (hm && hm.setNight) hm.setNight(true);
    applyReduced();
    return hm;
  });
  document.documentElement.classList.toggle('is-tour', !!opts.tour);
  buildTourBar();
  loadVoice();
  const unlock = () => { unlocked = true; if (audioCtx && audioCtx.state === 'suspended') audioCtx.resume().catch(() => {}); };
  addEventListener('pointerdown', unlock, { capture: true });
  addEventListener('keydown', unlock, { capture: true });
  const orient = () => document.documentElement.classList.toggle('is-portrait', innerHeight > innerWidth * 1.05);
  orient();
  addEventListener('resize', orient);
}

async function loadVoice() {
  try {
    const u = new URL(VOICE_URL, opts.base || location.href);
    u.searchParams.set('t', String(Date.now()));
    const r = await fetch(u.href, { cache: 'no-store' });
    voice = r.ok ? await r.json() : null;
  } catch (e) { voice = null; }
  const note = document.getElementById('g-voicenote');
  if (note && voice && typeof voice.note === 'string' && voice.note) note.textContent = voice.note;
  if (note) note.hidden = !(voice && voice.lines && Object.keys(voice.lines).length);
  if (soundBtn) soundBtn.hidden = !(voice && voice.lines && Object.keys(voice.lines).length);
}

function buildTourBar() {
  if (!opts.tour) return;
  tourBar = el('nav', 'g-tour');
  tourBar.setAttribute('aria-label', 'Tour');
  backBtn = el('button', 'g-tb g-back', 'Back');
  nextBtn = el('button', 'g-tb g-next', 'Next');
  pos = el('span', 'g-pos');
  soundBtn = el('button', 'g-tb g-sound', 'Sound: on');
  soundBtn.hidden = true;
  const present = el('a', 'g-tb g-mode', 'Stage version');
  present.href = location.pathname;
  backBtn.type = nextBtn.type = soundBtn.type = 'button';
  backBtn.addEventListener('click', (e) => { e.stopPropagation(); opts.nav.prev(); });
  nextBtn.addEventListener('click', (e) => { e.stopPropagation(); opts.nav.next(); });
  soundBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    soundOn = !soundOn;
    soundBtn.textContent = soundOn ? 'Sound: on' : 'Sound: off';
    if (!soundOn) stopAudio(); else if (cur) speak(cur.text, cur.voiceId);
  });
  // the phone panel: on a phone held upright the bubble text is read here, under the slide
  panel = el('div', 'g-panel');
  pText = el('p', 'g-ptext');
  panel.append(pText);
  tourBar.append(backBtn, pos, nextBtn, soundBtn, present);
  document.body.append(panel, tourBar);
  const note = el('p', 'g-voicenote');
  note.id = 'g-voicenote';
  note.hidden = true;
  note.textContent = "Hemy's voice in this tour is synthetic, made with a cloud voice service for this presentation. In the hotel, Hemy runs without any cloud service.";
  document.body.append(note);
}

function applyReduced() {
  const rig = host && host.querySelector('svg');
  if (rig) rig.classList.toggle('hm-reduced', reduced());
}
export function motion() { applyReduced(); }

// canvas px -> the host's box. The rig is a square canvas; the fob stands on the bottom line. Hemy flies between
// places (600 ms, the adapter's own flight curve); the flight is computed in canvas px, because the stage is scaled.
let flight = null;
let shown = null;
function placeHost(p, animate) {
  if (!host) return;
  const old = shown;
  shown = { x: p.x, y: p.y, size: p.size };
  host.style.left = p.x + 'px'; host.style.top = p.y + 'px';
  host.style.width = p.size + 'px'; host.style.height = p.size + 'px';
  if (flight) { try { flight.cancel(); } catch (e) { /* done */ } flight = null; }
  if (!animate || reduced() || !old || !host.animate) return;
  const dx = old.x - p.x; const dy = old.y - p.y; const k = old.size / p.size;
  if (Math.abs(dx) < 1 && Math.abs(dy) < 1 && Math.abs(k - 1) < 0.01) return;
  host.style.transformOrigin = '0 0';
  flight = host.animate([{ transform: 'translate(' + dx + 'px,' + dy + 'px) scale(' + k + ')' }, { transform: 'none' }],
    { duration: 650, easing: 'cubic-bezier(.65,0,.35,1)' });
}

function placeBubble(b) {
  const box = bubble;
  box.style.left = b.x + 'px';
  box.style.width = b.w + 'px';
  if (b.b != null) { box.style.top = 'auto'; box.style.bottom = (1080 - b.b) + 'px'; } else { box.style.bottom = 'auto'; box.style.top = (b.y || 0) + 'px'; }
  box.dataset.tail = b.tail || 'right';
  tailVars(box, b);
}

// the tail points at Hemy. A bubble placed by its bottom (b) stands beside Hemy, who stands on the same bottom line: when
// its text runs longer than the two lines it was placed for, it grows upward, and the tail keeps its distance from the
// bubble's bottom (guide.css: top = max(ty, height - tyb)) instead of rising above Hemy's head
const TWO_LINES = 146;   // the height of a two-line bubble (36 px text)
function tailVars(box, b) {
  const ty = b.ty != null ? b.ty : 48;
  const side = !b.tail || b.tail === 'right' || b.tail === 'left';
  box.style.setProperty('--ty', ty + 'px');
  box.style.setProperty('--tyb', (b.b != null && side ? TWO_LINES - ty : 9999) + 'px');
}

// a step's bubble that names a top (y) and no bottom (b) is placed by its top
function mergeBubble(slideB, stepB, printB) {
  const b = Object.assign({}, DEFAULT_BUBBLE);
  [slideB, stepB, printB].forEach((o) => { if (!o) return; if ('y' in o && !('b' in o)) delete b.b; if ('b' in o && !('y' in o)) delete b.y; Object.assign(b, o); });
  return b;
}

// Hemy and his bubble step aside (a slide shows something over the whole canvas, e.g. slide 3's live demo view)
export function away(on) {
  if (layer) layer.classList.toggle('is-away', !!on);
  if (rings) rings.classList.toggle('is-away', !!on);
  if (!on) queueRings();   // the rings were not measured while the slide was covered: measure them now
}

export function leaving() {
  if (layer) layer.classList.remove('is-away');
  if (rings) rings.classList.remove('is-away', 'is-quiet');
  stopTyping();
  stopAudio();
  clearFocus();
}

export function entered(s, i, n) {
  if (pos) pos.textContent = (i + 1) + ' / ' + n;
  if (!layer) return;
  const pal = s.section ? s.section.dataset.palette : s.palette;
  layer.dataset.palette = pal || 'night';
  if (hm && hm.setNight) hm.setNight(pal !== 'day');
  if (!Array.isArray(s.impl.guide)) {   // a slide without guide steps: Hemy stands by
    layer.hidden = false;
    setBubble(s.impl.title || '', null);
  }
}

// ------------------------------------------------------------------------------------------------ the focus ring
// The part of a slide Hemy talks about gets a ring in the slide's ink. A step's `at` may match several parts. Parts
// that stand next to each other with nothing else between them (a row of column heads, a column of cells, two list
// rows) get ONE ring; scattered parts (the "no" cells of a table) get one ring each. A ring keeps clear of the text
// and the small marks around it: it comes closer to its part when a neighbour is near, and it is drawn inside the
// part's box when there is no room around it, so rings never cross each other or a neighbour.
// The rings are drawn in an overlay (.g-rings, under Hemy and the bubble) from the parts' boxes in canvas px, and
// measured again while the step's reveal runs and when the window changes. A step may give `ring`: false (none),
// 'each' (never join parts), 'inset' (inside the box) or { pad: n } (the gap in px, whatever stands around).
// Parts inside a drawing (svg) get no ring, as before: the slide marks them itself. { pad: [top, right, bottom, left] }
// gives each side its own gap (e.g. a ring whose bottom edge lies on a rule under the parts).
// A new ring fades in once the step's reveal has come to rest, so it never jumps while it appears. While the slide is
// covered (away) the rings are not measured. A tap on another part of the slide (Hemy then talks about that part) makes
// the step's rings step aside until the next step: they would mark the wrong thing.
// tries: [gap between part and ring, free space kept around the ring], widest first
const RING = { stroke: 4, tries: [[8, 5], [6, 5], [4, 4], [4, 2], [2, 2], [0, 2], [0, 0]], join: 40, edge: 6 };
let rings = null; let ringOpt = null; let ringSec = null; let ringTimers = []; let ringRaf = 0;
let tapEl = null; let tapAt = -1e9;

const grow = (r, d) => ({ x: r.x - d, y: r.y - d, w: r.w + 2 * d, h: r.h + 2 * d });
const hits = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const holds = (a, b) => b.x >= a.x && b.y >= a.y && b.x + b.w <= a.x + a.w && b.y + b.h <= a.y + a.h;
const union = (a, b) => { const x = Math.min(a.x, b.x); const y = Math.min(a.y, b.y); return { x, y, w: Math.max(a.x + a.w, b.x + b.w) - x, h: Math.max(a.y + a.h, b.y + b.h) - y }; };
const apart = (a, b) => Math.max(0, a.x - (b.x + b.w), b.x - (a.x + a.w), a.y - (b.y + b.h), b.y - (a.y + a.h));
// a gap is one number, or [top, right, bottom, left]
const growP = (r, p) => (Array.isArray(p) ? { x: r.x - p[3], y: r.y - p[0], w: r.w + p[1] + p[3], h: r.h + p[0] + p[2] } : grow(r, p));
const padPlus = (p, d) => (Array.isArray(p) ? p.map((v) => v + d) : p + d);

// the step's reveal (the slide's own transitions and animations) has come to rest; at most 900 ms
function settled(sec) {
  if (!sec || typeof sec.getAnimations !== 'function' || reduced()) return Promise.resolve(false);
  let list = [];
  try {
    list = sec.getAnimations({ subtree: true }).filter((a) => a.playState === 'running' && a.effect && isFinite(a.effect.getComputedTiming().endTime));
  } catch (e) { list = []; }
  if (!list.length) return Promise.resolve(false);
  return Promise.race([Promise.all(list.map((a) => a.finished.catch(() => null))), new Promise((r) => setTimeout(r, 900))]).then(() => true);
}

function clearFocus() {
  focused.forEach((e) => e.classList.remove('g-focus'));
  focused = [];
  ringTimers.forEach(clearTimeout); ringTimers = [];
  if (ringRaf) { cancelAnimationFrame(ringRaf); ringRaf = 0; }
  ringSec = null; ringOpt = null;
  if (rings) rings.textContent = '';
}
export function focus(sec, sel, opt) {
  clearFocus();
  if (!sec || !sel) return null;
  const list = Array.prototype.slice.call(sec.querySelectorAll(sel));
  list.forEach((e) => e.classList.add('g-focus'));
  focused = list;
  ringSec = sec; ringOpt = opt == null ? null : opt;
  drawRings();
  [80, 240, 520, 900, 1500].forEach((ms) => ringTimers.push(setTimeout(drawRings, ms)));   // the step's reveal moves the parts
  return list[0] || null;
}
function queueRings() {
  if (ringRaf || !focused.length) return;
  ringRaf = requestAnimationFrame(() => { ringRaf = 0; drawRings(); });
}

// is the element drawn: not display:none, not hidden, not transparent, looking up to the slide
function drawn(e, sec, memo) {
  if (getComputedStyle(e).visibility === 'hidden') return false;
  const path = [];
  let ok = true;
  for (let n = e; n && n !== sec && n.nodeType === 1; n = n.parentElement) {
    if (memo.has(n)) { ok = memo.get(n); break; }
    path.push(n);
    const cs = getComputedStyle(n);
    if (cs.display === 'none' || parseFloat(cs.opacity) < 0.05) { ok = false; break; }
  }
  path.forEach((n) => memo.set(n, ok));
  return ok;
}

// what a ring must not cross: the lines of text and the small marks of the slide that are not in the parts
function around(sec, parts, memo) {
  const out = [];
  const mine = (n) => parts.some((p) => p === n || p.contains(n));
  const stage = document.getElementById('stage');
  const sr = stage.getBoundingClientRect();
  const k = sr.width / 1920 || 1;
  const box = (r) => ({ x: (r.left - sr.left) / k, y: (r.top - sr.top) / k, w: r.width / k, h: r.height / k });
  const range = document.createRange();
  const w = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) {
    if (!n.nodeValue || !n.nodeValue.trim()) continue;
    const p = n.parentElement;
    if (!p || mine(p) || !drawn(p, sec, memo)) continue;
    if (p.ownerSVGElement) { const b = box(p.getBoundingClientRect()); if (b.w > 1 && b.h > 1) out.push(b); continue; }
    range.selectNodeContents(n);
    const rs = range.getClientRects();
    for (let i = 0; i < rs.length; i++) if (rs[i].width > 1 && rs[i].height > 1) out.push(box(rs[i]));
  }
  const marks = sec.querySelectorAll('svg, img');
  for (let i = 0; i < marks.length; i++) {
    const g = marks[i];
    if (g.ownerSVGElement || mine(g) || parts.some((p) => g.contains(p))) continue;
    const b = box(g.getBoundingClientRect());
    if (b.w < 2 || b.h < 2 || b.w > 160 || b.h > 160 || !drawn(g, sec, memo)) continue;
    out.push(b);
  }
  return out;
}

function inkOf(e) {
  const cs = getComputedStyle(e);
  const v = (e.closest('.field') ? cs.getPropertyValue('--c-field-ink') : '') || cs.getPropertyValue('--c-ink');
  return (v || '').trim() || '#ECE3DB';
}

// the box of everything the step points at (canvas px), for Hemy's look and gesture
function focusBox() {
  let u = null;
  focused.forEach((e) => {
    if (!e.isConnected) return;
    const b = canvasRect(e);
    if (b.w < 1 && b.h < 1) return;
    u = u ? union(u, b) : b;
  });
  return u;
}

function drawRings() {
  if (!rings) return;
  if (rings.classList.contains('is-away')) return;   // the slide is covered: measured again when it shows (away(false))
  const sec = ringSec;
  if (!sec || !focused.length || ringOpt === false || ringOpt === 'none') { rings.textContent = ''; return; }
  const memo = new Map();
  const parts = focused.filter((e) => e.isConnected && !e.ownerSVGElement && drawn(e, sec, memo));
  let gs = [];
  parts.forEach((e) => { const b = canvasRect(e); if (b.w > 2 && b.h > 2) gs.push({ box: b, of: e, pad: null }); });
  if (!gs.length) { rings.textContent = ''; return; }
  const near = around(sec, parts, memo);
  // 1. parts next to each other, with nothing else between them, share one ring
  if (ringOpt !== 'each') {
    let merged = true;
    while (merged && gs.length > 1) {
      merged = false;
      for (let i = 0; i < gs.length && !merged; i++) {
        for (let j = i + 1; j < gs.length && !merged; j++) {
          if (apart(gs[i].box, gs[j].box) > RING.join) continue;
          const u = union(gs[i].box, gs[j].box);
          const inner = grow(u, -1);
          if (near.some((f) => hits(inner, f))) continue;
          gs[i] = { box: u, of: gs[i].of, pad: null };
          gs.splice(j, 1);
          merged = true;
        }
      }
    }
  }
  // 2. the gap between a part and its ring: as wide as the neighbours allow; no room at all: inside the box
  const asked = ringOpt && typeof ringOpt === 'object' && ringOpt.pad != null;
  gs.forEach((g) => {
    if (ringOpt === 'inset') return;
    if (asked) { g.pad = Array.isArray(ringOpt.pad) ? ringOpt.pad.map((v) => Number(v) || 0) : Number(ringOpt.pad) || 0; return; }
    for (let i = 0; i < RING.tries.length; i++) {
      const pad = RING.tries[i][0]; const clear = RING.tries[i][1];
      const band = grow(g.box, pad + RING.stroke + clear);
      const hole = grow(g.box, pad - clear);
      if (!near.some((f) => hits(band, f) && !holds(hole, f))) { g.pad = pad; break; }
    }
  });
  // 3. rings never cross each other; and one step shows one kind of ring
  const outer = (g) => (g.pad == null ? g.box : growP(g.box, padPlus(g.pad, RING.stroke)));
  for (let i = 0; i < gs.length; i++) {
    for (let j = i + 1; j < gs.length; j++) {
      if (gs[i].pad == null && gs[j].pad == null) continue;
      if (hits(grow(outer(gs[i]), 3), outer(gs[j]))) { gs[i].pad = null; gs[j].pad = null; }
    }
  }
  if (!asked && gs.some((g) => g.pad == null)) gs.forEach((g) => { g.pad = null; });
  // 4. draw, inside the canvas
  const boxes = gs.map((g) => {
    const inset = g.pad == null;
    const r = inset ? grow(g.box, -2) : growP(g.box, padPlus(g.pad, RING.stroke));
    const x0 = Math.max(RING.edge, r.x); const y0 = Math.max(RING.edge, r.y);
    const x1 = Math.min(1920 - RING.edge, r.x + r.w); const y1 = Math.min(1080 - RING.edge, r.y + r.h);
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0, inset, of: g.of };
  }).filter((r) => r.w > 10 && r.h > 10);
  while (rings.children.length > boxes.length) rings.lastChild.remove();
  boxes.forEach((r, i) => {
    let e = rings.children[i];
    if (!e) {
      e = el('i', 'g-ring');
      rings.append(e);
      const on = e; const sec0 = sec;
      // fade in once the reveal is at rest (measured again then), not while the parts around it still move
      settled(sec0).then((waited) => requestAnimationFrame(() => requestAnimationFrame(() => {
        if (!on.isConnected) return;
        if (waited && ringSec === sec0) drawRings();
        on.classList.toggle('is-now', waited);
        on.classList.add('is-on');
      })));
    }
    e.classList.toggle('is-inset', r.inset);
    e.style.left = r.x.toFixed(1) + 'px'; e.style.top = r.y.toFixed(1) + 'px';
    e.style.width = r.w.toFixed(1) + 'px'; e.style.height = r.h.toFixed(1) + 'px';
    e.style.borderColor = inkOf(r.of);
  });
}

// where a part of the slide is, in canvas px
function canvasRect(e) {
  const stage = document.getElementById('stage');
  const sr = stage.getBoundingClientRect();
  const k = sr.width / 1920 || 1;
  const r = e.getBoundingClientRect();
  return { x: (r.left - sr.left) / k, y: (r.top - sr.top) / k, w: r.width / k, h: r.height / k };
}

// a step's line is a string, or a function of ctx when it reads a number from the results (never typed)
export function lineOf(v, ctx) {
  if (typeof v === 'function') { try { return String(v(ctx) || ''); } catch (e) { console.error(e); return ''; } }
  return v || '';
}

export function show(s, k, ctx) {
  const g = s.impl.guide || [];
  const st = g[k] || {};
  cur = { s, k, text: '', voiceId: null };
  if (rings) rings.classList.remove('is-quiet');
  if (pos) {
    const tot = g.length;
    const n = opts.state ? opts.state.slides.length : 10;
    pos.textContent = (s.i + 1) + ' / ' + n;
    if (tot > 1) { const sp = document.createElement('span'); sp.className = 'g-step'; sp.textContent = '  ·  step ' + (k + 1) + ' of ' + tot; pos.append(sp); }
    if (backBtn) backBtn.disabled = s.i === 0 && k === 0;
    if (nextBtn) nextBtn.textContent = s.i === n - 1 && k === tot - 1 ? 'The end' : 'Next';
    if (nextBtn) nextBtn.disabled = s.i === n - 1 && k === tot - 1;
  }
  if (!layer) return;
  // Hemy's place: the step's, else the slide's, else the default
  const p = Object.assign({}, DEFAULT_HEMY, s.impl.hemy || {}, st.hemy || {});
  // the tour's long lines: a slide may give a wider bubble for them (tourBubble), so that it does not cover its graphs
  const b = mergeBubble(s.impl.bubble, st.bubble, opts.tour ? (st.tourBubble || s.impl.tourBubble) : null);
  const moved = !place || p.x !== place.x || p.y !== place.y || p.size !== place.size;
  place = p;
  Promise.resolve(hmReady).then(() => {
    if (moved) placeHost(p, true);
    act(s, st, ctx);
  });
  placeBubble(b);
  layer.hidden = false;
  const text = lineOf(opts.tour ? (st.tour || st.line) : st.line, ctx);
  cur.voiceId = s.key + '-' + k;
  setBubble(text, cur.voiceId);
}

function act(s, st, ctx) {
  const sec = s.section;
  let target = null;
  if (st.at && sec) target = focus(sec, st.at, st.ring); else clearFocus();
  if (!hm) return;
  if (st.state) hm.setState(st.state);
  // point at the part it talks about: the rig points down-left (point) or down-right (point-right)
  if (target) {
    const r = focusBox() || canvasRect(target);
    const cx = place.x + place.size / 2; const cy = place.y + place.size * 0.45;
    const tx = r.x + r.w / 2; const ty = r.y + r.h / 2;
    const dx = tx - cx; const dy = ty - cy;
    const len = Math.max(1, Math.hypot(dx, dy));
    hm.lookAt(dx / len, Math.max(-1, Math.min(1, dy / len)));
    if (st.play !== false && !st.play) hm.play(dx < 0 ? 'point' : 'point-right');
  } else if (st.look) hm.lookAt(st.look[0], st.look[1]);
  else hm.lookAt(0, 0);
  if (st.play) hm.play(st.play);
}

// a line from a click in a diagram: shown at once, with an optional gesture
export function say(text, o = {}) {
  if (!layer) return;
  // said because of a tap on a part the step's rings do not mark: they step aside until the next step
  const t = tapEl;
  if (rings && t && performance.now() - tapAt < 600 && !focused.some((f) => f === t || f.contains(t) || t.contains(f))) rings.classList.add('is-quiet');
  stopAudio();
  if (o.state && hm) hm.setState(o.state);
  if (o.play && hm) hm.play(o.play);
  if (o.look && hm) hm.lookAt(o.look[0], o.look[1]);
  setBubble(text, null);
}

// the stage's short lines, Hemy's lines from a tap and the print lines get the slides' typography (curly quotes and
// apostrophes); a tour line keeps its exact text, which its recorded voice file is matched against
function typo(text) {
  return String(text || '').replace(/"([^"\n]*)"/g, '\u201C$1\u201D').replace(/([A-Za-z])'([A-Za-z])/g, '$1\u2019$2');
}

function setBubble(text, voiceId) {
  stopTyping();
  stopAudio();
  const t = opts.tour && voiceId ? String(text || '') : typo(text);
  if (cur) cur.text = t;
  bubble.hidden = !t;
  bubble.classList.toggle('is-long', t.length > 150 && t.length <= 380);
  bubble.classList.toggle('is-mid', t.length > 92 && t.length <= 150);
  bubble.classList.toggle('is-xl', t.length > 380);
  if (pText) pText.textContent = t;
  if (!t) { if (hm) hm.setSpeaking(false); return; }
  if (reduced()) { bTyped.textContent = t; bRest.textContent = ''; if (hm) hm.setSpeaking(false); speak(t, voiceId, true); return; }
  bTyped.textContent = ''; bRest.textContent = t;
  const withSound = speak(t, voiceId, false);
  if (withSound) return;   // the sound drives the typing
  const cps = opts.tour ? 75 : 48;
  const t0 = performance.now();
  if (hm) hm.setSpeaking(true);
  const tick = () => {
    const n = Math.min(t.length, Math.floor((performance.now() - t0) / 1000 * cps));
    bTyped.textContent = t.slice(0, n); bRest.textContent = t.slice(n);
    if (n >= t.length) { typing = null; if (hm) hm.setSpeaking(false); return; }
    typing = requestAnimationFrame(tick);
  };
  typing = requestAnimationFrame(tick);
}
function stopTyping() {
  if (typing) cancelAnimationFrame(typing);
  typing = null;
  if (bTyped && bRest) { bTyped.textContent = bTyped.textContent + bRest.textContent; bRest.textContent = ''; }
  if (hm) hm.setSpeaking(false);
}

// ------------------------------------------------------------------------------------------------ voice (tour only)
function voiceFile(id, text) {
  if (!opts.tour || !soundOn || !voice || !voice.lines || !id) return null;
  const v = voice.lines[id];
  if (!v || !v.file) return null;
  if (v.text && v.text !== text) return null;   // the line changed since it was rendered: no stale sound
  return v.file;
}
function speak(text, id, instant) {
  const file = voiceFile(id, text);
  if (!file || !unlocked) return false;
  stopAudio();
  const a = new Audio(new URL('assets/voice/' + file, opts.base || location.href).href);
  audio = a;
  try {
    if (!audioCtx) { const C = window.AudioContext || window.webkitAudioContext; audioCtx = C ? new C() : null; }
    if (audioCtx) {
      const src = audioCtx.createMediaElementSource(a);
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 512;
      src.connect(analyser); analyser.connect(audioCtx.destination);
    }
  } catch (e) { analyser = null; }
  const buf = analyser ? new Uint8Array(analyser.fftSize) : null;
  let talking = false;
  const tick = () => {
    if (audio !== a) return;
    if (!instant && a.duration && isFinite(a.duration)) {
      const n = Math.min(text.length, Math.floor(text.length * Math.min(1, (a.currentTime / a.duration) * 1.08)));
      bTyped.textContent = text.slice(0, n); bRest.textContent = text.slice(n);
    }
    let on = !a.paused && !a.ended;
    if (on && analyser) {
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) { const v = (buf[i] - 128) / 128; sum += v * v; }
      on = Math.sqrt(sum / buf.length) > 0.02;
    }
    if (on !== talking) { talking = on; if (hm) hm.setSpeaking(on); }
    if (!a.ended) mouthTimer = requestAnimationFrame(tick);
    else { bTyped.textContent = text; bRest.textContent = ''; if (hm) hm.setSpeaking(false); }
  };
  a.addEventListener('playing', () => { cancelAnimationFrame(mouthTimer); mouthTimer = requestAnimationFrame(tick); });
  a.play().catch(() => { if (audio === a) { audio = null; bTyped.textContent = text; bRest.textContent = ''; } });
  return true;
}
function stopAudio() {
  if (mouthTimer) cancelAnimationFrame(mouthTimer);
  mouthTimer = null;
  if (audio) { try { audio.pause(); } catch (e) { /* gone */ } audio = null; }
  if (hm) hm.setSpeaking(false);
}

// ------------------------------------------------------------------------------------------------ print (the PDF)
// Every slide gets its own still Hemy and bubble in its end state.
const printJobs = [];
export function printDone() { return Promise.all(printJobs); }
export function printGuide(s, sec, k, ctx) {
  if (!sec || sec.querySelector('.g-layer')) return;
  const g = s.impl.guide || [];
  const st = g[k] || {};
  const p = Object.assign({}, DEFAULT_HEMY, s.impl.hemy || {}, st.hemy || {}, s.impl.printHemy || {});
  const b = mergeBubble(s.impl.bubble, st.bubble, s.impl.printBubble);
  const lay = el('div', 'g-layer is-print');
  lay.dataset.palette = sec.dataset.palette || 'night';
  const hst = el('div', 'g-hemy hemy');
  hst.style.left = p.x + 'px'; hst.style.top = p.y + 'px'; hst.style.width = p.size + 'px'; hst.style.height = p.size + 'px';
  const bb = el('div', 'g-bubble');
  const text = typo(lineOf(st.print || s.impl.printLine || st.line, ctx));
  const tp = el('p', 'g-btext', text);
  bb.append(tp, el('i', 'g-tail'));
  bb.style.left = b.x + 'px'; bb.style.width = b.w + 'px';
  if (b.b != null) bb.style.bottom = (1080 - b.b) + 'px'; else bb.style.top = (b.y || 0) + 'px';
  bb.dataset.tail = b.tail || 'right';
  tailVars(bb, b);
  bb.hidden = !text;
  bb.classList.toggle('is-long', text.length > 150);
  bb.classList.toggle('is-mid', text.length > 92 && text.length <= 150);
  lay.append(bb, hst);
  sec.append(lay);
  const job = characterModule().then(async (m) => {
    if (!m) return;
    const api = await m.mountCharacter(hst, { state: st.printState || st.state || 'listen', placement: 'hero' });
    if (api && api.setNight) api.setNight(sec.dataset.palette !== 'day');
    const rig = hst.querySelector('svg');
    if (rig) rig.classList.add('hm-reduced');
  }).catch(() => null);
  printJobs.push(job);
}
