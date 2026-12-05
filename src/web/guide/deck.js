// Hemy guided deck: a copy of the stage deck's shell (src/web/stage/deck.js, Sat 5 Dec 05:45) with Hemy as the guide.
// Changes against the stage shell are marked "guide:". The guide layer itself (Hemy, the bubble, the tour bar) is in
// guide.js. Plain ES module, no build step, no CDN, Chrome 106-safe (docs/CONTRACT.md section 10).
//
//   index.html               present: for the stage; one short line per step in Hemy's bubble (the captain talks)
//   index.html?tour=1        tour: for one person alone; Next/Back on screen, the full explanation, optional voice
//
//   index.html               present: one 1920 x 1080 stage, letterboxed, keyboard / touch / URL hash per slide
//   index.html?print=1       every slide in its static print state, one per page (pitch/tools/export_pdf.sh)
//   index.html?notes=1       the speaker-notes window (N opens it; it follows the deck over a BroadcastChannel)
//   index.html?sheet=1       the component sheet for slide builders (not part of the deck)
//   flags: ?sim=1 (behave as if there is no backend), ?auto=1 (ctx.auto), ?numbers=1 (slide numbers in the footer),
//          ?motion=0 (no motion), ?only=3,5 (print a subset)

import REGISTRY from './slides/registry.js';
import * as G from './guide.js';

const W = 1920;
const H = 1080;
const Q = new URLSearchParams(location.search);
const flag = (k) => Q.has(k) && !/^(0|false|no|off)$/i.test(Q.get(k) || '1');
const MODE = flag('print') ? 'print' : flag('notes') ? 'notes' : flag('sheet') ? 'sheet' : 'present';
const PRINT = MODE === 'print';
const TOUR = MODE === 'present' && flag('tour');   // guide: the tour way of running the same slides
// Reduced motion: ?motion=0, the system setting, or M in the deck (kept for this tab in sessionStorage).
const motionPref = (() => { try { return sessionStorage.getItem('hemy-guide-motion'); } catch (e) { return null; } })();
let REDUCED = Q.get('motion') === '0' || motionPref === 'off' ||
  (motionPref !== 'on' && typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches);
const FORCE_SIM = flag('sim');
const AUTO = flag('auto');
// guide: the 5-minute path (?short=1, stage only): Next and Back pass over the guide steps marked `short: false`
const SHORT = !TOUR && flag('short');
const NUMBERS = flag('numbers');
const BASE = new URL('./', import.meta.url);          // the stage folder, wherever it is served from
const BUST = String(Date.now());
const CHANNEL = 'hemy-guide';
const RESULT_URLS = ['data/results.json', '../stage/data/results.json'];   // guide: its own copy (pitch/tools/guide_sync.sh), else the stage's (sync_results.sh)
const FRI_URL = 'data/results-fri.json';   // guide: Friday evening's merged results (pitch/tools/guide_sync.sh), for the before/after graphs
const LIVE_EVENTS = ['session_started', 'question', 'evidence', 'decision', 'key_issued', 'checkin', 'notice', 'porter', 'handover', 'call'];
const CUES_URL = 'assets/script-cues.json';     // pitch/tools/sync_script.py: SCRIPT.md, one cue per build step
const RULES_URL = '../stage/assets/engine-rules.json';   // pitch/tools/sync_engine.py: the stop rules and weights read from src/hemy (the stage's copy)
const PENDING_TEXT = 'measured tonight / pending';
const STATUS_WORDS = {
  measured: 'Measured by us',
  'not-blind': 'Measured by us, not blind',
  'measured-not-blind': 'Measured by us, not blind',
  estimate: 'Estimate',
  assumption: 'Assumption',
  simulation: 'Simulation, not blind',
  pending: 'Measured tonight / pending',
  research: 'Published research',
  quote: "Helbling's words",
  illustrative: 'Illustrative',
  example: 'Example',
};

const state = {
  slides: [], cur: -1, live: false, health: null, results: null, resultsMeta: { url: null, generated_at: null, loadedAt: null },
  black: false, overlay: false, grid: false, timerStart: null, chan: null, notesWin: null,
  step: 0, cues: null, rules: null, overview: false, ovSel: 0,
};

// The spoken cues per build step (assets/script-cues.json, made from pitch/SCRIPT.md) and the engine's rules
// (assets/engine-rules.json, made from src/hemy). Both are optional: without them the deck runs as before.
async function loadCues() {
  // guide: the cues come from each slide's own `guide` steps (what Hemy says, and what the captain says), not SCRIPT.md
  state.cues = null;
  return state.cues;
}
async function loadRules() {
  try { state.rules = await fetchJSON(new URL(RULES_URL + '?t=' + Date.now(), BASE).href, 3000); } catch (e) { state.rules = null; }
  return state.rules;
}
function cuesFor(n) {
  const s = state.slides[n - 1];
  const g = s && s.impl && Array.isArray(s.impl.guide) ? s.impl.guide : null;
  if (!g) return null;
  return {
    steps: g.map((st) => ({ act: 'Hemy: ' + G.lineOf(st.line, s.ctx || null) + (st.keys ? '  [' + st.keys + ']' : ''), say: [].concat(st.say || []).map((x) => G.lineOf(x, s.ctx || null)) })),
    add7: [].concat((s.impl.add7) || []),
    keys: s.impl.keys || '',
  };
}
// how many Next presses the slide consumes before the deck moves on (from its cues, else unknown)
function stepTotal(s) {
  if (!s) return null;
  if (Array.isArray(s.impl.guide)) return Math.max(0, s.impl.guide.length - 1);
  if (typeof s.impl.stepCount === 'number') return s.impl.stepCount;
  const c = cuesFor(s.n);
  return c ? Math.max(0, c.steps.length - 1) : null;
}

// ------------------------------------------------------------------------------------------------ small helpers
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const raf2 = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r())));
function withTimeout(p, ms) { return Promise.race([p, sleep(ms).then(() => 'timeout')]); }

// h('div', { class: 'x', text: 'y', dataset: {...}, style: {...}, onclick: fn }, ...children). Text goes in as text, never HTML.
export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  if (attrs) {
    for (const k of Object.keys(attrs)) {
      const v = attrs[k];
      if (v == null || v === false) continue;
      if (k === 'class' || k === 'className') el.className = v;
      else if (k === 'text') el.textContent = String(v);
      else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
      else if (k === 'dataset') { for (const d of Object.keys(v)) if (v[d] != null) el.dataset[d] = v[d]; }   // no data-x="null"
      else if (k.slice(0, 2) === 'on' && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : String(v));
    }
  }
  appendKids(el, kids);
  return el;
}
function appendKids(el, kids) {
  for (const kid of kids) {
    if (kid == null || kid === false) continue;
    if (Array.isArray(kid)) appendKids(el, kid);
    else el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
}
const SVGNS = 'http://www.w3.org/2000/svg';
export function svg(tag, attrs, ...kids) {
  const el = document.createElementNS(SVGNS, tag);
  if (attrs) for (const k of Object.keys(attrs)) { if (attrs[k] != null && attrs[k] !== false) el.setAttribute(k, String(attrs[k])); }
  appendKids(el, kids);
  return el;
}

// Join the last two words with a no-break space, so a headline never ends on one short word (no text-wrap: balance on 106).
export function noOrphan(s) {
  const t = String(s == null ? '' : s);
  const m = t.match(/^([\s\S]*\S)\s+(\S{1,14})\s*$/);
  return m && m[1].indexOf(' ') >= 0 ? m[1] + ' ' + m[2] : t;
}
// Text with hand-set breaks ("\n") into nodes; the last line gets noOrphan.
function linesInto(el, text) {
  const lines = String(text == null ? '' : text).split('\n');
  lines.forEach((ln, i) => {
    if (i) el.append(document.createElement('br'));
    el.append(document.createTextNode(i === lines.length - 1 ? noOrphan(ln) : ln));
  });
  return el;
}

export function getPath(obj, path, fallback) {
  if (obj == null || path == null || path === '') return fallback;
  const parts = Array.isArray(path) ? path : String(path).split('.');
  let cur = obj;
  for (const p of parts) {
    if (cur == null || typeof cur !== 'object' || !(p in cur)) return fallback;
    cur = cur[p];
  }
  return cur === undefined ? fallback : cur;
}

export function maskRoom(room) {
  const r = String(room == null ? '' : room).trim();
  if (!r) return '•••';
  if (r.indexOf('•') >= 0) return r;
  return r.slice(0, 1) + '••';          // the engine's own mask (engine.py mask_room)
}
// The beamer never shows a room number: every `room` in an event becomes `room_masked`.
function sanitize(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) return data;
  const d = Object.assign({}, data);
  if ('room' in d) { if (!d.room_masked) d.room_masked = maskRoom(d.room); delete d.room; }
  for (const k of Object.keys(d)) {
    const v = d[k];
    if (v && typeof v === 'object' && !Array.isArray(v) && 'room' in v) {
      const c = Object.assign({}, v);
      if (!c.room_masked) c.room_masked = maskRoom(c.room);
      delete c.room;
      d[k] = c;
    }
  }
  return d;
}

async function fetchJSON(url, ms = 4000, init = {}) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), ms);
  try {
    const r = await fetch(url, Object.assign({ cache: 'no-store', signal: ctrl.signal }, init));
    const data = await r.json().catch(() => null);
    if (!r.ok) { const e = new Error((data && data.message) || ('HTTP ' + r.status + ' ' + url)); e.status = r.status; e.data = data; throw e; }
    return data;
  } finally { clearTimeout(t); }
}

// Same-origin API call (the backend serves the stage at /static/stage/). Rejects at once when there is no backend.
async function api(path, body, opts = {}) {
  if (!state.live && !opts.force) throw new Error('no backend (simulation mode)');
  const init = { method: body === undefined ? 'GET' : 'POST', headers: {} };
  if (body !== undefined) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
  return fetchJSON(path, opts.timeoutMs || 8000, init);
}

