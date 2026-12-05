// /audience: the live lost-key session for the beamer. Reads only the SSE events of contract section 9.
// Sealed (default on): right/wrong and the evidence stay hidden until Hemy decides, then the staircase replays.
// Y axis in odds on a log scale (= bits, linear): each answer multiplies the odds that this is the guest.
import { api, stream, replayBadge } from '/static/shared/api.js';
import {
  el, svg, clear, $, hm, whenText, humanise, capText, PORTER_JOBS, LANG_NAMES, mockDefaults, reducedMotion, params,
} from '/static/shared/ops.js';

mockDefaults({ scene: 'loop', room: '104' });

// ---------- stage scaling (designed at 1920x1080) ----------
const stage = $('#stage');
function fit() {
  const s = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = 'translate(' + ((innerWidth - 1920 * s) / 2) + 'px,' + ((innerHeight - 1080 * s) / 2) + 'px) scale(' + s + ')';
}
addEventListener('resize', fit); fit();

// ---------- labels ----------
const FAM = {
  minibar: 'Minibar', bar: 'Bar', restaurant: 'Restaurant', room_service: 'Room service', pos: 'Bill',
  request: 'Request', requests: 'Request', hemy: 'Asked Hemy', hemy_chat: 'Asked Hemy', hemy_checkin: 'Asked Hemy', checkin_chat: 'Asked Hemy',
  booking: 'Booking', charges: 'Bill', price_band: 'Price', channel: 'Booked via', card_type: 'Deposit', arrival_window: 'Arrival',
  checkout_day: 'Check-out', breakfast: 'Breakfast', special_request: 'Request', room: 'Room', view: 'View', beds: 'Beds', decoy: 'Stay',
};
const fam = (f) => FAM[f] || humanise(f) || 'Question';
const TITLES = { FULL: 'Key until checkout', LIMITED: 'Key until 07:00', HUMAN: 'Manager' };
const IDLE_JOBS = ['Chooses the next question', 'Asks it in the guest’s language', 'Reads free answers', 'Screens remarks'];

function oddsText(bits) {
  const v = Math.pow(2, Math.abs(bits));
  let r;
  if (v >= 1000) r = (Math.round(v / 10) * 10).toLocaleString('en-US');
  else if (v >= 10) r = String(Math.round(v));
  else r = (Math.round(v * 10) / 10).toFixed(1).replace(/\.0$/, '');
  return bits >= 0 ? r + '×' : '1/' + r;
}
function factorText(delta, result) {
  if (result === 'dont_know' || Math.abs(delta) < 0.005) return '×1';
  const v = Math.pow(2, Math.abs(delta));
  const r = v >= 10 ? String(Math.round(v)) : (Math.round(v * 10) / 10).toFixed(1);
  return (delta > 0 ? '×' : '÷') + r;
}
const RES_GLYPH = { right: '✓', wrong: '✗', dont_know: '?' };

// ---------- state ----------
const A = {
  sealed: params.get('sealed') !== '0',
  sid: null, mode: 'idle', lang: '', room: '', nMax: 6,
  q: null, steps: [], shown: 0, decision: null, key: null, notice: null, jobs: [],
  th: { full: 9.97, lim: 6.64, hum: -4.32 },
  dom: { min: -6, max: 13 },
  timers: [], health: null, now: '',
};
function later(fn, ms) { const t = setTimeout(fn, ms); A.timers.push(t); return t; }
function clearTimers() { A.timers.forEach(clearTimeout); A.timers = []; }

// ---------- chart geometry (svg viewBox 1760 x 560) ----------
const G = { top: 18, bottom: 448, x0: 160, x6: 1230, mx: 1276, mw: 64, lx: 1380, fam: 498, res: 544 };
// the steps span six questions, or up to eight with HEMY_EXTRA_QUESTIONS (redrawn when a 7th or 8th one comes)
function span() { return Math.max(6, A.steps.length, A.q ? Number(A.q.n) || 0 : 0); }
const xAt = (i) => G.x0 + (G.x6 - G.x0) * i / (A.span || 6);
const yAt = (b) => G.top + (A.dom.max - Math.max(A.dom.min, Math.min(A.dom.max, b))) / (A.dom.max - A.dom.min) * (G.bottom - G.top);
const root = $('#svg');
const L = {};
for (const k of ['frame', 'meter', 'steps', 'trace', 'over']) { L[k] = svg('g', { class: 'l-' + k }); root.append(L[k]); }

function drawFrame() {
  const g = clear(L.frame);
  const th = A.th;
  const xl = G.x0 - 30, xr = G.mx + G.mw;
  g.append(
    svg('rect', { class: 'z-full', x: xl, y: yAt(A.dom.max), width: xr - xl, height: yAt(th.full) - yAt(A.dom.max) }),
    svg('rect', { class: 'z-lim', x: xl, y: yAt(th.full), width: xr - xl, height: yAt(th.lim) - yAt(th.full) }),
    svg('rect', { class: 'z-hum', x: xl, y: yAt(th.hum), width: xr - xl, height: yAt(A.dom.min) - yAt(th.hum) }));
  // hairline grid at 10x; strong lines at the thresholds; 1x is where every guest starts
  const ten = Math.log2(10);
  g.append(svg('line', { class: 'grid', x1: xl, x2: xr, y1: yAt(ten), y2: yAt(ten) }));
  g.append(svg('line', { class: 'zero', x1: xl, x2: G.x6 + 20, y1: yAt(0), y2: yAt(0) }));
  for (const [v, cls] of [[th.full, 't-full'], [th.lim, 't-lim'], [th.hum, 't-hum']]) {
    g.append(svg('line', { class: cls, x1: xl, x2: xr, y1: yAt(v), y2: yAt(v) }));
  }
  for (const [v, strong] of [[th.full, true], [th.lim, true], [ten, false], [0, true], [th.hum, true]]) {
    g.append(svg('text', { class: 'tick' + (strong ? ' tick-strong' : ''), x: G.x0 - 46, y: yAt(v) + 10, 'text-anchor': 'end' }, oddsText(v)));
  }
  // meter track
  g.append(svg('rect', { class: 'track', x: G.mx, y: yAt(A.dom.max), width: G.mw, height: yAt(A.dom.min) - yAt(A.dom.max), rx: 6 }));
  // zone labels: a swatch beside the words (text stays in text ink)
  const mid = (a, b) => (yAt(a) + yAt(b)) / 2;
  const zl = (y, cls, text, sub) => {
    if (cls) g.append(svg('rect', { class: 'zkey ' + cls, x: G.lx, y: y - 13, width: 26, height: 26, rx: 5 }));
    g.append(svg('text', { class: cls ? 'zlab' : 'zlab-sub', x: G.lx + (cls ? 42 : 0), y: y + 10 }, text));
    if (sub) g.append(svg('text', { class: 'zlab-sub', x: G.lx + 42, y: y + 46 }, sub));
  };
  zl(mid(A.dom.max, th.full), 'zkey-full', 'Key until checkout');
  zl(mid(th.full, th.lim), 'zkey-lim', 'Key until 07:00');
  zl(mid(th.lim, th.hum) - 18, null, 'Hemy keeps asking,');
  g.append(svg('text', { class: 'zlab-sub', x: G.lx, y: mid(th.lim, th.hum) + 28 }, 'six questions at most'));
  zl(mid(th.hum, A.dom.min), 'zkey-hum', 'Manager');
  g.append(svg('text', { class: 'xlab', x: G.x0, y: G.fam, 'text-anchor': 'middle' }, 'Start'));
}