function toast(msg) {
  const t = document.getElementById('deck-toast');
  if (!t || PRINT) return;
  t.textContent = msg;
  t.classList.add('on');
  clearTimeout(toast.t);
  toast.t = setTimeout(() => t.classList.remove('on'), 1800);
}

// ------------------------------------------------------------------------------------------------ results.json
function normalizeResults(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const out = Object.assign({}, raw);
  const secs = raw.sections;
  if (secs && typeof secs === 'object' && !Array.isArray(secs)) {
    for (const k of Object.keys(secs)) if (!(k in out)) out[k] = secs[k];
  }
  return out;
}
async function loadResults() {
  for (const u of RESULT_URLS) {
    const url = new URL(u, BASE);
    url.searchParams.set('t', String(Date.now()));
    try {
      const raw = await fetchJSON(url.href, 4000);
      if (raw && typeof raw === 'object') {
        state.results = normalizeResults(raw);
        state.resultsMeta = { url: u, generated_at: raw.generated_at || null, synced_at: (raw.guide_sync && raw.guide_sync.at) || null, loadedAt: new Date().toISOString() };   // guide: the sync time too
        return state.results;
      }
    } catch (e) { /* try the next place */ }
  }
  state.results = null;
  state.resultsMeta = { url: null, generated_at: null, loadedAt: new Date().toISOString() };
  return null;
}
// guide: Friday evening's results (optional), for the graphs that put Friday's build beside this morning's
async function loadFri() {
  try {
    const url = new URL(FRI_URL, BASE); url.searchParams.set('t', String(Date.now()));
    const raw = await fetchJSON(url.href, 4000);
    state.fri = normalizeResults(raw);
  } catch (e) { state.fri = null; }
  return state.fri;
}

// ------------------------------------------------------------------------------------------------ backend: health and the live event bus
async function probe() {
  if (FORCE_SIM || PRINT) { state.live = false; state.health = null; return false; }
  try {
    const hh = await fetchJSON('/api/health', 1500);
    state.health = hh && typeof hh === 'object' ? hh : null;
    state.live = !!(hh && hh.ok);
  } catch (e) { state.live = false; state.health = null; }
  if (state.live) bus.start();
  return state.live;
}

const bus = {
  es: null, buf: [], subs: new Set(), names: new Set(), started: false,
  start() {
    if (this.started || !state.live || typeof EventSource !== 'function') return;
    this.started = true;
    // what happened before the deck opened (slide 4 lights from slide 3's session): /api/events/recent
    fetchJSON('/api/events/recent?limit=200', 2500).then((d) => {
      const list = (d && d.events) || [];
      const fresh = this.buf.slice();
      this.buf = [];
      for (const e of list) this.push(e.event, e.data, null, false);
      for (const e of fresh) this.buf.push(e);
    }).catch(() => {});
    this.es = new EventSource('/api/stream');
    LIVE_EVENTS.forEach((n) => this.listen(n));
    this.subs.forEach((hs) => Object.keys(hs).forEach((n) => this.listen(n)));
  },
  listen(name) {
    if (!this.es || name === '*' || this.names.has(name)) return;
    this.names.add(name);
    this.es.addEventListener(name, (ev) => {
      let data = null;
      try { data = JSON.parse(ev.data); } catch (e) { data = ev.data; }
      this.push(name, data, Date.now(), true);
    });
  },
  push(name, data, at, deliver) {
    const ev = { event: name, data: sanitize(data), at };
    this.buf.push(ev);
    if (this.buf.length > 400) this.buf.shift();
    if (deliver) this.subs.forEach((hs) => deliverTo(hs, ev));
  },
  subscribe(handlers, opts = {}) {
    if (!state.live || PRINT) return () => {};
    Object.keys(handlers).forEach((n) => this.listen(n));
    if (opts.buffered) this.buf.forEach((ev) => deliverTo(handlers, ev));
    this.subs.add(handlers);
    return () => this.subs.delete(handlers);
  },
};
function deliverTo(handlers, ev) {
  const fn = handlers[ev.event] || handlers['*'];
  if (typeof fn !== 'function') return;
  try { fn(ev.data, ev); } catch (e) { console.error('stage handler', ev.event, e); }
}

// Play a recorded event log through the same handlers as the live stream. events: [{event, data, t (ms from start) | ts (ISO)}].
// In print mode every event is delivered at once, so the slide shows the final state.
function replay(events, handlers, opts = {}, cleanups) {
  const list = (Array.isArray(events) ? events : []).map((e, i) => ({
    event: e.event || e.name || e.type, data: sanitize(e.data || e.payload || {}), t: e.t, ts: e.ts, i,
  }));
  const t0 = list.length && list[0].ts ? Date.parse(list[0].ts) : NaN;
  const gap = opts.gap || 900;
  list.forEach((e, i) => {
    if (typeof e.t === 'number') return;
    const ms = e.ts && !isNaN(t0) ? Date.parse(e.ts) - t0 : NaN;
    e.t = isNaN(ms) ? i * gap : ms;
  });
  const speed = opts.speed || 1;
  const timers = [];
  let stopped = false;
  const ctl = { stop() { stopped = true; timers.forEach(clearTimeout); }, done: null };
  if (PRINT || opts.instant || REDUCED && opts.instantWhenReduced) {
    list.forEach((e) => deliverTo(handlers, { event: e.event, data: e.data, at: null }));
    ctl.done = Promise.resolve();
    return ctl;
  }
  ctl.done = new Promise((resolve) => {
    if (!list.length) { resolve(); return; }
    const start = opts.delay || 0;
    list.forEach((e, k) => {
      timers.push(setTimeout(() => {
        if (stopped) return;
        deliverTo(handlers, { event: e.event, data: e.data, at: Date.now() });
        if (k === list.length - 1) resolve();
      }, start + e.t / speed));
    });
  });
  if (cleanups) cleanups.push(() => ctl.stop());
  return ctl;
}

// ------------------------------------------------------------------------------------------------ Hemy (shared adapter, CONTRACT section 11)
let charMod = null;
function characterModule() {
  if (!charMod) charMod = import(new URL('../shared/character.js', BASE).href).catch(() => null);
  return charMod;
}
async function mountHemy(host, opts = {}) {
  host.classList.add('hemy');
  const mod = await characterModule();
  if (mod && typeof mod.mountCharacter === 'function') {
    try { return await mod.mountCharacter(host, opts); } catch (e) { console.warn('Hemy adapter failed, deck placeholder', e); host.textContent = ''; }
  }
  return placeholderHemy(host, opts);
}
// Only when the shared adapter cannot be imported (the stage served on its own): the black card with two pill eyes.
function placeholderHemy(host, opts) {
  const root = h('div', { class: 'hemy-ph', dataset: { state: opts.state || 'idle' } }, h('div', { class: 'hemy-ph-card' }, h('div', { class: 'hemy-ph-eyes' }, h('i'), h('i'))));
  host.append(root);
  const api = {
    format: 'deck-placeholder', name: 'Hemy', aspect: 1 / 1.585, state: opts.state || 'idle',
    setState(s) { api.state = s; root.dataset.state = s; return Promise.resolve(); },
    play() { return Promise.resolve(); }, setSpeaking() {}, lookAt() {}, setNight() {}, setPlacement() {}, setVisible(on) { root.style.opacity = on ? '' : '0'; },
    destroy() { root.remove(); },
  };
  return api;
}

// ------------------------------------------------------------------------------------------------ components (ctx.ui)
// 1. headline + subline: the slide's claim in plain words. text may carry "\n" for a hand-set break.
function headline(opts) {
  const o = typeof opts === 'string' ? { text: opts } : (opts || {});
  const box = h('div', { class: 'hl' + (o.class ? ' ' + o.class : '') });
  box.append(linesInto(h(o.tag || 'h1', { class: 'hl-h' }), o.text));
  if (o.sub) box.append(linesInto(h('p', { class: 'hl-sub' }), o.sub));
  return box;
}

// 2. big number: one figure, its label and its status. Bind it to results.json with `bind` (never type a measured value in);
//    a missing key prints "measured tonight / pending".
//    bigNumber({ bind: 'redteam.metrics.x.k', format: v => ..., label, status: 'not-blind', size: 'xl'|'l', pre, unit, accent })
//    bigNumber({ value: '300', pre: 'CHF', label: 'per room per month, 20 rooms, wages alone', status: 'estimate' })
function bigNumber(o = {}) {
  let v = o.value;
  if (o.bind) v = getPath(state.results, o.bind);
  if (v != null && typeof o.format === 'function') { try { v = o.format(v, state.results); } catch (e) { v = null; } }
  const pending = v == null || v === '' || (typeof v === 'number' && !isFinite(v));
  const cls = ['bn'];
  if (o.size === 'l') cls.push('size-l');
  if (o.accent && !pending) cls.push('is-accent');
  if (pending) cls.push('is-pending');
  if (o.class) cls.push(o.class);
  const box = h('div', { class: cls.join(' '), dataset: { bind: o.bind || null, facts: o.facts ? [].concat(o.facts).join(' ') : null } });
  const num = h('div', { class: 'bn-num' });
  if (pending) num.append(pendingTag(o.pendingText));
  else {
    if (o.pre) num.append(h('span', { class: 'bn-pre', text: o.pre }));
    num.append(document.createTextNode(String(v)));
    if (o.unit) num.append(h('span', { class: 'bn-unit', text: o.unit }));
  }
  box.append(num);
  if (o.label) box.append(linesInto(h('div', { class: 'bn-label' }), o.label));
  const st = pending ? null : statusWords(o.status);
  if (st) box.append(h('div', { class: 'bn-status', text: st }));
  return box;
}
function statusWords(s) {
  if (!s) return '';
  return STATUS_WORDS[s] || String(s);
}
function pendingTag(text) { return h('span', { class: 'pending', text: text || PENDING_TEXT }); }

// 3. source line: where a number or a quote comes from. items: 'text' | { text, facts: ['A3'] } | [...].
//    FACTS IDs go to the notes window, not onto the slide. label: 'Source' (default), 'Sources', or false.
function source(items, o = {}) {
  const list = (Array.isArray(items) ? items : [items]).filter((x) => x != null && x !== '');
  const texts = list.map((x) => (typeof x === 'string' ? x : x.text)).filter(Boolean);
  const facts = [];
  list.forEach((x) => { if (x && typeof x === 'object' && x.facts) [].concat(x.facts).forEach((f) => facts.push(f)); });
  if (o.facts) [].concat(o.facts).forEach((f) => facts.push(f));
  const p = h('p', { class: 'src' + (o.class ? ' ' + o.class : ''), dataset: { facts: facts.length ? facts.join(' ') : null } });
  const label = o.label === undefined ? (texts.length > 1 ? 'Sources' : 'Source') : o.label;
  if (label) p.append(h('span', { class: 'src-k', text: label + ': ' }));
  p.append(document.createTextNode(noOrphan(texts.join('; '))));
  return p;
}

// Live / Replay / Simulation, on every live element. 'auto' = Live only when the backend answers and runs the model
// (/api/health mode "live"); a backend in replay mode, or no backend at all, reads Replay.
function isLiveRun() { return !!(state.live && !(state.health && state.health.mode === 'replay')); }
function badge(kind = 'auto', text) {
  const k = kind === 'auto' ? (isLiveRun() ? 'live' : 'replay') : kind;
  const words = { live: 'Live', replay: 'Replay', simulation: 'Simulation', recorded: 'Recorded', local: 'Local' };
  const b = h('span', { class: 'badge is-' + k }, k === 'live' ? h('i') : null, text || words[k] || String(k));
  return b;
}

// The key card (ID-1 portrait), the recurring object. keycard({ w: 400, label: 'Tonight only, until', value: '07:00',
//   sub: 'Saturday 5 December', foot: 'Room', dots: 3, room: false, brand: 'Hotel Apertus Basel', nfc: true })
// No brand by default (final assembly, Fri evening): "Apertus" on a key card read as "the model holds the key", the
// opposite of the deck's claim. Pass brand only where it names the hotel or the card's job ("Evidence").
function keycard(o = {}) {
  const card = h('div', { class: 'kc' + (o.class ? ' ' + o.class : '') });
  card.style.setProperty('--w', (o.w || 400) + 'px');
  const top = h('div', { class: 'kc-top' }, h('div', { class: 'kc-mark' }, h('i'), o.brand ? h('b', { text: o.brand }) : null));
  if (o.nfc !== false) top.append(svg('svg', { class: 'kc-nfc', viewBox: '0 0 24 24', 'aria-hidden': 'true' },
    svg('path', { d: 'M7 8.5a5 5 0 0 1 0 7' }), svg('path', { d: 'M10.8 5.8a8.6 8.6 0 0 1 0 12.4' }), svg('path', { d: 'M14.6 3a12.6 12.6 0 0 1 0 18' })));
  card.append(top);
  if (o.label) card.append(h('div', { class: 'kc-label', text: o.label }));
  if (o.value != null) card.append(h('div', { class: 'kc-value' + (o.room ? ' is-room' : ''), text: String(o.value) }));
  if (o.sub) card.append(h('div', { class: 'kc-sub', text: o.sub }));
  if (o.foot || o.dots) {
    const foot = h('div', { class: 'kc-foot' }, h('span', { text: o.foot || '' }));
    if (o.dots) { const d = h('span', { class: 'kc-dots' }); for (let i = 0; i < o.dots; i++) d.append(h('i')); foot.append(d); }
    card.append(foot);
  }
  return card;
}

function picto(id, size = 64, cls) {
  const s = svg('svg', { class: 'pg' + (cls ? ' ' + cls : ''), viewBox: id === 'p-nfc' ? '0 0 24 24' : '0 0 48 48', width: size, height: size, 'aria-hidden': 'true' });
  const use = svg('use', { href: '#' + id });
  use.setAttributeNS('http://www.w3.org/1999/xlink', 'xlink:href', '#' + id);
  s.append(use);
  return s;
}

// Layouts. split(el, { split: 864 }) -> { field, work }: the field (picture) left, the work column (words) right.
function split(el, o = {}) {
  const sec = el.closest('.slide');
  if (sec) { sec.dataset.layout = 'split'; if (o.split) sec.style.setProperty('--split', typeof o.split === 'number' ? o.split + 'px' : o.split); }
  const field = h('div', { class: 'field' });
  const work = h('div', { class: 'work' });
  el.append(h('div', { class: 'lay-split' }, field, work));
  return { field, work };
}
function full(el) {
  const sec = el.closest('.slide');
  if (sec) sec.dataset.layout = 'full';
  const box = h('div', { class: 'lay-full' });
  el.append(box);
  return { box };
}
function placeholder(text) { return h('div', { class: 'ph', text: text || 'Picture' }); }
// The stub every placeholder slide uses: picture note in the field, the headline in the work column.
function stub(el, o = {}) {
  const { field, work } = split(el);
  field.append(placeholder(o.picture));
  if (o.clock) work.append(h('div', { class: 't-xl', text: o.clock, style: { marginBottom: '40px', marginLeft: '-0.04em' } }));
  if (o.badge) work.append(h('div', { style: { marginBottom: '28px' } }, badge(o.badge)));
  work.append(headline({ text: o.headline, sub: o.sub }));
  return { field, work };
}

export const ui = { h, svg, noOrphan, headline, bigNumber, source, pending: pendingTag, badge, keycard, picto, split, full, placeholder, stub, maskRoom };

// ------------------------------------------------------------------------------------------------ slides: load, build, mount
function describe(mod, stem, i, err) {
  const impl = mod && mod.default && typeof mod.default === 'object' ? mod.default : (mod || {});
  const get = (k) => (impl && impl[k] !== undefined ? impl[k] : (mod ? mod[k] : undefined));
  return {
    stem, i, n: i + 1, impl, error: err || null,
    key: get('key') || stem.replace(/^\d+-/, ''), title: get('title') || stem, notes: get('notes') || '',
    corner: get('corner'), palette: get('palette') || 'night', layout: get('layout') || 'split', split: get('split'),
    mark: get('mark'), source: get('source'), facts: get('facts') || [], seconds: get('seconds') || null,
    css: get('css'), keep: !!get('keep'),
    section: null, body: null, ctx: null, cleanup: null, chrome: null, stepper: null,
  };
}
async function loadSlides(registry = REGISTRY) {
  return Promise.all(registry.map(async (stem, i) => {
    try {
      const mod = await import(new URL('slides/' + stem + '.js?v=' + BUST, BASE).href);
      return describe(mod, stem, i, null);
    } catch (e) {
      console.error('slide failed to load', stem, e);
      return describe(null, stem, i, e);
    }
  }));
}
function loadSlideCss(slides) {
  return Promise.all(slides.map((s) => {
    if (!s.css) return null;
    const href = typeof s.css === 'string' ? new URL(s.css, new URL('slides/' + s.stem + '.js', BASE)).href : new URL('slides/' + s.stem + '.css?v=' + BUST, BASE).href;
    return new Promise((resolve) => {
      const l = h('link', { rel: 'stylesheet', href, dataset: { slide: s.stem } });
      l.onload = () => resolve(true);
      l.onerror = () => { console.warn('slide css missing', href); resolve(false); };
      document.head.append(l);
    });
  }));
}

function setMark(el, m) {
  el.textContent = '';
  if (m === false || m === null) { el.hidden = true; return; }
  el.hidden = false;
  const text = typeof m === 'string' ? m : (m && (m.brand + (m.text || ''))) || 'Hemy';
  const cut = text.indexOf(' · ');
  const brand = typeof m === 'object' && m && m.brand ? m.brand : (cut > 0 ? text.slice(0, cut) : text);
  const rest = text.slice(brand.length);
  el.append(h('i'), h('span', null, h('b', { text: brand }), rest));
}
function buildChrome(s) {
  const mark = h('div', { class: 'chrome-mark' });
  setMark(mark, s.mark === undefined ? 'Hemy' : s.mark);
  const corner = h('div', { class: 'chrome-corner' });
  const src = h('div', { class: 'chrome-src' });
  const num = h('span', { class: 'chrome-num', text: String(s.n) });
  const el = h('div', { class: 'chrome' }, mark, corner, h('div', { class: 'chrome-foot' }, src, num));
  const api = {
    el,
    setCorner(t) { corner.textContent = t == null ? '' : String(t); corner.hidden = !corner.textContent; },
    setSource(items, o) { src.textContent = ''; if (items != null && items !== '' && !(Array.isArray(items) && !items.length)) src.append(items instanceof Node ? items : source(items, o)); },
    setMark(m) { setMark(mark, m); },
  };
  api.setCorner(s.corner);
  if (s.source) api.setSource(s.source);
  return api;
}
function buildSection(s) {
  const sec = h('section', { class: 'slide', 'aria-label': s.title, dataset: { slide: s.stem, key: s.key, palette: s.palette, layout: s.layout } });
  if (s.split) sec.style.setProperty('--split', typeof s.split === 'number' ? s.split + 'px' : s.split);
  const body = h('div', { class: 'slide-body' });
  const chrome = buildChrome(s);
  sec.append(body, chrome.el);
  return { sec, body, chrome };
}

function showError(body, s, err) {
  const msg = 'Slide ' + s.n + ' (' + s.stem + '): ' + (err && (err.stack || err.message) ? String(err.message || err) : String(err));
  body.append(h('div', { class: 'deck-error', text: msg }));
  console.error(msg, err);
}