// ---------- meter (transform only) ----------
const meter = {
  pos: svg('rect', { class: 'meter-pos meter-ink', rx: 6 }),
  neg: svg('rect', { class: 'meter-neg meter-ink', rx: 6 }),
};
L.meter.append(meter.pos, meter.neg);
function placeMeter() {
  const y0 = yAt(0);
  meter.pos.setAttribute('x', G.mx); meter.pos.setAttribute('width', G.mw);
  meter.pos.setAttribute('y', yAt(A.dom.max)); meter.pos.setAttribute('height', y0 - yAt(A.dom.max));
  meter.neg.setAttribute('x', G.mx); meter.neg.setAttribute('width', G.mw);
  meter.neg.setAttribute('y', y0); meter.neg.setAttribute('height', yAt(A.dom.min) - y0);
}
function setMeter(score, instant) {
  const tone = score >= A.th.full ? 'meter-ok' : score >= A.th.lim ? 'meter-warn' : score <= A.th.hum ? 'meter-stop' : 'meter-ink';
  const pos = Math.max(0, Math.min(score, A.dom.max)) / A.dom.max;
  const neg = Math.max(0, Math.min(-score, -A.dom.min)) / -A.dom.min;
  for (const [r, v] of [[meter.pos, pos], [meter.neg, neg]]) {
    r.setAttribute('class', r.getAttribute('class').replace(/meter-(ink|ok|warn|stop)/, tone));
    if (instant || reducedMotion()) { r.style.transition = 'none'; r.style.transform = 'scaleY(' + v + ')'; void r.getBoundingClientRect(); r.style.transition = ''; }
    else r.style.transform = 'scaleY(' + v + ')';
  }
}