// Builds: reveal(elements) hides all but `initial`, shows one more per next(). In print mode, or when the slide is
// entered backwards, everything shows. ctx.steps(controller) lets the deck's next/prev drive it.
function reveal(items, o = {}, ctx) {
  // an item is one element, or an array of elements that appear together (one build step)
  const els = Array.prototype.slice.call(items || []).filter((x) => x && (!Array.isArray(x) || x.some(Boolean)));
  const each = (x, fn) => { if (Array.isArray(x)) x.forEach((e) => { if (e) fn(e); }); else fn(x); };
  const showAll = PRINT || (ctx && ctx.direction < 0) || o.all;
  let shown = showAll ? els.length : Math.max(0, Math.min(els.length, o.initial || 0));
  els.forEach((x, i) => each(x, (e) => { e.classList.add('rv'); e.classList.toggle('rv-hidden', i >= shown); }));
  const fire = () => { if (typeof o.onChange === 'function') try { o.onChange(shown, els); } catch (e) { console.error(e); } };
  return {
    get shown() { return shown; }, get count() { return els.length; },
    next() { if (shown >= els.length) return false; each(els[shown], (e) => e.classList.remove('rv-hidden')); shown++; fire(); return true; },
    prev() { if (shown <= (o.initial || 0)) return false; shown--; each(els[shown], (e) => e.classList.add('rv-hidden')); fire(); return true; },
    all() { els.forEach((x) => each(x, (e) => e.classList.remove('rv-hidden'))); shown = els.length; fire(); },
  };
}

function makeCtx(s, sec, body, chrome, direction) {
  const cleanups = [];
  const waits = [];
  const ctx = {
    mode: PRINT ? 'print' : 'present',
    get live() { return state.live; },
    get health() { return state.health; },
    get liveRun() { return isLiveRun(); },          // backend answers and is not in replay mode
    get results() { return state.results; },
    get resultsMeta() { return state.resultsMeta; },
    get rules() { return state.rules; },             // assets/engine-rules.json (stop rules and weights from src/hemy), or null
    reducedMotion: REDUCED,
    motion: !REDUCED && !PRINT,
    auto: AUTO,
    direction,
    index: s.i, n: s.n, total: state.slides.length, key: s.key, title: s.title, stem: s.stem,
    section: sec,
    get(path, fallback) { return getPath(state.results, path, fallback); },
    fri(path, fallback) { return getPath(state.fri, path, fallback); },     // guide: Friday evening's results.json
    get hasFri() { return !!state.fri; },
    tour: TOUR,                                                             // guide: the tour way of running
    get guideStep() { return s.gk || 0; },
    hemyApi() { return G.hemy(); },
    say(text, o) { G.say(text, o); },                                       // guide: a line from a click (tour and present)
    focus(sel) { G.focus(sec, sel); },
    guideAway(on) { G.away(on); },
    reloadResults() { return loadResults(); },
    stream(handlers, o) { const close = bus.subscribe(handlers || {}, o); cleanups.push(close); return close; },
    events(filter) { return bus.buf.filter((e) => !filter || (typeof filter === 'function' ? filter(e) : e.event === filter)); },
    replay(events, handlers, o) { return replay(events, handlers || {}, o || {}, cleanups); },
    api(path, b, o) { return api(path, b, o); },
    probe() { return probe(); },
    url(rel) { return new URL(rel, BASE).href; },
    fetchJSON(rel, ms) { const u = new URL(rel, BASE); u.searchParams.set('t', String(Date.now())); return fetchJSON(u.href, ms || 5000); },
    hemy(host, o) { const p = mountHemy(host, o || {}).then((hm) => { cleanups.push(() => { try { hm.destroy(); } catch (e) { /* gone */ } }); return hm; }); waits.push(p); return p; },
    after(ms, fn) { if (PRINT) return null; const t = setTimeout(fn, ms); cleanups.push(() => clearTimeout(t)); return t; },
    every(ms, fn) { if (PRINT) return null; const t = setInterval(fn, ms); cleanups.push(() => clearInterval(t)); return t; },
    animate(el, frames, o) { if (PRINT || REDUCED || !el || !el.animate) return null; const a = el.animate(frames, o); cleanups.push(() => { try { a.cancel(); } catch (e) { /* done */ } }); return a; },
    listen(target, type, fn, o) { target.addEventListener(type, fn, o); cleanups.push(() => target.removeEventListener(type, fn, o)); },
    onCleanup(fn) { cleanups.push(fn); },
    onLive(fn) { const f = (e) => fn(e.detail); window.addEventListener('deck:live', f); cleanups.push(() => window.removeEventListener('deck:live', f)); },
    wait(p) { waits.push(Promise.resolve(p)); return p; },
    setSource(items, o) { chrome.setSource(items, o); },
    setCorner(t) { chrome.setCorner(t); },
    setMark(m) { chrome.setMark(m); },
    setPalette(p) { sec.dataset.palette = p; broadcast(); },     // instant, never animated (STORY section 3)
    presenter(text) { sec.dataset.presenter = text || ''; broadcast(); },   // a line for the presenter view only, never the beamer
    get stepIndex() { return state.step; },
    reveal(items, o) { return reveal(items, o, ctx); },
    steps(controller) { s.stepper = controller; return controller; },
    nav: { next: () => next(), prev: () => prev(), go: (i) => show(i, 0), first: () => show(0, -1), last: () => show(state.slides.length - 1, 1) },
    ui,
  };
  return { ctx, waits, cleanup() { s.stepper = null; while (cleanups.length) { try { cleanups.pop()(); } catch (e) { console.error(e); } } } };
}

function mountSlide(s, direction, parent) {
  const { sec, body, chrome } = buildSection(s);
  s.section = sec; s.body = body; s.chrome = chrome;
  (parent || document.getElementById('stage')).append(sec);
  if (s.error) { showError(body, s, s.error); return Promise.resolve(); }
  const made = makeCtx(s, sec, body, chrome, direction);
  s.ctx = made.ctx; s.cleanup = made.cleanup;
  const fn = PRINT && typeof s.impl.print === 'function' ? s.impl.print : s.impl.mount;
  if (typeof fn !== 'function') { showError(body, s, new Error('the module exports no mount()')); return Promise.resolve(); }
  try {
    const r = fn.call(s.impl, body, made.ctx);
    if (r && typeof r.then === 'function') made.waits.push(r.catch((e) => showError(body, s, e)));
  } catch (e) { showError(body, s, e); }
  // guide: a slide with `guide` steps is driven by the shell: step k shows state k (impl.step(k, ctx)); Hemy follows
  if (Array.isArray(s.impl.guide) && s.impl.guide.length) {
    const last = s.impl.guide.length - 1;
    s.gk = PRINT || direction < 0 ? last : 0;
    const apply = () => {
      if (typeof s.impl.step === 'function') { try { s.impl.step.call(s.impl, s.gk, made.ctx); } catch (e) { console.error(e); } }
      if (PRINT) G.printGuide(s, sec, s.gk, made.ctx); else G.show(s, s.gk, made.ctx);
    };
    // a slide may take Next/Back itself first (guideNext/guidePrev return true), e.g. slide 3's live demo view
    const own = (name) => { const f = s.impl[name]; if (typeof f !== 'function') return false; try { return f.call(s.impl, made.ctx) === true; } catch (e) { console.error(e); return false; } };
    s.stepper = {
      next() {
        if (own('guideNext')) return true;
        let k = s.gk + 1;
        while (SHORT && k < last && s.impl.guide[k] && s.impl.guide[k].short === false) k++;
        if (k > last) return false;
        s.gk = k; apply(); return true;
      },
      prev() {
        if (own('guidePrev')) return true;
        let k = s.gk - 1;
        while (SHORT && k > 0 && s.impl.guide[k] && s.impl.guide[k].short === false) k--;
        if (k < 0) return false;
        s.gk = k; apply(); return true;
      },
    };
    const go = () => apply();
    made.waits.push(Promise.all(made.waits.slice()).then(go, go));
  }
  if (!PRINT && !REDUCED && direction >= 0) {
    const ins = sec.querySelectorAll('[data-in]');
    if (ins.length) {
      Array.prototype.forEach.call(ins, (e, i) => e.style.setProperty('--i', String(Math.min(i, 6))));
      sec.classList.add('is-entering');
      setTimeout(() => sec.classList.remove('is-entering'), 1600);
    }
  }
  return Promise.all(made.waits.map((p) => Promise.resolve(p).catch(() => null)));
}
function unmountSlide(s) {
  if (!s.section) return;
  if (typeof s.impl.unmount === 'function') { try { s.impl.unmount.call(s.impl, s.body, s.ctx); } catch (e) { console.error(e); } }
  if (s.cleanup) s.cleanup();
  s.section.remove();
  s.section = s.body = s.ctx = s.cleanup = s.chrome = null;
}

// ------------------------------------------------------------------------------------------------ present mode
const cur = () => state.slides[state.cur];

function fit() {
  const stage = document.getElementById('stage');
  // guide: the tour keeps a bar at the bottom; on a phone held upright the slide sits at the top and the bubble's text
  // is read in a panel under it (guide.css .g-panel)
  const portrait = TOUR && innerHeight > innerWidth * 1.05;
  const bar = TOUR ? (portrait ? 64 : 64) : 0;
  const availH = innerHeight - bar;
  const s = portrait ? innerWidth / W : Math.min(innerWidth / W, availH / H);
  const x = (innerWidth - W * s) / 2;
  const y = portrait ? 0 : (availH - H * s) / 2;
  stage.style.transform = 'translate(' + x.toFixed(2) + 'px,' + y.toFixed(2) + 'px) scale(' + s.toFixed(5) + ')';
  document.documentElement.style.setProperty('--canvas-h', (H * s).toFixed(1) + 'px');
}

function enter(s, dir) {
  if (s.keep && s.section) {
    s.section.hidden = false;
    if (typeof s.impl.enter === 'function') { try { s.impl.enter.call(s.impl, s.body, s.ctx, dir); } catch (e) { console.error(e); } }
    return;
  }
  mountSlide(s, dir);
}
function leave(s) {
  if (s.keep && s.section) {
    if (typeof s.impl.leave === 'function') { try { s.impl.leave.call(s.impl, s.body, s.ctx); } catch (e) { console.error(e); } }
    s.section.hidden = true;
    return;
  }
  unmountSlide(s);
}
function show(i, dir = 0) {
  const n = state.slides.length;
  if (!n) return;
  const to = Math.max(0, Math.min(n - 1, i | 0));
  if (to === state.cur) return;
  const old = cur();
  const d = dir || (old ? Math.sign(to - old.i) : 0);
  if (old) leave(old);
  state.cur = to;
  // a slide entered backwards shows its end state: the step counter starts at its last step
  const tot = stepTotal(state.slides[to]);
  state.step = d < 0 && tot ? tot : 0;
  G.leaving();
  enter(state.slides[to], d);
  G.entered(state.slides[to], to, n);
  if (state.grid) drawGrid();
  history.replaceState(null, '', location.pathname + location.search + '#' + (to + 1));
  document.title = (to + 1) + '/' + n + ' · Hemy guides · ' + state.slides[to].title;
  renderOverlay();
  broadcast();
}
function remount() {
  const s = cur();
  if (!s) return;
  if (s.section) { if (typeof s.impl.unmount === 'function') { try { s.impl.unmount.call(s.impl, s.body, s.ctx); } catch (e) { console.error(e); } } if (s.cleanup) s.cleanup(); s.section.remove(); s.section = null; }
  state.step = 0;
  mountSlide(s, 0);
  if (state.grid) drawGrid();
  broadcast();
}
function step(name) {
  const s = cur();
  if (!s || !s.section) return false;
  if (s.stepper && typeof s.stepper[name] === 'function') { try { if (s.stepper[name]() === true) return true; } catch (e) { console.error(e); } }
  const f = s.impl[name];
  if (typeof f === 'function') { try { return f.call(s.impl, s.ctx) === true; } catch (e) { console.error(e); } }
  return false;
}
// a guided slide counts its own steps (s.gk): the counter follows it, also when the slide took Next or Back itself
// (slide 3's live demo view)
function syncStep(d) {
  const s = cur();
  if (s && Array.isArray(s.impl.guide) && s.impl.guide.length && typeof s.gk === 'number') state.step = s.gk;
  else state.step = Math.max(0, state.step + d);
}
function next() {
  if (state.overview) { closeOverview(true); return; }
  startTimer();
  if (step('next')) { syncStep(1); broadcast(); return; }
  show(state.cur + 1, 1);
}
function prev() {
  if (state.overview) { closeOverview(false); return; }
  startTimer();
  if (step('prev')) { syncStep(-1); broadcast(); return; }
  // fix pass, Sat 03:00: the slide is at its first state but the counter (from the script's presses) is not at 0, as on
  // slide 1 entered backwards (its wake step is not undone on entry): put the counter at 0, so it reads "step 1 of n"
  if (state.step) { state.step = 0; broadcast(); if (state.cur === 0) return; }
  show(state.cur - 1, -1);
}