// ---------- staircase ----------
function scoreAt(i) { return i <= 0 ? 0 : A.steps[i - 1].score; }
function drawStep(i, animate) {
  const st = A.steps[i - 1];
  const p = scoreAt(i - 1), s = st.score;
  const g = svg('g', { class: 'step', dataset: { i: String(i) } });
  const h = svg('line', { class: 'seg seg-h', x1: xAt(i - 1), x2: xAt(i), y1: yAt(p), y2: yAt(p) });
  g.append(h);
  let v = null;
  if (Math.abs(yAt(p) - yAt(s)) > 0.5) { v = svg('line', { class: 'seg seg-v', x1: xAt(i), x2: xAt(i), y1: yAt(p), y2: yAt(s) }); g.append(v); }
  const dot = svg('circle', { class: 'dot dot-pop', cx: xAt(i), cy: yAt(s), r: 13 },
    svg('title', null, fam(st.family) + ': ' + (st.result || '') + ', ' + factorText(st.delta, st.result) + ', now ' + oddsText(s)));
  g.append(dot);
  L.steps.append(g);
  if (animate && !reducedMotion()) {
    const E = 'cubic-bezier(.2,.8,.2,1)';
    h.animate([{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], { duration: 260, easing: E, fill: 'backwards' });
    if (v) { v.style.transformOrigin = s > p ? '50% 100%' : '50% 0%'; v.animate([{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)' }], { duration: 340, delay: 240, easing: E, fill: 'backwards' }); }
    dot.animate([{ transform: 'scale(0)', opacity: 0 }, { transform: 'scale(1)', opacity: 1 }], { duration: 420, delay: v ? 540 : 240, easing: 'cubic-bezier(.34,1.56,.64,1)', fill: 'backwards' });
  }
  drawTraceCell(i, true, animate);
  const crossUp = p < A.th.full && s >= A.th.full, crossDown = p > A.th.hum && s <= A.th.hum;
  if (animate && (crossUp || crossDown) && !reducedMotion()) {
    const ring = svg('circle', { class: 'burst ' + (crossUp ? 'burst-ok' : 'burst-stop'), cx: xAt(i), cy: yAt(s), r: 16 });
    L.steps.append(ring);
    ring.animate([{ transform: 'scale(1)', opacity: 1 }, { transform: 'scale(5.5)', opacity: 0 }], { duration: 1100, delay: v ? 700 : 400, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'both' });
  }
}
function drawStart() {
  L.steps.append(svg('circle', { class: 'dot-start', cx: xAt(0), cy: yAt(0), r: 12 }));
}
function drawCursor() {
  const old = L.steps.querySelector('.cursor-g'); if (old) old.remove();
  if (A.mode !== 'asking' || A.sealed) return;
  const i = A.shown, s = scoreAt(i);
  L.steps.append(svg('g', { class: 'cursor-g' }, svg('circle', { class: 'cursor-pulse', cx: xAt(i), cy: yAt(s), r: 14 })));
}

// ---------- trace row: the table view of the chart ----------
function drawTraceCell(i, revealed, animate) {
  const old = L.trace.querySelector('[data-i="' + i + '"]'); if (old) old.remove();
  const st = A.steps[i - 1];
  if (!st) return;
  const g = svg('g', { dataset: { i: String(i) } });
  g.append(svg('text', { class: 'fam' + (revealed ? '' : ' fam-wait'), x: xAt(i), y: G.fam, 'text-anchor': 'middle' }, fam(st.family)));
  if (revealed) g.append(svg('text', { class: 'res', x: xAt(i), y: G.res, 'text-anchor': 'middle' }, (RES_GLYPH[st.result] || '') + ' ' + factorText(st.delta, st.result)));
  else g.append(svg('circle', { class: 'wait-dot', cx: xAt(i), cy: G.res - 10, r: 9 }));
  L.trace.append(g);
  if (animate && !reducedMotion()) g.animate([{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 360, delay: revealed ? 400 : 0, easing: 'ease-out', fill: 'backwards' });
}

// ---------- overlays ----------
function drawOverlay() {
  const g = clear(L.over);
  if (!(A.mode === 'asking' && A.sealed)) return;
  const cx = (G.x0 + G.x6) / 2, cy = (yAt(A.th.lim) + yAt(A.th.hum)) / 2 - 6;
  // the card covers the plot from just after the start dot up to the meter, so no stray grid or baseline shows
  g.append(svg('rect', { x: G.x0 + 40, y: cy - 92, width: G.mx - (G.x0 + 40), height: 184, rx: 28, fill: 'var(--c-ground)' }));
  const ic = svg('g', { transform: 'translate(' + (cx - 440) + ',' + (cy - 46) + ')' },
    svg('rect', { class: 'seal-big-body', x: 6, y: 40, width: 68, height: 52, rx: 10 }),
    svg('path', { class: 'seal-big', d: 'M20 40V26a20 20 0 0 1 40 0v14' }));
  g.append(ic);
  g.append(svg('text', { class: 'sealnote', x: cx - 330, y: cy - 6 }, 'Sealed until Hemy decides'));
  g.append(svg('text', { class: 'sealnote-sub', x: cx - 330, y: cy + 42 }, 'Right and wrong show after the decision,'));
  g.append(svg('text', { class: 'sealnote-sub', x: cx - 330, y: cy + 80 }, 'so nobody watching learns the answers.'));
  if (!reducedMotion()) g.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, easing: 'ease-out' });
}

// ---------- band ----------
function setText(node, text, animate) {
  if (node.textContent === text) return;
  node.textContent = text;
  if (animate && !reducedMotion()) { node.classList.remove('a-swap'); void node.offsetWidth; node.classList.add('a-swap'); }
}
// keep words like "Check-in" whole at the line end (U+2011 non-breaking hyphen between letters)
function nbHyphen(t) { return String(t || '').replace(/(\p{L})-(\p{L})/gu, '$1\u2011$2'); }
function asked() { return Math.max(A.steps.length, A.q ? Number(A.q.n) || 0 : 0); }
function langName(l) { return LANG_NAMES[l] || (l ? l.toUpperCase() : ''); }
function renderBand(animate) {
  stage.dataset.mode = A.mode;
  const band = $('#band');
  if (A.mode === 'idle') {
    delete stage.dataset.outcome; band.classList.remove('is-flooded');
    setText($('#kicker'), 'Lost key at night', animate);
    setText($('#line'), 'Hemy asks about your own stay. The evidence decides the key.', animate);
    setText($('#sub'), 'No photo, no face, no voice print. Apertus asks; code weighs every answer.', animate);
  } else if (A.mode === 'asking') {
    delete stage.dataset.outcome; band.classList.remove('is-flooded');
    const n = A.q ? A.q.n : A.steps.length;
    const bits = [n ? 'Question ' + n + ' of ' + (A.q && A.q.max || A.nMax) : 'Hemy greets the guest', A.room ? 'Room ' + A.room : '', langName(A.lang)].filter(Boolean);
    setText($('#kicker'), bits.join('  ·  '), animate);
    setText($('#line'), A.q ? nbHyphen(A.q.text) : 'Hemy is choosing the first question…', animate);
    setText($('#sub'), '', false);
  } else if (A.mode === 'decided') {
    const d = A.decision;
    stage.dataset.outcome = d.outcome;
    const n = asked();
    setText($('#kicker'), [A.room ? 'Room ' + A.room : '', n + (n === 1 ? ' question' : ' questions'), langName(A.lang)].filter(Boolean).join('  ·  '), animate);
    setText($('#line'), TITLES[d.outcome] || humanise(d.outcome), animate);
    setText($('#sub'), decisionDetail(d), animate);
    if (!reducedMotion()) { band.classList.remove('is-flooded'); void band.offsetWidth; }
    if (d.outcome === 'FULL' || d.outcome === 'LIMITED') band.classList.add('is-flooded'); else band.classList.remove('is-flooded');
  }
}
function decisionDetail(d) {
  const parts = [];
  // the end only when it is the public 07:00 of a night key; any other end tells the departure day (night pass, S7)
  const seven = A.key && /T07:00/.test(String(A.key.valid_until || ''));
  if (d.outcome === 'FULL') parts.push(A.key ? 'Key until checkout' : 'The key goes to the door now');
  if (d.outcome === 'LIMITED') {
    parts.push(A.key ? (seven ? 'Door open until ' + whenText(A.key.valid_until, A.now) : 'Key until checkout') : 'Night key only');
    parts.push('“Was this you?” sent to the guest');
  }
  const caps = (d.caps || []).map(capText);
  if (d.outcome === 'HUMAN') {
    // the reason first (a cap, or where the evidence stopped), then what happens now
    const sc = typeof d.score_bits === 'number' ? d.score_bits : scoreAt(A.steps.length);
    if (caps.length) parts.push(...caps);
    else if (A.steps.length) parts.push(sc <= A.th.hum ? 'The answers fit a stranger better' : 'Reached ' + oddsText(sc) + '; a key needs ' + oddsText(A.th.lim));
    parts.push('A person takes over, never a plain no');
    return parts.join('  ·  ');
  }
  parts.push(...caps);
  return parts.join('  ·  ');
}

// ---------- Apertus jobs ----------
function renderJobs(fresh) {
  const box = clear($('#jobs'));
  if (A.mode === 'idle' || !A.jobs.length) {
    IDLE_JOBS.forEach((t) => box.append(el('li', { class: 'a-job is-old' }, el('span', { class: 'a-job-dot' }), el('span', { class: 'a-job-text', text: t }))));
    return;
  }
  A.jobs.slice(0, 4).forEach((j, k) => {
    const text = j.job === 'phrase' && A.lang ? 'Phrased it in ' + langName(A.lang) : (PORTER_JOBS[j.job] || humanise(j.job));
    const ms = typeof j.ms === 'number' ? (j.ms / 1000).toFixed(1) + ' s' : '';
    box.append(el('li', { class: 'a-job' + (k === 0 && fresh && !reducedMotion() ? ' is-new' : '') + (k > 0 ? ' is-old' : '') + (j.ok === false ? ' is-fallback' : '') },
      el('span', { class: 'a-job-dot' }),
      el('span', { class: 'a-job-text', text: j.ok === false ? text + ' (fallback)' : text }),
      el('span', { class: 'a-job-ms', text: ms })));
  });
}
function renderModel() {
  const h = A.health;
  let t = '';
  if (h) t = h.mode === 'replay' ? 'replay, no model' : (h.llm_ok === false ? 'not reachable, fallbacks on' : 'v1.5 8B, on this laptop');
  $('#model').textContent = t;
}

// ---------- hero figure ----------
function renderHero(bump) {
  const num = $('#hero-num'), cap = $('#hero-cap');
  if (A.mode === 'idle' || (A.mode === 'asking' && A.sealed)) {
    num.textContent = ''; cap.textContent = A.mode === 'idle' ? 'Every guest starts at 1×' : 'Shown after the decision';
    return;
  }
  if (!A.shown) { num.textContent = ''; cap.textContent = A.mode === 'decided' ? 'No answer was weighed' : ''; return; }
  const s = scoreAt(A.shown);
  num.textContent = oddsText(s);
  cap.textContent = s >= 0 ? 'more likely the guest than a stranger' : 'the answers fit a stranger better';
  if (bump && !reducedMotion()) { const h = $('#hero'); h.classList.remove('is-bump'); void h.offsetWidth; h.classList.add('is-bump'); }
}

// ---------- full redraw ----------
function domainFor() {
  let lo = -6, hi = 13;
  for (const s of A.steps) { lo = Math.min(lo, s.score - 0.8); hi = Math.max(hi, s.score + 0.8); }
  return { min: lo, max: hi };
}
function redraw() {
  A.dom = domainFor(); A.span = span();
  drawFrame(); placeMeter();
  clear(L.steps); clear(L.trace);
  if (A.mode !== 'idle') {
    drawStart();
    const visible = A.sealed && A.mode === 'asking' ? 0 : A.shown;
    for (let i = 1; i <= visible; i++) drawStep(i, false);
    for (let i = visible + 1; i <= A.steps.length; i++) drawTraceCell(i, false, false);
  } else {
    drawStart();
  }
  setMeter(A.mode === 'asking' && A.sealed ? 0 : scoreAt(A.shown), true);
  drawCursor(); drawOverlay(); renderHero(false);
}

// ---------- events ----------
function newSession(sid, d) {
  clearTimers();
  Object.assign(A, { sid, mode: 'asking', lang: d.lang || '', room: d.room_masked || '', nMax: d.n_max || 6, q: null, steps: [], shown: 0, decision: null, key: null, notice: null, jobs: [] });
  renderBand(true); renderJobs(false); redraw(); syncSeal();
}
function adopt(sid) { if (sid && sid !== A.sid) newSession(sid, {}); }

function onEvidence(d) {
  adopt(d.sid);
  if (d.remark) return;   // a typed remark scored as an answer (HEMY_REMARKS): not a question's step; the next step shows its score
  if (typeof d.full_at === 'number') A.th = { full: d.full_at, lim: d.limited_at, hum: d.human_at };
  const step = { n: d.n, family: d.family, result: d.result, delta: Number(d.delta_bits) || 0, score: Number(d.score_bits) || 0 };
  const idx = A.steps.findIndex((s) => s.n === step.n);
  if (idx >= 0) A.steps[idx] = step; else A.steps.push(step);
  const dom = domainFor();
  if (dom.min !== A.dom.min || dom.max !== A.dom.max || span() !== A.span) { redraw(); }
  if (A.sealed) { drawTraceCell(A.steps.length, false, true); return; }
  revealUpTo(A.steps.length, 0);
}
function revealUpTo(n, gap) {
  // draws steps shown+1..n, one after another (gap ms apart), moving the meter and the hero figure with them
  const start = A.shown;
  for (let i = start + 1; i <= n; i++) {
    const delay = (i - start - 1) * gap;
    const go = () => { A.shown = i; drawStep(i, true); setMeter(scoreAt(i)); renderHero(true); drawCursor(); };
    if (delay) later(go, delay); else go();
  }
  return Math.max(0, n - start) * gap;
}
function onDecision(d) {
  adopt(d.sid);
  const trace = Array.isArray(d.trace) ? d.trace : [];
  if (trace.length > A.steps.length) {
    // rebuild from the trace (page opened mid-session, or events missed)
    let s = 0;
    A.steps = trace.map((t, k) => { s = Math.round((s + (Number(t.delta_bits) || 0)) * 100) / 100; return { n: k + 1, family: t.family, result: t.result, delta: Number(t.delta_bits) || 0, score: s }; });
    if (typeof d.score_bits === 'number' && A.steps.length) A.steps[A.steps.length - 1].score = d.score_bits;
    A.shown = Math.min(A.shown, A.steps.length);
  }
  A.decision = d;
  syncSeal();
  const wasSealed = A.sealed && A.mode === 'asking';
  if (wasSealed) {
    clear(L.over);
    // unseal: trace cells turn from "answered" into right / wrong, the staircase replays
    clear(L.trace);
    for (let i = A.shown + 1; i <= A.steps.length; i++) drawTraceCell(i, false, false);
  }
  const t = revealUpTo(A.steps.length, reducedMotion() ? 0 : 620);
  later(() => { A.mode = 'decided'; drawCursor(); renderBand(true); renderHero(false); }, t + (t ? 500 : 0));
  later(goIdle, t + 45000);
}
function goIdle() { clearTimers(); A.mode = 'idle'; A.sid = null; A.steps = []; A.shown = 0; A.jobs = []; A.q = null; A.decision = null; renderBand(true); renderJobs(false); redraw(); syncSeal(); }

stream({
  // the greeting's porter event comes just before session_started: keep what that session already has
  session_started: (d) => {
    if (d.sid && d.sid === A.sid) { Object.assign(A, { lang: d.lang || A.lang, room: d.room_masked || A.room, nMax: d.n_max || A.nMax }); renderBand(true); }
    else newSession(d.sid, d);
  },
  question: (d) => { adopt(d.sid); A.q = d; if (A.mode !== 'asking') A.mode = 'asking'; if (span() !== A.span) redraw(); renderBand(true); },
  // only jobs for a lost-key session (the morning report and hotel questions carry no sid)
  porter: (d) => { if (!d.sid || d.job === 'report') return; if (A.mode === 'idle') newSession(d.sid, {}); else adopt(d.sid); A.jobs.unshift(d); A.jobs = A.jobs.slice(0, 8); renderJobs(true); },
  evidence: onEvidence,
  decision: onDecision,
  key_issued: (d) => { if (A.decision && (!d.outcome || d.outcome === A.decision.outcome)) { A.key = d; if (A.mode === 'decided') renderBand(false); } else A.key = d; },
  notice: (d) => { A.notice = d; },
});

// ---------- sealed switch ----------
const sealBtn = $('#seal');
// the pill is the presenter's switch (S key) and shows the state: Sealed while Hemy asks, Unsealed once Hemy has decided
function syncSeal() {
  const open = A.sealed && !!A.decision && A.mode !== 'idle';
  sealBtn.setAttribute('aria-pressed', String(A.sealed));
  sealBtn.dataset.open = open ? '1' : '';
  $('#seal-text').textContent = !A.sealed ? 'Live' : open ? 'Unsealed' : 'Sealed';
}
function setSealed(on) {
  A.sealed = on;
  syncSeal();
  if (A.mode === 'asking') {
    if (on) { A.shown = 0; }
    redraw();
    if (!on) revealUpTo(A.steps.length, 260);
  }
}
sealBtn.addEventListener('click', () => setSealed(!A.sealed));
document.addEventListener('keydown', (e) => { if (e.key === 's' || e.key === 'S') setSealed(!A.sealed); });

// ---------- clock + health ----------
async function tickClock() { try { const c = await api('/api/clock', undefined, { timeoutMs: 6000 }); A.now = c.now; $('#clock').textContent = hm(c.now); } catch (e) { /* keep */ } }
async function tickHealth() { try { A.health = await api('/api/health', undefined, { timeoutMs: 6000 }); } catch (e) { A.health = null; } renderModel(); }

setSealed(A.sealed);
renderBand(false); renderJobs(false); redraw();
replayBadge(); tickClock(); tickHealth();
setInterval(tickClock, 30000); setInterval(tickHealth, 30000);