function indexFromHash() {
  const t = decodeURIComponent((location.hash || '').replace(/^#\/?/, ''));
  if (!t) return 0;
  if (/^\d+$/.test(t)) return parseInt(t, 10) - 1;
  const k = state.slides.findIndex((s) => s.key === t || s.stem === t);
  return k >= 0 ? k : 0;
}

function setBlack(on) {
  state.black = on == null ? !state.black : !!on;
  document.documentElement.classList.toggle('is-black', state.black);
  broadcast();
}
function toggleFullscreen() {
  if (document.fullscreenElement) { if (document.exitFullscreen) document.exitFullscreen().catch(() => {}); }
  else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => toast('Full screen was refused'));
}

// the talk timer: starts with the first step or slide change, survives a reload of the deck
function startTimer() {
  if (state.timerStart) return;
  state.timerStart = Date.now();
  try { sessionStorage.setItem('hemy-guide-timer', String(state.timerStart)); } catch (e) { /* private mode */ }
}
function resetTimer() {
  state.timerStart = null;
  try { sessionStorage.removeItem('hemy-guide-timer'); } catch (e) { /* private mode */ }
  broadcast();
}

function snapshot() {
  const s = cur();
  const facts = new Set(s ? [].concat(s.facts || []) : []);
  if (s && s.section) Array.prototype.forEach.call(s.section.querySelectorAll('[data-facts]'), (e) => e.dataset.facts.split(/\s+/).forEach((f) => f && facts.add(f)));
  return {
    t: 'state', cur: state.cur, total: state.slides.length, black: state.black, live: state.live,
    health: state.health ? { mode: state.health.mode, llm_ok: state.health.llm_ok, model: state.health.model } : null,
    results: state.resultsMeta, timerStart: state.timerStart, facts: Array.from(facts), palette: s && s.section ? s.section.dataset.palette : null,
    sim: FORCE_SIM, step: state.step, stepTotal: stepTotal(s), motion: !REDUCED, overview: state.overview,
    note: s && s.section && s.section.dataset.presenter ? s.section.dataset.presenter : '',
  };
}
function broadcast() { if (state.chan) { try { state.chan.postMessage(snapshot()); } catch (e) { /* closed */ } } }

function command(m) {
  switch (m && m.cmd) {
    case 'next': next(); break;
    case 'prev': prev(); break;
    case 'go': startTimer(); show(m.i, 0); break;
    case 'first': show(0, -1); break;
    case 'last': startTimer(); show(state.slides.length - 1, 1); break;
    case 'black': setBlack(); break;
    case 'timer-reset': resetTimer(); break;
    case 'timer-start': state.timerStart = null; startTimer(); broadcast(); break;
    case 'reload': reloadAndRemount(); break;
    case 'reprobe': reprobeAndRemount(); break;
    case 'motion': toggleMotion(); break;
    case 'overview': if (state.overview) closeOverview(false); else openOverview(); break;
    case 'key': {
      // a slide key pressed in the presenter view (e.g. P on slide 3): delivered to the slide as a keydown
      const s = cur();
      if (s && s.section && typeof s.impl.onKey === 'function' && m.key) {
        try { s.impl.onKey.call(s.impl, new KeyboardEvent('keydown', { key: m.key }), s.ctx); } catch (e) { console.error(e); }
        broadcast();
      }
      break;
    }
    default: break;
  }
}
function toggleMotion() {
  REDUCED = !REDUCED;
  G.motion(!REDUCED);
  try { sessionStorage.setItem('hemy-guide-motion', REDUCED ? 'off' : 'on'); } catch (e) { /* private mode */ }
  if (REDUCED) document.documentElement.dataset.motion = 'off'; else delete document.documentElement.dataset.motion;
  remount();
  toast(REDUCED ? 'Reduced motion: on' : 'Reduced motion: off');
}

// The overview (O): every slide as a tile; arrows choose, Enter or a tap jumps, O or Escape closes.
function openOverview() {
  const box = document.getElementById('overview');
  if (!box || !state.slides.length) return;
  state.overview = true;
  state.ovSel = Math.max(0, state.cur);
  renderOverview();
  box.hidden = false;
  broadcast();
}
function closeOverview(jump) {
  const box = document.getElementById('overview');
  state.overview = false;
  if (box) box.hidden = true;
  if (jump && state.ovSel !== state.cur) { startTimer(); show(state.ovSel, 0); }
  broadcast();
}
function renderOverview() {
  const box = document.getElementById('overview');
  if (!box) return;
  box.textContent = '';
  const grid = h('div', { class: 'ov-grid' });
  state.slides.forEach((s, i) => {
    const tot = stepTotal(s);
    const tile = h('button', { type: 'button', class: 'ov-tile' + (i === state.cur ? ' is-cur' : '') + (i === state.ovSel ? ' is-sel' : ''), dataset: { palette: s.palette },
      onclick: (e) => { e.stopPropagation(); state.ovSel = i; closeOverview(true); } },
    h('span', { class: 'ov-n n', text: String(s.n) }),
    h('span', { class: 'ov-corner', text: s.corner || '' }),
    h('span', { class: 'ov-title', text: s.title }),
    h('span', { class: 'ov-steps', text: tot == null ? '' : tot === 0 ? 'no build steps' : tot + (tot === 1 ? ' step' : ' steps') }));
    grid.append(tile);
  });
  box.append(grid, h('p', { class: 'ov-help', text: 'Arrows choose · Enter or tap opens · O or Escape closes · digits + Enter jump' }));
}
function overviewKey(k) {
  const n = state.slides.length;
  const cols = 5;
  if (k === 'ArrowRight') state.ovSel = Math.min(n - 1, state.ovSel + 1);
  else if (k === 'ArrowLeft') state.ovSel = Math.max(0, state.ovSel - 1);
  else if (k === 'ArrowDown') state.ovSel = Math.min(n - 1, state.ovSel + cols);
  else if (k === 'ArrowUp') state.ovSel = Math.max(0, state.ovSel - cols);
  else if (k === 'Enter' || k === ' ' || k === 'PageDown') { closeOverview(true); return true; }
  else if (k === 'Escape' || k === 'o' || k === 'O' || k === 'PageUp') { closeOverview(false); return true; }
  else return false;
  renderOverview();
  return true;
}

async function reloadAndRemount() {
  await Promise.all([loadCues(), loadRules()]);
  await loadResults();
  remount();
  toast(state.results ? 'results.json read again' + (state.resultsMeta.generated_at ? ' (generated ' + state.resultsMeta.generated_at.slice(11, 16) + ')' : '') : 'No results.json found');
}
async function reprobeAndRemount() {
  const was = state.live;
  await probe();
  window.dispatchEvent(new CustomEvent('deck:live', { detail: state.live }));
  remount();
  toast(state.live ? 'Backend answers: live' + (state.health && state.health.mode === 'replay' ? ' (server in replay mode)' : '') : 'No backend: replay and simulation');
  if (was !== state.live) broadcast();
}

// speaker notes: a popup window that follows the deck (N), or an overlay at the bottom of this window (Shift+N)
function openNotesWindow() {
  const url = new URL(location.href);
  url.search = '?notes=1';
  url.hash = '';
  let w = null;
  try { w = window.open(url.href, 'hemy-guide-notes', 'popup,width=1180,height=860'); } catch (e) { w = null; }
  if (!w) { state.overlay = true; renderOverlay(); toast('Pop-up blocked: notes shown below (Shift+N hides them)'); return; }
  state.notesWin = w;
  setTimeout(broadcast, 600);
}
function renderOverlay() {
  const box = document.getElementById('notes-overlay');
  if (!box) return;
  box.hidden = !state.overlay;
  if (!state.overlay) return;
  box.textContent = '';
  const s = cur();
  if (s) box.append(notesView(s, state.slides[state.cur + 1], state.slides, { timerStart: state.timerStart, compact: true }));
}

function fmtClock(ms) {
  const t = Math.max(0, Math.round(ms / 1000));
  return Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0');
}
function planEnd(slides, idx, v) {
  let sum = 0;
  for (let i = 0; i <= idx && i < slides.length; i++) { const sec = slides[i].seconds; if (sec) sum += (v === 7 ? sec[1] : sec[0]) || 0; }
  return sum;
}
function notesLines(text) {
  const box = h('div', { class: 'nv-body' });
  String(text || '').split('\n').forEach((raw) => {
    if (!raw.trim()) return;
    const m = raw.match(/^(\s*)([-*•]\s+)?(.*)$/);
    const lvl = Math.min(2, Math.floor(m[1].replace(/\t/g, '  ').length / 2));
    box.append(h('div', { class: 'nv-line lv-' + lvl + (m[2] ? ' is-bullet' : ''), text: m[3] }));
  });
  return box;
}
function notesView(s, nx, slides, o = {}) {
  const box = h('div', { class: 'nv' });
  const sec = s.seconds ? s.seconds[0] + ' s (5 min) · ' + s.seconds[1] + ' s (7 min)' : '';
  box.append(h('div', { class: 'nv-top' },
    h('span', { class: 'nv-pos', text: s.n + ' / ' + slides.length }),
    h('span', { class: 'nv-title', text: s.title }),
    h('span', { class: 'nv-meta', text: [s.corner, sec].filter(Boolean).join(' · ') })));
  if (o.compact && o.timerStart) {
    const el = Date.now() - o.timerStart;
    box.append(h('div', { class: 'nv-meta', text: 'Elapsed ' + fmtClock(el) + ' · plan at the end of this slide ' + fmtClock(planEnd(slides, s.i, 5) * 1000) + ' (5 min)' }));
  }
  box.append(notesLines(s.notes || '(no notes yet)'));
  const facts = o.facts || s.facts || [];
  if (facts.length) box.append(h('div', { class: 'nv-next', text: 'FACTS: ' + facts.join(', ') }));
  box.append(h('div', { class: 'nv-next', text: nx ? 'Next: ' + nx.n + ' · ' + nx.title : 'Last slide.' }));
  return box;
}

function drawGrid() {
  const stage = document.getElementById('stage');
  const old = stage.querySelector('.grid-overlay');
  if (old) old.remove();
  if (!state.grid) return;
  const s = cur();
  const cs = s && s.section ? getComputedStyle(s.section) : getComputedStyle(document.documentElement);
  const px = (v, d) => { const n = parseFloat(cs.getPropertyValue(v)); return isNaN(n) ? d : n; };
  const m = px('--m', 72); const sp = px('--split', 864); const rail = px('--rail', 56); const top = px('--top', 168); const foot = px('--foot', 136);
  const g = h('div', { class: 'grid-overlay' });
  [m, sp, sp + m, W - m].forEach((x) => g.append(h('i', { style: { left: x + 'px', top: '0', width: '2px', height: H + 'px' } })));
  [rail, top, H - foot, H - 44, H - m].forEach((y) => g.append(h('i', { style: { top: y + 'px', left: '0', height: '2px', width: W + 'px' } })));
  stage.append(g);
}

function bindInput() {
  let digits = '';
  let digitTimer = null;
  addEventListener('keydown', (e) => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) { if (e.key === 'Escape') t.blur(); return; }
    const k = e.key;
    if (/^[0-9]$/.test(k)) {
      digits += k;
      clearTimeout(digitTimer);
      digitTimer = setTimeout(() => { digits = ''; }, 1500);
      return;
    }
    if (k === 'Enter' && digits) { e.preventDefault(); const i = parseInt(digits, 10) - 1; digits = ''; if (state.overview) closeOverview(false); startTimer(); show(i, 0); return; }
    if (state.overview) { if (overviewKey(k)) e.preventDefault(); return; }
    let handled = true;
    switch (k) {
      case 'o': case 'O': openOverview(); break;
      case 'm': case 'M': toggleMotion(); break;
      case 'F5': if (!document.fullscreenElement) toggleFullscreen(); break;   // a clicker's "start slideshow" button: never reload
      case 'ArrowRight': case 'ArrowDown': case 'PageDown': next(); break;
      case ' ': case 'Spacebar': if (e.shiftKey) prev(); else next(); break;
      case 'ArrowLeft': case 'ArrowUp': case 'PageUp': case 'Backspace': prev(); break;
      case 'Home': show(0, -1); break;
      case 'End': startTimer(); show(state.slides.length - 1, 1); break;
      case 'f': case 'F': toggleFullscreen(); break;
      case 'b': case 'B': case '.': setBlack(); break;
      case 'n': openNotesWindow(); break;
      case 'N': state.overlay = !state.overlay; renderOverlay(); break;
      case 'g': case 'G': state.grid = !state.grid; drawGrid(); break;
      case 'r': case 'R': reloadAndRemount(); break;
      case 'l': case 'L': reprobeAndRemount(); break;
      case 'Escape': if (state.black) setBlack(false); else if (state.overlay) { state.overlay = false; renderOverlay(); } else handled = false; break;
      default: handled = false;
    }
    if (!handled) {
      const s = cur();
      if (s && s.section && typeof s.impl.onKey === 'function') {
        try { handled = s.impl.onKey.call(s.impl, e, s.ctx) === true; } catch (err) { console.error(err); }
      }
    }
    if (handled) e.preventDefault();
  });
  // touch: a horizontal swipe changes slide; taps stay with the slide
  let sx = 0; let sy = 0; let st = 0; let on = false;
  const vp = document.getElementById('viewport');
  vp.addEventListener('touchstart', (e) => {
    if (e.touches.length !== 1) { on = false; return; }
    const tt = e.touches[0];
    on = !(e.target.closest && e.target.closest('input, textarea, select, [data-noswipe]'));
    sx = tt.clientX; sy = tt.clientY; st = Date.now();
  }, { passive: true });
  vp.addEventListener('touchend', (e) => {
    if (!on) return;
    on = false;
    const tt = e.changedTouches[0];
    const dx = tt.clientX - sx; const dy = tt.clientY - sy;
    if (Math.abs(dx) > 60 && Math.abs(dx) > 1.5 * Math.abs(dy) && Date.now() - st < 900) { if (dx < 0) next(); else prev(); }
  }, { passive: true });
  // a clicked button must not keep the focus, or Space would press it again instead of moving on
  vp.addEventListener('click', () => { const a = document.activeElement; if (a && a.tagName === 'BUTTON') a.blur(); });
  // a tap (or click) on an empty part of the slide moves on; on its left sixth it goes back. Anything a slide made to be
  // tapped (buttons, links, inputs, [data-tap], [data-noswipe], iframes) keeps its tap.
  vp.addEventListener('click', (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    if (state.overview || state.black) return;
    if (TOUR) return;   // guide: in the tour the slide is for exploring; Next and Back are the buttons
    const t = e.target;
    if (t && t.closest && t.closest('button, a, input, select, textarea, label, iframe, video, [data-tap], [data-noswipe], [role="button"], [role="tab"], [contenteditable]')) return;
    const sel = window.getSelection && window.getSelection();
    if (sel && String(sel).length) return;
    if (e.clientX < innerWidth / 6) prev(); else next();
  });
  // hide the pointer on the beamer when it rests
  let idle = null;
  addEventListener('mousemove', () => {
    document.body.classList.remove('cursor-idle');
    clearTimeout(idle);
    idle = setTimeout(() => document.body.classList.add('cursor-idle'), 2500);
  });
  addEventListener('resize', fit);
  addEventListener('hashchange', () => { const i = indexFromHash(); if (i !== state.cur) show(i, 0); });
  window.addEventListener('online', broadcast);
  window.addEventListener('offline', broadcast);
}

async function fontsReady() {
  if (!document.fonts) return;
  try {
    await Promise.all([
      document.fonts.load('640 72px "Archivo"'), document.fonts.load('770 216px "Archivo"'),
      document.fonts.load('450 36px "Instrument Sans"'), document.fonts.load('600 26px "Instrument Sans"'),
    ]);
    await document.fonts.ready;
  } catch (e) { /* the fallback faces still render */ }
}

async function bootPresent() {
  fit();
  bindInput();
  try { const t = parseInt(sessionStorage.getItem('hemy-guide-timer') || '', 10); if (t) state.timerStart = t; } catch (e) { /* private mode */ }
  if (typeof BroadcastChannel === 'function') {
    state.chan = new BroadcastChannel(CHANNEL);
    state.chan.onmessage = (ev) => { const m = ev.data || {}; if (m.t === 'hello') broadcast(); else if (m.t === 'cmd') command(m); };
  }
  const [slides] = await Promise.all([loadSlides(), loadResults(), loadFri(), probe(), fontsReady(), loadCues(), loadRules()]);
  state.slides = slides;
  await loadSlideCss(slides);
  G.init({ tour: TOUR, reduced: () => REDUCED, nav: { next: () => next(), prev: () => prev(), go: (i) => show(i, 0) }, state, base: BASE });
  show(indexFromHash(), 0);
  window.__deck = { state, show, next, prev, remount, bus, sanitize, getPath, G };   // for rehearsal checks in the console
  document.documentElement.dataset.deckReady = '1';
  // the backend may come up after the deck: look again every 20 s (the slides keep their mode until L or a slide change)
  setInterval(async () => {
    const was = state.live;
    await probe();
    if (was !== state.live) { window.dispatchEvent(new CustomEvent('deck:live', { detail: state.live })); broadcast(); }
  }, 20000);
  setInterval(() => { if (state.overlay) renderOverlay(); }, 1000);
}

// ------------------------------------------------------------------------------------------------ print mode
function parseOnly(v, n) {
  if (!v) return null;
  const set = new Set();
  v.split(',').forEach((p) => { const k = parseInt(p, 10); if (k >= 1 && k <= n) set.add(k - 1); });
  return set.size ? set : null;
}
async function bootPrint() {
  const stage = document.getElementById('stage');
  const [slides] = await Promise.all([loadSlides(), loadResults(), loadFri(), fontsReady(), loadRules()]);
  state.slides = slides;
  await loadSlideCss(slides);
  G.init({ print: true, reduced: () => true, state, base: BASE });
  const only = parseOnly(Q.get('only'), slides.length);
  const jobs = [];
  slides.forEach((s) => { if (!only || only.has(s.i)) jobs.push(mountSlide(s, 0, stage)); });
  await withTimeout(Promise.all(jobs), 15000);
  await withTimeout(G.printDone(), 8000);   // guide: every slide's still Hemy
  // guide: ?print=1&lines=1 also lays every tour line into the page as JSON (pitch/tools/guide_voice.py reads it with
  // chromium --dump-dom): the lines exactly as the tour shows them, numbers read from the results like on screen
  if (flag('lines')) {
    const out = [];
    slides.forEach((s) => (s.impl.guide || []).forEach((st, k) => {
      out.push({ id: s.key + '-' + k, slide: s.i + 1, step: k, text: G.lineOf(st.tour || st.line, s.ctx) });
    }));
    const tag = document.createElement('script');
    tag.type = 'application/json'; tag.id = 'g-lines';
    tag.textContent = JSON.stringify(out).replace(/</g, '\\u003c');
    document.body.append(tag);
  }
  await fontsReady();
  await raf2();
  document.documentElement.dataset.deckReady = '1';
  window.__deckReady = true;
}

// ------------------------------------------------------------------------------------------------ notes window (?notes=1)
async function bootNotes() {
  // The presenter view: a second window on the laptop screen that follows the deck over a BroadcastChannel. It shows the
  // timer (marks at 5:00 and 7:00), this step and the next one with their lines from SCRIPT.md, the next slide's picture,
  // the slide's keys and notes, and buttons that drive the deck. Keys pressed here drive the deck too (a clicker works
  // whichever window has the focus).
  document.title = 'Hemy guided deck: presenter view';
  const vp = document.getElementById('viewport');
  vp.remove();
  const root = h('div', { class: 'pv' });
  document.body.append(root);
  const [slides] = await Promise.all([loadSlides(), loadCues()]);
  state.slides = slides;
  let st = { cur: 0, total: slides.length, timerStart: null, black: false, live: false, facts: [], step: 0, stepTotal: null };
  let heard = false;
  let version = 5;
  try { version = localStorage.getItem('hemy-guide-version') === '7' ? 7 : 5; } catch (e) { /* private mode */ }
  const chan = typeof BroadcastChannel === 'function' ? new BroadcastChannel(CHANNEL) : null;
  const send = (cmd, extra) => { if (chan) chan.postMessage(Object.assign({ t: 'cmd', cmd }, extra || {})); };

  // ---- top: the clock, the 7-minute bar with its marks, the plan, the buttons
  const clock = h('div', { class: 'pv-clock n', text: '0:00' });
  const needle = h('i', { class: 'pv-needle' });
  const planTick = h('i', { class: 'pv-plantick' });
  const fill = h('i', { class: 'pv-fill' });
  const SPAN = 450;   // the bar runs to 7:30
  const mk = (sec, label) => h('span', { class: 'pv-mark', style: { left: (sec / SPAN * 100) + '%' } }, h('i'), h('b', { text: label }));
  const bar = h('div', { class: 'pv-bar' }, fill, planTick, needle, mk(270, '4:30 End'), mk(300, '5:00'), mk(390, '6:30'), mk(420, '7:00'));
  const plan = h('div', { class: 'pv-plan' });
  const vBtn = h('button', { onclick: () => { version = version === 5 ? 7 : 5; try { localStorage.setItem('hemy-guide-version', String(version)); } catch (e) { /* private */ } render(); } });
  const blackBtn = h('button', { text: 'Black (B)', onclick: () => send('black') });
  const motionBtn = h('button', { text: 'Motion (M)', onclick: () => send('motion') });
  const btns = h('div', { class: 'pv-btns' },
    h('button', { class: 'is-big', text: '◀ Back', onclick: () => send('prev') }), h('button', { class: 'is-big is-go', text: 'Next ▶', onclick: () => send('next') }),
    h('button', { text: 'Overview (O)', onclick: () => send('overview') }), h('button', { text: 'Close: last slide (End)', onclick: () => send('last') }),
    blackBtn, motionBtn, h('button', { text: 'Start timer', onclick: () => send('timer-start') }), h('button', { text: 'Reset timer', onclick: () => send('timer-reset') }),
    h('button', { text: 'Results again (R)', onclick: () => send('reload') }), h('button', { text: 'Backend again (L)', onclick: () => send('reprobe') }), vBtn);
  const stateLine = h('div', { class: 'pv-state' });
  root.append(h('div', { class: 'pv-top' }, h('div', { class: 'pv-clockbox' }, clock, h('div', { class: 'pv-barbox' }, bar, plan))), btns, stateLine);

  // ---- main: now / next on the left, the next slide and the keys on the right
  const head = h('div', { class: 'pv-head' });
  const nowBox = h('div', { class: 'pv-now' });
  const nextBox = h('div', { class: 'pv-nextstep' });
  const add7 = h('div', { class: 'pv-add7' });
  const slideNote = h('div', { class: 'pv-slidenote' });
  const prevFrame = h('iframe', { class: 'pv-frame', title: 'Next slide', tabindex: '-1' });
  const prevCap = h('div', { class: 'pv-framecap' });
  const keysBox = h('div', { class: 'pv-keys' });
  const notesBox = h('details', { class: 'pv-notes' });
  const list = h('div', { class: 'pv-list' });
  const frameBox = h('div', { class: 'pv-framebox' }, prevFrame);
  root.append(h('div', { class: 'pv-main' },
    h('div', { class: 'pv-left' }, head, slideNote, nowBox, nextBox, add7),
    h('div', { class: 'pv-right' }, prevCap, frameBox, keysBox)), list, notesBox);
  const fitFrame = () => { prevFrame.style.transform = 'scale(' + (frameBox.clientWidth / 1920).toFixed(4) + ')'; };
  if (typeof ResizeObserver === 'function') new ResizeObserver(fitFrame).observe(frameBox);
  addEventListener('resize', fitFrame);
  fitFrame();

  const cueBlock = (c, cls, label) => {
    const box = h('div', { class: 'pv-cue ' + cls });
    box.append(h('div', { class: 'pv-cue-k', text: label }));
    if (!c) { box.append(h('div', { class: 'pv-cue-act', text: '(no cue in SCRIPT.md for this step)' })); return box; }
    if (c.act) box.append(h('div', { class: 'pv-cue-act', text: c.act }));
    (c.say || []).forEach((ln) => box.append(h('div', { class: 'pv-cue-say', text: ln })));
    return box;
  };
  let framed = -1;
  function render() {
    const s = slides[st.cur] || slides[0];
    if (!s) return;
    const cues = cuesFor(s.n);
    const steps = cues ? cues.steps : [];
    const total = st.stepTotal != null ? st.stepTotal : Math.max(0, steps.length - 1);
    const k = Math.min(st.step || 0, Math.max(0, steps.length - 1));
    vBtn.textContent = version + '-minute version';
    blackBtn.classList.toggle('on', !!st.black);
    motionBtn.classList.toggle('on', st.motion === false);
    motionBtn.textContent = st.motion === false ? 'Motion: reduced (M)' : 'Motion: on (M)';
    head.textContent = '';
    head.append(h('span', { class: 'pv-pos n', text: s.n + ' / ' + slides.length }), h('span', { class: 'pv-title', text: s.title }),
      h('span', { class: 'pv-step n', text: total ? 'step ' + (Math.min(st.step || 0, total) + 1) + ' of ' + (total + 1) : 'one step' }),
      h('span', { class: 'pv-budget n', text: s.seconds ? (version === 7 ? s.seconds[1] : s.seconds[0]) + ' s' : '' }));
    slideNote.textContent = st.note || '';
    slideNote.hidden = !st.note;
    nowBox.textContent = '';
    nowBox.append(cueBlock(steps[k], 'is-now', 'Now'));
    nextBox.textContent = '';
    const nx = slides[s.i + 1];
    if (k < steps.length - 1) nextBox.append(cueBlock(steps[k + 1], 'is-next', 'Next press'));
    else if (nx) {
      const nc = cuesFor(nx.n);
      nextBox.append(cueBlock(nc && nc.steps[0], 'is-next', 'Next press: slide ' + nx.n + ' · ' + nx.title));
    } else nextBox.append(h('div', { class: 'pv-cue is-next' }, h('div', { class: 'pv-cue-k', text: 'Last slide: stop and wait for the question.' })));
    add7.textContent = '';
    if (version === 7 && cues && cues.add7 && cues.add7.length) {
      add7.append(h('div', { class: 'pv-cue-k', text: '7:00 adds' }));
      cues.add7.forEach((ln) => add7.append(h('div', { class: 'pv-cue-say', text: ln })));
    }
    add7.hidden = !add7.childNodes.length;
    keysBox.textContent = '';
    const keysText = (cues && cues.keys) || '';
    keysBox.append(h('div', { class: 'pv-cue-k', text: 'Keys on this slide' }), h('div', { text: keysText || 'Next and Back only.' }));
    if (st.facts && st.facts.length) keysBox.append(h('div', { class: 'pv-facts', text: 'FACTS: ' + st.facts.join(', ') }));
    // the next slide, in its finished (print) state
    const target = nx ? nx.n : -1;
    if (target !== framed) {
      framed = target;
      if (nx) { prevFrame.src = 'index.html?print=1&only=' + nx.n; prevCap.textContent = 'Next slide: ' + nx.n + ' · ' + nx.title; }
      else { prevFrame.removeAttribute('src'); prevCap.textContent = 'This is the last slide.'; }
      frameBox.hidden = !nx;   // no empty white frame after the last slide
    }
    list.textContent = '';
    slides.forEach((x) => list.append(h('button', { class: 'pv-li' + (x.i === st.cur ? ' is-cur' : ''), title: x.title, onclick: () => send('go', { i: x.i }) },
      h('b', { class: 'n', text: String(x.n) }), h('span', { text: x.title }))));
    notesBox.textContent = '';
    notesBox.append(h('summary', { text: 'Slide notes (Q&A, numbers, sources)' }), notesLines(s.notes || '(no notes)'));
    const r = st.results || {};
    stateLine.textContent = [
      heard ? '' : 'Waiting for the deck window (open it, or press N there)',
      st.live ? 'Backend: live' + (st.health && st.health.mode ? ' (' + st.health.mode + (st.health.llm_ok === false ? ', Apertus not answering' : '') + ')' : '') : (st.sim ? 'Simulation forced (?sim=1)' : 'No backend: recordings and simulation'),
      'network ' + (navigator.onLine ? 'on' : 'off'),
      r.url ? 'results.json ' + (r.synced_at ? 'synced ' + String(r.synced_at).replace('T', ' ').slice(0, 16) + (r.generated_at ? ' (evaluation merge ' + String(r.generated_at).slice(11, 16) + ')' : '') : r.generated_at ? 'generated ' + String(r.generated_at).replace('T', ' ').slice(0, 16) : 'loaded') : 'results.json not found',
      'cues: the slides\' own guide steps',
      st.overview ? 'OVERVIEW OPEN' : '',
      st.black ? 'BLACK SCREEN' : '',
    ].filter(Boolean).join(' · ');
    tick();
  }
  function tick() {
    const s = slides[st.cur] || slides[0];
    const el = st.timerStart ? Date.now() - st.timerStart : 0;
    const sec = el / 1000;
    clock.textContent = fmtClock(el);
    const stop = version === 7 ? 390 : 270;
    const end = s ? planEnd(slides, s.i, version) : 0;
    needle.style.left = (Math.min(sec, SPAN) / SPAN * 100) + '%';
    fill.style.width = (Math.min(sec, SPAN) / SPAN * 100) + '%';
    planTick.style.left = (Math.min(end, SPAN) / SPAN * 100) + '%';
    clock.classList.toggle('is-late', sec >= (version === 7 ? 420 : 300));
    clock.classList.toggle('is-warn', sec >= stop && sec < (version === 7 ? 420 : 300));
    const diff = Math.round(sec) - end;
    plan.textContent = '';
    plan.append(document.createTextNode('Plan (' + version + ' min): this slide ends at ' + fmtClock(end * 1000)));
    if (st.timerStart && diff > 10) plan.append(h('span', { class: 'nv-warn', text: ' · ' + diff + ' s behind' }));
    if (st.timerStart && diff < -10) plan.append(document.createTextNode(' · ' + (-diff) + ' s ahead'));
    if (st.timerStart && sec >= stop && st.cur < slides.length - 1) plan.append(h('span', { class: 'nv-stop', text: ' · ' + fmtClock(stop * 1000) + ' passed: jump to the last slide now (End)' }));
    if (!st.timerStart) plan.append(document.createTextNode(' · the timer starts with the first press'));
  }
  if (chan) {
    chan.onmessage = (ev) => { const m = ev.data || {}; if (m.t === 'state') { st = m; heard = true; render(); } };
    chan.postMessage({ t: 'hello' });
    setInterval(() => { if (!heard) chan.postMessage({ t: 'hello' }); }, 2000);
  }
  // keys here drive the deck: a clicker works whichever window has the focus
  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    const map = { ArrowRight: 'next', ArrowDown: 'next', PageDown: 'next', ' ': 'next', ArrowLeft: 'prev', ArrowUp: 'prev', PageUp: 'prev', Backspace: 'prev',
      Home: 'first', End: 'last', b: 'black', B: 'black', '.': 'black', o: 'overview', O: 'overview', m: 'motion', M: 'motion', r: 'reload', R: 'reload', l: 'reprobe', L: 'reprobe' };
    let c = map[e.key];
    if (c) { e.preventDefault(); send(c === 'next' && e.shiftKey ? 'prev' : c); return; }
    if (e.key === 'F5') { e.preventDefault(); return; }
    if (e.key.length === 1 && /[a-z]/i.test(e.key)) { e.preventDefault(); send('key', { key: e.key }); }
  });
  render();
  setInterval(tick, 500);
}

// ------------------------------------------------------------------------------------------------ component sheet (?sheet=1)
function sheetSlide(palette) {
  return {
    key: 'sheet-' + palette, title: 'Component sheet (' + palette + ')', corner: palette === 'day' ? '07:00' : '01:07', palette,
    notes: 'The deck design system: four sizes, two faces, the night and day palettes, and the shared components. Not part of the deck.',
    mount(el, ctx) {
      const { field, work } = ctx.ui.split(el);
      // field: the working object (a key card), Hemy through the shared adapter, pictograms, badges, the palette
      const pic = h('div', { class: 'field-pic' });
      const top = h('div', { style: { display: 'flex', gap: '40px', alignItems: 'flex-start' } });
      top.append(ctx.ui.keycard({ w: 320, label: 'Tonight only, until', value: '07:00', foot: 'Room', dots: 3 }));
      const col = h('div', { style: { display: 'flex', flexDirection: 'column', gap: '24px' } });
      const hemyHost = h('div', { style: { width: '220px', height: '220px' } });
      const pg = h('div', { style: { display: 'flex', gap: '20px' } });
      ['p-key', 'p-minibar', 'p-bell'].forEach((id) => pg.append(ctx.ui.picto(id, 56)));
      col.append(hemyHost, pg, h('div', { style: { display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: '12px' } }, ctx.ui.badge('auto'), ctx.ui.badge('simulation')));
      top.append(col);
      const sw = h('div', { style: { position: 'absolute', left: '0', bottom: '0', display: 'grid', gridTemplateColumns: 'repeat(3, 210px)', gap: '14px 12px' } });
      [['--c-ground', 'ground'], ['--c-surface', 'surface'], ['--c-accent', 'accent'], ['--c-ink', 'ink'], ['--c-ink-soft', 'ink-soft'], ['--k-card', 'key card']].forEach(([v, name]) => {
        const i = h('i'); i.style.background = 'var(' + v + ')';
        sw.append(h('div', { class: 'sheet-swatch' }, i, h('span', { text: name })));
      });
      pic.append(top, sw);
      field.append(pic);
      ctx.hemy(hemyHost, { placement: 'hero', state: palette === 'night' ? 'sleep' : 'greet' });
      // work column: the three components
      work.append(ctx.ui.headline({ text: 'The headline states the claim in plain words.', sub: 'Subline in M, soft ink: one supporting sentence.' }));
      work.append(h('div', { style: { marginTop: '48px' } }, ctx.ui.bigNumber({ value: '07:00', label: 'Big number: XL numerals, label in M', status: 'illustrative' })));
      work.append(h('div', { style: { marginTop: '36px' } }, ctx.ui.bigNumber({ bind: 'component_sheet.missing.key', size: 'l', label: 'A key not in results.json yet prints this', status: 'not-blind' })));
      ctx.setSource([{ text: 'component sheet for slide builders, not a slide; it carries no data', facts: [] }]);
    },
  };
}
async function bootSheet() {
  fit();
  bindInput();
  await Promise.all([loadResults(), probe(), fontsReady()]);
  state.slides = ['night', 'day'].map((p, i) => describe(sheetSlide(p), 'sheet-' + p, i, null));
  show(indexFromHash(), 0);
  document.documentElement.dataset.deckReady = '1';
}

// ------------------------------------------------------------------------------------------------ boot
document.documentElement.dataset.mode = MODE;
if (REDUCED) document.documentElement.dataset.motion = 'off';
if (NUMBERS) document.documentElement.dataset.numbers = 'on';
const boot = MODE === 'print' ? bootPrint : MODE === 'notes' ? bootNotes : MODE === 'sheet' ? bootSheet : bootPresent;
boot().catch((e) => {
  console.error('stage boot failed', e);
  const box = document.getElementById('stage') || document.body;
  box.append(h('div', { class: 'deck-error', text: 'The stage deck failed to start: ' + (e && e.message ? e.message : e) }));
  document.documentElement.dataset.deckReady = 'error';
});
