// Hemy kiosk: the robot screen (temi V2, Chrome/WebView 106). Plain ES module, no build step, no dependencies.
// docs/CONTRACT.md (interfaces) and design/DECISION.md (look, words, motion).
// URL: /?lang=de  ?time=day|night  ?placeholder=1 (built-in Hemy)  ?sound=1 (soft Web Audio tones)  ?fs=1 (full screen)
// Test switches, honoured only while /api/health does not say "test_switches": false (K2, night pass; the release
// script sets HEMY_TEST_SWITCHES=off for the real server): ?mock=1 (in-page fake API; &screen=NAME jumps to a screen)
// ?noidle=1  ?idle=SECONDS  and window.__hemy for the Playwright checks.
import { api as httpApi, replayBadge } from '/static/shared/api.js';
import { mountCharacter } from '/static/shared/character.js';
import { sound } from './sound.js';
import { mountAsk } from './ask.js';
import { LANGS, LANG_NAMES, ALL_LANGS, t, parseDay, longDate, shortDate, dayRange, birthDate, monthYear, floorText, countryName, roomType } from './strings.js';

const P = new URLSearchParams(location.search);
let SWITCHES = false;   // test switches allowed (decided in boot() from /api/health)
let MOCK = false;       // ?mock=1, only with the test switches
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const NIGHT_NUMBER = '+41 61 555 01 23';
const SVGNS = 'http://www.w3.org/2000/svg';
const $ = (s, el) => (el || document).querySelector(s);
const $$ = (s, el) => Array.prototype.slice.call((el || document).querySelectorAll(s));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const unitPx = () => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')) || 12;
const stage = $('#stage');

// ------------------------------------------------------------------------------------------------ the unit
// u = 1/100 of the 16:10 canvas, in px; frozen while a text field has focus (the Android keyboard shrinks the height).
function setUnit() {
  const a = document.activeElement;
  if (a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA')) return false;
  const r = document.documentElement.style;
  r.setProperty('--u', Math.min(innerWidth / 100, innerHeight * 1.6 / 100).toFixed(2) + 'px');
  r.setProperty('--h', innerHeight + 'px');
  return true;
}
setUnit();
addEventListener('resize', () => { if (setUnit()) placeHemy(false); });

// ------------------------------------------------------------------------------------------------ state
const st = {
  lang: ALL_LANGS.indexOf(P.get('lang')) >= 0 ? P.get('lang') : 'en',
  time: 'day',
  mode: 'live',
  screen: null,
  ci: null,      // check-in: {cid, match, fields, reg, result, step}
  lk: null,      // lost key: {sid, room, greeting, q, shownAt, busy, n}
  bk: null,      // booking: {kind, time, detail, room, confirmation}
  ask: null,     // {context, room, preset}
  call: null,    // the night call (docs/night/NIGHT-CALL.md): {id, phase, waitMs, t0, fails, sec}
  health: {},    // the last /api/health answer (night_call, test_switches, kiosk_key_idle_s)
  digits: [],
  clock: null,   // {wall (ms, hotel wall time encoded as UTC), at (performance.now()), night}
  timers: [],
  busy: false,
  langTap: false, // the guest chose the language by a tap (voice.js ui_source 'tap' on home and Ask)
  catalog: null,  // GET /api/catalog (5 Dec: room_digits_max, request_day), read at boot; null: the defaults
  speak: true,    // R8: Hemy's voice for this visit (the speaker button on home turns it off); only with speak "on"
};
// FR-IT.md defect 2: every guest starts from the same language (the one of the address, else English)
const START_LANG = st.lang;
let hemy = null;
let askView = null;   // the Ask conversation (ask.js) on screen now; close() forgets it (R2)
let call = httpApi;
let navSeq = 0;

const later = (fn, ms) => { const id = setTimeout(fn, ms); st.timers.push(id); return id; };
const every = (fn, ms) => { const id = setInterval(fn, ms); st.timers.push(id); return id; };
function clearTimers() { st.timers.forEach((id) => { clearTimeout(id); clearInterval(id); }); st.timers = []; }
const L = (key, slots) => t(key, st.lang, slots);

// ------------------------------------------------------------------------------------------------ API with retries
// An answer from the server (4xx) is final. A timeout or a 5xx gets one retry. No connection at all (the server is
// restarting: a release takes about 2 s) is waited out for about 12 s, while "One moment." is on the screen.
// The lost-key answer and question calls are safe to repeat: the server answers a repeated submit with its state.
async function api(path, body, opts) {
  const v = visit;
  for (let attempt = 0; ; attempt++) {
    let r;
    try {
      r = await call(path, body, opts);
    } catch (e) {
      if (v !== visit) return dropped(path, null);
      const offline = !e.status && e.name !== 'AbortError';
      if ((e.status && e.status < 500) || attempt >= (offline ? 8 : 1)) throw e;
      await sleep(offline ? 1500 : 1000);
      if (v !== visit) return dropped(path, null);
      continue;
    }
    return v === visit ? r : dropped(path, r);
  }
}
// The guest left (idle, or Done) while the server was answering: the answer is dropped, so no later screen
// of that visit opens for the next person. A lost-key session that started meanwhile is cancelled at once.
let visit = 0;
function dropped(path, r) {
  if (r && r.sid && path === '/api/lostkey/start') call('/api/lostkey/' + encodeURIComponent(r.sid) + '/cancel', {}).catch(() => {});
  return new Promise(() => {});   // never settles: the waiting flow just stops
}

// ------------------------------------------------------------------------------------------------ DOM helpers
function h(tag, props) {
  const el = document.createElement(tag);
  if (props) {
    for (const k of Object.keys(props)) {
      const v = props[k];
      if (v === undefined || v === null || v === false) continue;
      if (k === 'class') el.className = v;
      else if (k === 'text') el.textContent = v;
      else if (k === 'in') { el.setAttribute('data-in', ''); el.style.setProperty('--i', String(Math.min(6, v))); }
      else if (k.slice(0, 2) === 'on' && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : v);
    }
  }
  for (let i = 2; i < arguments.length; i++) add(el, arguments[i]);
  return el;
}
function add(el, kid) {
  if (kid === undefined || kid === null || kid === false) return;
  if (Array.isArray(kid)) { kid.forEach((k) => add(el, k)); return; }
  el.appendChild(kid.nodeType ? kid : document.createTextNode(String(kid)));
}
// fixed strings: "\n" is a hand-set line break
function lines(text) {
  const out = [];
  String(text).split('\n').forEach((part, i) => { if (i) out.push(h('br')); out.push(document.createTextNode(part)); });
  return out;
}
// API text in headlines: join the last two words so no word stands alone on the last line
const nbspLast = (s) => String(s || '').trim().replace(/ (\S+)$/, ' $1');
// headlines: no single word on the last line, and no English "I" left at a line end
function tidy(root) {
  $$('h1, h2, .qtext, .sheet-q, .lead, .result-msg, .ocard-t, .note, .card-label', root).forEach((el) => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let last = null;
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (st.lang === 'en') n.nodeValue = n.nodeValue.replace(/(^|\s)I /g, '$1I ');
      if (n.nodeValue.trim()) last = n;
    }
    if (last) last.nodeValue = last.nodeValue.replace(/ (\S+\s*)$/, ' $1');
  });
}
// words with an inner hyphen (E-Mail, check-out) are kept whole; with nums, numerals are set in Archivo
function rich(text, nums) {
  const frag = document.createDocumentFragment();
  String(text).split(/(\S*[^\s-]-[^\s-]\S*)/).forEach((part, i) => {
    if (!part) return;
    const inner = nums ? numify(part) : document.createTextNode(part);
    if (i % 2) { const sp = document.createElement('span'); sp.className = 'nw'; sp.appendChild(inner); frag.appendChild(sp); } else frag.appendChild(inner);
  });
  return frag;
}
// numerals are always Archivo
function numify(text) {
  const frag = document.createDocumentFragment();
  String(text).split(/(\d[\d:.,–\-]*\d|\d)/).forEach((part, i) => {
    if (!part) return;
    frag.appendChild(i % 2 ? h('span', { class: 'n', text: part }) : document.createTextNode(part));
  });
  return frag;
}
function pg(id, cls) {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('class', 'pg' + (cls ? ' ' + cls : ''));
  s.setAttribute('viewBox', '0 0 48 48');
  s.setAttribute('aria-hidden', 'true');
  const u = document.createElementNS(SVGNS, 'use');
  u.setAttribute('href', '#' + id);
  s.appendChild(u);
  return s;
}
function nfc() {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('class', 'nfc');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('aria-hidden', 'true');
  ['M7 8.5a5 5 0 0 1 0 7', 'M10.8 5.8a8.6 8.6 0 0 1 0 12.4', 'M14.6 3a12.6 12.6 0 0 1 0 18'].forEach((d) => {
    const p = document.createElementNS(SVGNS, 'path');
    p.setAttribute('d', d);
    s.appendChild(p);
  });
  return s;
}
const mark = (inIdx) => h('div', { class: 'mark', in: inIdx }, h('i'), h('span', null, 'Hotel ', h('b', { text: 'Apertus' }), ' Basel'));
const cardMark = () => h('div', { class: 'mark' }, h('i'), h('span', null, h('b', { text: 'Apertus' })));
const slot = (place, align) => h('div', { class: 'hemy-slot slot-' + place, 'data-place': place === 'attract' ? 'hero' : place === 'corner' ? 'companion' : place, 'data-align': align || 'center' });
const btn = (label, onclick, cls) => h('button', { class: 'btn' + (cls ? ' ' + cls : ''), type: 'button', onclick: tapGuard(onclick) }, label);
function tapGuard(fn) {
  return function (ev) {
    if (st.busy || !fn) return;
    sound.tap();
    if (hemy) hemy.play('nod');
    fn.call(this, ev);
  };
}
function facts(rows, inIdx) {
  const icons = rows.some((r) => r && r.pg);
  const dl = h('dl', { class: 'facts' + (icons ? ' icons' : '') });
  rows.forEach((r, i) => {
    if (!r) return;
    const v = typeof r.value === 'string' ? nbspLast(r.value) : r.value;
    dl.appendChild(h('div', { class: 'fr' + (r.cls ? ' ' + r.cls : ''), in: inIdx === undefined ? undefined : inIdx + i },
      h('dt', { class: r.pg ? 'has-pg' : null }, r.pg ? pg(r.pg) : null, r.label),
      h('dd', null, r.node || rich(v, r.num))));
  });
  return dl;
}

// the key card (ID-1 portrait). kind: blank | room | time
function keyCard(o) {
  const c = h('div', { class: 'card' + (o.cls ? ' ' + o.cls : '') });
  if (o.w) c.style.setProperty('--w', String(o.w));
  c.appendChild(h('div', { class: 'card-top' }, cardMark(), nfc()));
  const mid = h('div', { class: 'card-mid' });
  if (o.label) mid.appendChild(h('span', { class: 'card-label', text: o.label }));
  if (o.num) {
    const n = h('span', { class: 'card-num' + (o.time ? ' time' : '') });
    String(o.num).split('').forEach((ch) => n.appendChild(h('span', { text: ch })));
    mid.appendChild(n);
  }
  if (o.sub) mid.appendChild(h('span', { class: 'card-sub', text: o.sub }));
  c.appendChild(mid);
  const foot = h('div', { class: 'card-foot' });
  if (o.name) { foot.appendChild(h('span', { class: 'card-name', text: o.name })); }
  if (o.dates) { foot.appendChild(h('span', { class: 'card-dates', text: o.dates })); }
  if (o.footLabel) foot.appendChild(h('span', { class: 'card-label', text: o.footLabel }));
  if (o.footValue) foot.appendChild(h('span', { class: 'v' }, numify(o.footValue)));
  if (o.roomDots) foot.appendChild(h('div', { class: 'card-room' }, h('span', { class: 'card-label', text: L('room') }), h('span', { class: 'mini-dots' }, h('i'), h('i'), h('i'))));
  c.appendChild(foot);
  if (o.sheen) c.appendChild(h('i', { class: 'sheen' }));
  return c;
}

function screen(name, full) {
  const sec = h('section', { class: 'screen' + (full ? ' full' : ''), 'data-screen': name });
  return sec;
}

// ------------------------------------------------------------------------------------------------ Hemy placement (FLIP)
function placeHemy(animate) {
  if (!hemy) return;
  const sec = stage.lastElementChild;
  const s = sec && $('.hemy-slot', sec);
  if (!s) return;
  const r = s.getBoundingClientRect();
  const asp = hemy.aspect || 1;
  const w = Math.min(r.width, r.height * asp);
  const hh = w / asp;
  const al = s.dataset.align;
  const x = al === 'left' ? r.left : al === 'right' ? r.right - w : r.left + (r.width - w) / 2;
  const y = s.dataset.place === 'outcome' ? r.top + (r.height - hh) / 2 : r.bottom - hh;
  hemy.setPlacement(s.dataset.place, { left: Math.round(x), top: Math.round(y), width: Math.round(w), height: Math.round(hh) }, animate);
}
function say(ms) {   // Hemy's own text appears: talk, then listen
  if (!hemy) return;
  hemy.setState('talk');
  hemy.setSpeaking(true);
  later(() => { hemy.setSpeaking(false); if (hemy.state === 'talk') hemy.setState('listen'); }, ms || 900);
}
// waiting for the server: think after 300 ms, back to `then` when done
async function thinking(promise, then) {
  const id = setTimeout(() => hemy && hemy.setState('think'), 300);
  try { return await promise; } finally { clearTimeout(id); if (hemy && then) hemy.setState(then); }
}

// ------------------------------------------------------------------------------------------------ hotel clock, day and night
function wallFromIso(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):?(\d{2})?/.exec(String(iso || ''));
  if (!m) return null;
  return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0));
}
function nowWall() {
  if (st.clock && st.clock.wall !== null) return st.clock.wall + (performance.now() - st.clock.at);
  const d = new Date();
  return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds());
}
const pad2 = (n) => String(n).padStart(2, '0');
function hotelHM() { const d = new Date(nowWall()); return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
function hotelDayIso(offsetDays) { const d = new Date(nowWall() + (offsetDays || 0) * 864e5); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
function isNightNow() {
  const forced = P.get('time');
  if (forced === 'day' || forced === 'night') return forced === 'night';
  const hr = new Date(nowWall()).getUTCHours();
  return hr >= 22 || hr < 7;
}
async function syncClock() {
  try {
    const c = await call('/api/clock');
    const w = wallFromIso(c.now);
    if (w !== null) st.clock = { wall: w, at: performance.now(), night: !!c.night };
  } catch (e) { /* keep the local clock */ }
  if ((st.screen === 'attract' || st.screen === 'home') && applyTime() && st.screen === 'attract') {
    // night fell (or day broke) on the attract screen: its greeting and Hemy follow (K5: Hemy falls asleep)
    if (!st.busy) show('attract', { instant: true });
  }
}
function applyTime() {
  const want = isNightNow() ? 'night' : 'day';
  if (want === st.time && document.documentElement.dataset.time === want) return false;
  st.time = want;
  document.documentElement.dataset.time = want;
  if (hemy) hemy.setNight(want === 'night');
  if (hemy && st.screen === 'attract') hemy.setState(want === 'night' ? 'sleep' : 'idle');
  return true;
}
// breakfast: weekdays 06:30-10:00, weekends 07:00-11:00 (src/hotel/info.yaml); the next breakfast from now
function breakfastNext() {
  const today = parseDay(hotelDayIso(0));
  const wkEnd = (p) => p.wd === 0 || p.wd === 6;
  const end = wkEnd(today) ? '11:00' : '10:00';
  const useToday = hotelHM() < end;
  const day = useToday ? today : parseDay(hotelDayIso(1));
  const hours = wkEnd(day) ? ['07:00', '11:00'] : ['06:30', '10:00'];
  return { today: useToday, from: hours[0], to: hours[1], text: hours[0] + '–' + hours[1] };
}

// ------------------------------------------------------------------------------------------------ language and the REPLAY badge
function applyLang() {
  document.documentElement.lang = st.lang;
  const b = $('#replay-badge');
  if (b) b.textContent = L('replay');
}
async function refreshBadge() {
  let hlt = null;
  if (MOCK) {
    try { hlt = await call('/api/health'); } catch (e) { hlt = null; }
    if (hlt && hlt.mode === 'replay' && !$('#replay-badge')) document.body.appendChild(h('div', { id: 'replay-badge' }));
  } else {
    hlt = await replayBadge();   // shared/api.js creates #replay-badge in replay mode
  }
  if (hlt && typeof hlt === 'object') st.health = hlt;   // night_call, kiosk_key_idle_s: the server may be released meanwhile
  const b = $('#replay-badge');
  if (b) {
    if (hlt && hlt.mode !== 'replay') { b.remove(); return; }
    b.removeAttribute('style');
    b.className = 'kb';
    b.textContent = L('replay');
  }
}

// ------------------------------------------------------------------------------------------------ navigation
const SCREENS = {};
const FLOW = new Set(['ci-find', 'ci-walkin', 'ci-doc', 'ci-form', 'ci-notice', 'lk-room', 'lk-question', 'lk-open', 'book', 'ask']);

// What stays in the field from one screen to the next: the mark, the check-in route (only its ring moves) and the
// standing card. Everything else in the field, and the content of the work column, fades and comes in again.
function fieldParts(name) {
  if (name === 'ci-key' || name === 'lk-key' || name === 'checkout') return [];
  if (name === 'book') { const s = st.bk && st.bk.step; return s === 'done' ? [] : s === 'room' ? ['mark'] : ['mark', 'step-card']; }
  if (name === 'ci-doc') return ['mark', 'route'];
  if (name.slice(0, 3) === 'ci-') return ['mark', 'route', 'step-card'];
  return ['mark'];
}
// Leaving a screen (160 ms). The red field and the paper never fade, so the field does not blink between screens.
// Going back to the all-red attract screen, the paper slides out to the right instead.
async function leave(old, keep, toAttract) {
  const out = { duration: 160, easing: 'ease-in', fill: 'forwards' };
  const kids = (el) => (el ? Array.prototype.slice.call(el.children) : []);
  const field = $('.field', old);
  const work = $('.work', old);
  const anims = [];
  kids(field).forEach((c) => { if (!keep.some((k) => c.classList.contains(k))) anims.push(c.animate({ opacity: 0 }, out)); });
  if (work && toAttract) anims.push(work.animate([{ transform: 'none' }, { transform: 'translateX(100%)' }], { duration: 300, easing: 'cubic-bezier(.5,0,.8,.3)', fill: 'forwards' }));
  else kids(work).forEach((c) => anims.push(c.animate({ opacity: 0 }, out)));
  // R15: a hidden tab or a stalled renderer never finishes an animation; the next screen comes after 450 ms anyway
  try { await Promise.race([Promise.all(anims.map((a) => a.finished)), sleep(450)]); } catch (e) { /* cancelled */ }
}

async function show(name, params) {
  params = params || {};
  const seq = ++navSeq;
  clearTimers();
  stopSpeech();   // R8: Hemy's voice stops on every screen change
  vxDrop();   // wave 2: a recording still running is stopped and dropped on every screen change
  if (askView) { const v = askView; askView = null; v.close(); }   // the Ask conversation is forgotten (R2)
  const vg = name === 'lk-room' || name === 'lk-question' || name === 'lk-open' ? 'lk' : 'lobby';
  if (vg !== vx.group) { vxEnd(); if (vg === 'lk') { vx.hidden = {}; vx.roomFails = 0; } vx.group = vg; }
  // the timer that would have closed Hemy's talking mouth was just cleared: a new screen ends the talk (K5)
  if (hemy) { hemy.setSpeaking(false); if (hemy.state === 'talk') hemy.setState('listen'); if (hemy.setVisible) hemy.setVisible(true); }
  forgetOnLeave(st.screen, name);
  const old = stage.lastElementChild;
  const moving = !!old && !REDUCED && !params.instant;
  const keep = old && !REDUCED ? fieldParts(name).filter((c) => $('.field > .' + c, old)) : [];
  if (moving) {
    old.style.pointerEvents = 'none';
    await leave(old, keep, name === 'attract');
    if (seq !== navSeq) return;
  }
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  setUnit();
  stage.textContent = '';
  if (name === 'attract' || name === 'home') applyTime();
  const sec = SCREENS[name](params);
  tidy(sec);
  keep.forEach((c) => { const el = $('.field > .' + c, sec); if (el) el.classList.add('no-in'); });
  stage.appendChild(sec);
  // from the all-red attract screen the paper column slides in over the field
  if (moving && old.classList.contains('full') && !sec.classList.contains('full')) {
    const w = $('.work', sec);
    if (w) w.animate([{ transform: 'translateX(100%)' }, { transform: 'none' }], { duration: 520, easing: 'cubic-bezier(.16,1,.3,1)' });
  }
  st.screen = name;
  st.busy = false;
  document.body.classList.toggle('on-attract', name === 'attract');
  fitCorner(sec);
  fitWork(sec);
  placeHemy(!!old && !params.instant);
  if (sec._after) sec._after();
}

// K1 (night pass): the check-in id (cid) proves the room for the lost-key evidence. It lives on the key screen and on
// the Ask screen opened from there, and nowhere else: leaving either forgets it, so whatever the next person at the
// kiosk does is never sent with it. From the key screen to Ask only the id goes along, for one question and one request.
function forgetOnLeave(prev, next) {
  if (prev === 'ci-key' && next === 'ask' && st.ask && st.ask.context === 'checkin') st.ci = st.ci && st.ci.cid ? { cid: st.ci.cid, used: {} } : null;
  else if ((prev === 'ci-key' || prev === 'ask') && next !== prev) st.ci = null;
  else if (next === 'home') st.ci = null;   // a check-in given up half way: its id goes too (startCheckin() makes a new one)
  if (prev === 'lk-human' && next !== 'lk-human') st.call = null;   // the night call: the poll stops, the id is forgotten
}

function goAttract(cancel) {
  visit++;
  if (cancel && st.lk && st.lk.sid && !st.lk.done) api('/api/lostkey/' + encodeURIComponent(st.lk.sid) + '/cancel', {}).catch(() => {});
  st.ci = null; st.lk = null; st.bk = null; st.ask = null; st.digits = []; st.call = null;   // privacy: wipe the session
  st.speak = true;   // R8: the next guest hears Hemy again (when the hotel has the voice on)
  vxForget();   // wave 2: the recording stops (POST /api/voice/end), counters and transcripts go
  st.lang = START_LANG; st.langTap = false; applyLang();   // FR-IT.md defect 2: the next guest starts from the same language
  helloReset();   // 5 Dec: the language heard from the last guest goes too
  dropLk();
  if (hemy) { hemy.setSpeaking(false); hemy.lookAt(0, 0); }
  show('attract', { bye: true });
}

// A reload in the middle of the questions (or a browser crash) must not cost the guest one of the room's two tries:
// the id of the open session, and nothing else, is kept in sessionStorage while the questions run. It holds no room
// number and no answer, it is removed with the result, on Done and on idle, and it is ignored after 90 s.
const LK_KEY = 'hemy.lk';
function saveLk() {
  const lk = st.lk;
  if (MOCK || !lk || !lk.sid || lk.done) return;
  try { sessionStorage.setItem(LK_KEY, JSON.stringify({ sid: lk.sid, lang: st.lang, max: lk.max || 6, at: Date.now() })); } catch (e) { /* no storage: no resume */ }
}
function dropLk() { try { sessionStorage.removeItem(LK_KEY); } catch (e) { /* ignore */ } }
async function resumeLostKey() {
  let saved = null;
  try { saved = JSON.parse(sessionStorage.getItem(LK_KEY) || 'null'); } catch (e) { saved = null; }
  dropLk();
  if (MOCK || !saved || !saved.sid || !(Date.now() - Number(saved.at) < 90000)) return false;
  try {
    const q = await call('/api/lostkey/' + encodeURIComponent(saved.sid) + '/question');
    if (!q || (!q.done && !q.qid)) return false;
    if (ALL_LANGS.indexOf(saved.lang) >= 0) { st.lang = saved.lang; applyLang(); }
    st.lk = { room: null, sid: saved.sid, greeting: '', max: Number(saved.max) || 6, n: 0 };
    if (q.done) showResult(q); else show('lk-question', { q });
    return true;
  } catch (e) { return false; }
}

// idle: 90 s in a flow, 60 s elsewhere, then back to attract (and the open session is cancelled). The check-in key
// screen goes after 20 s and the Ask screen opened from it after 30 s (K1: the check-in id must not wait there for
// the next person). health.kiosk_key_idle_s, when the server sends it, replaces the 20 s; 60 or more gives this
// evening's behaviour (60 s and 90 s). The night-manager screen never leaves by itself while it waits for an answer.
let lastAct = Date.now();
['pointerdown', 'keydown', 'input'].forEach((ev) => addEventListener(ev, () => { lastAct = Date.now(); }, true));
let IDLE_TEST = 0;   // tests: ?idle=SECONDS (a test switch)
function keyIdleSetting() { const v = Number(st.health && st.health.kiosk_key_idle_s); return v >= 5 && v <= 600 ? v : 0; }
function idleLimit() {
  if (IDLE_TEST) return IDLE_TEST;
  const v = keyIdleSetting();
  if (st.screen === 'ci-key') return (v || 20) * 1000;
  if (st.screen === 'ask' && st.ask && st.ask.context === 'checkin') return v >= 60 ? 90000 : 30000;
  return FLOW.has(st.screen) ? 90000 : 60000;
}
function waitingForHelp() {
  const c = st.call;
  return !!(c && st.screen === 'lk-human' && (c.phase === 'calling' || c.phase === 'seen') && Date.now() - c.t0 < c.waitMs + 30000);
}
function startIdle() {
  IDLE_TEST = SWITCHES && P.get('idle') ? Math.max(2, Number(P.get('idle')) || 2) * 1000 : 0;
  if (SWITCHES && P.has('noidle')) return;
  setInterval(() => {
    if (!st.screen || st.screen === 'attract' || waitingForHelp()) return;
    if (Date.now() - lastAct > idleLimit()) goAttract(true);
  }, 1000);
}
// Robot kiosk without an address bar (integrator, 4 Dec): ?fs=1 asks for full screen on a tap (the browser needs a
// user gesture; Chrome 106 has Element.requestFullscreen). If the guest leaves full screen, the next tap re-enters it.
if (P.get('fs') === '1') {
  addEventListener('pointerdown', () => {
    const de = document.documentElement;
    if (document.fullscreenElement || !de.requestFullscreen) return;
    const p = de.requestFullscreen({ navigationUI: 'hide' });
    if (p && p.catch) p.catch(() => {});
  }, true);
}
// Hemy glances toward a tap on attract and home (never during the questions)
addEventListener('pointerdown', (e) => {
  if (!hemy || (st.screen !== 'home' && st.screen !== 'attract')) return;
  const x = (e.clientX / innerWidth) * 2 - 1;
  const y = (e.clientY / innerHeight) * 2 - 1;
  hemy.lookAt(x, y);
  setTimeout(() => { if (st.screen === 'home' || st.screen === 'attract') hemy.lookAt(0, 0); }, 1200);
}, true);

// ================================================================================================ ATTRACT
// the rolling greeting keeps only its newest line (T11); also when a tab comes back from the background
function keepLastLine(roll) {
  while (roll && roll.children.length > 1) roll.firstElementChild.remove();
}
document.addEventListener('visibilitychange', () => { $$('.roll', stage).forEach(keepLastLine); });
SCREENS.attract = (p) => {
  const night = isNightNow();
  const sec = screen('attract', true);
  const field = h('div', { class: 'field' });
  const clock = h('div', { class: 't-xl a-clock', in: 1 });
  const hm = hotelHM();
  hm.split('').forEach((ch) => clock.appendChild(h('span', { text: ch })));
  const greetKey = night ? 'evening' : 'hello';
  const mkLine = (lang) => h('div', { class: 'roll-line' }, h('h1', { class: 't-l', text: t(greetKey, lang) }), h('p', { class: 't-m', text: t('tapStart', lang) }));
  const roll = h('div', { class: 'roll' }, mkLine(st.lang));
  let shownLang = st.lang;   // FR-IT.md defect 1: a tap starts in the language of the greeting on screen now
  const greet = h('div', { class: 'a-greet', in: 2 }, roll);
  const langs = h('div', { class: 'langs a-langs', in: 3 });
  LANGS.forEach((lg) => langs.appendChild(h('button', {
    class: 'lang' + (lg === st.lang ? ' on' : ''), type: 'button', lang: lg,
    onclick: (ev) => { ev.stopPropagation(); begin(lg, ev, true); },
  }, LANG_NAMES[lg])));
  field.append(mark(0), clock, greet, langs, slot('attract', 'center'));
  sec.appendChild(field);
  sec.addEventListener('click', (ev) => begin(shownLang, ev));
  sec._after = () => {
    if (hemy) {
      hemy.setSpeaking(false); hemy.lookAt(0, 0);
      if (p && p.bye) { hemy.setState('goodbye'); later(() => hemy.setState(night ? 'sleep' : 'idle'), 1400); } else hemy.setState(night ? 'sleep' : 'idle');
    }
    // the clock: the changed digit pops when the minute turns
    every(() => {
      const now = hotelHM();
      const spans = $$('span', clock);
      now.split('').forEach((ch, i) => {
        if (spans[i] && spans[i].textContent !== ch) {
          spans[i].textContent = ch;
          if (!REDUCED) spans[i].animate([{ transform: 'scale(1.12)' }, { transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.16,1,.3,1)' });
        }
      });
    }, 1000);
    // The greeting rolls through the four languages every 3.2 s. T11 (5 Dec): in a tab in the background the
    // animations never ran, the old lines were never removed and all four stood on top of each other. Now exactly
    // one line is on screen by a state set here: every older line goes at each turn (and when the tab comes back),
    // the line that leaves is removed by a timer as well as by its animation, and with reduced motion or in a
    // hidden tab the lines simply swap (R15).
    let i = LANGS.indexOf(st.lang);
    every(() => {
      if (st.screen !== 'attract' || !roll.isConnected) return;
      keepLastLine(roll);
      i = (i + 1) % LANGS.length;
      const cur = roll.lastElementChild;
      const nxt = mkLine(LANGS[i]);
      shownLang = LANGS[i];
      if (REDUCED || document.hidden || !cur || !cur.animate) { if (cur) cur.replaceWith(nxt); else roll.appendChild(nxt); return; }
      roll.appendChild(nxt);
      const u = unitPx();
      cur.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: `translateY(${-u}px)` }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'forwards' })
        .finished.then(() => { cur.remove(); }).catch(() => {});
      nxt.animate([{ opacity: 0, transform: `translateY(${u}px)` }, { opacity: 1, transform: 'none' }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
      setTimeout(() => { if (cur.parentNode) cur.remove(); }, 400);
    }, 3200);
  };
  return sec;
};

function begin(lang, ev, tapped) {
  if (st.screen !== 'attract' || st.busy) return;
  st.busy = true;
  st.lang = lang;
  st.langTap = !!tapped;
  applyLang();
  if (hemy) {
    if (ev && ev.clientX !== undefined) hemy.lookAt((ev.clientX / innerWidth) * 2 - 1, (ev.clientY / innerHeight) * 2 - 1);
    hemy.setState(isNightNow() ? 'wake' : 'greet');   // wake -> greet -> listen
  }
  show('home');
}

// ================================================================================================ HELLO (5 Dec 13:45)
// The captain: "ask to say hi or just start talking in their language and then detect it and show what language
// they speak and answer in the same one". On home the guest taps the microphone and says hello. The voice service
// names the language (its acoustic label and the transcript). Hemy shows the language on a card at the top, the
// screen changes to it when it is one of the four, and Hemy greets by voice in it (a language without a voice in
// the chosen engine stays silent). Words that are more than a greeting go to Ask Hemy as before, in that language.
// A short turn is a weak label (5 Dec: one-word English answers were labelled Icelandic and Turkish). So a language
// counts when the greeting word in the transcript agrees with the label, or when the label points nowhere and the
// word is clear, or when the turn is long and the label is sure. When the word and the label disagree, Hemy asks
// and the guest taps one of the two. Nothing here is kept after the visit (goAttract).
const HELLO = {
  en: { name: 'English', hi: () => 'Hello!', line: 'I will speak English with you.', ask: 'How can I help?' },
  de: { name: 'Deutsch', hi: () => 'Hallo!', line: 'Ich spreche Deutsch mit Ihnen.', ask: 'Wie kann ich helfen?' },
  fr: { name: 'Français', hi: (n) => (n ? 'Bonsoir !' : 'Bonjour !'), line: 'Je vous parle en français.', ask: 'Comment puis-je vous aider ?' },
  it: { name: 'Italiano', hi: (n) => (n ? 'Buonasera!' : 'Buongiorno!'), line: 'Le parlo in italiano.', ask: 'Come posso aiutarLa?' },
  es: { name: 'Español', hi: () => '¡Hola!', line: 'Le hablo en español.', ask: '¿En qué puedo ayudarle?', need: 'Toque y dígame qué necesita.' },
  pt: { name: 'Português', hi: () => 'Olá!', line: 'Falo português consigo.', ask: 'Como posso ajudar?', need: 'Toque e diga-me do que precisa.' },
  nl: { name: 'Nederlands', hi: () => 'Hallo!', line: 'Ik spreek Nederlands met u.', ask: 'Waarmee kan ik u helpen?', need: 'Tik en zeg me wat u nodig hebt.' },
  pl: { name: 'Polski', hi: () => 'Witam!', line: 'Mówię po polsku.', ask: 'W czym mogę pomóc?', need: 'Proszę dotknąć i powiedzieć, w czym mogę pomóc.' },
  tr: { name: 'Türkçe', hi: () => 'Merhaba!', line: 'Sizinle Türkçe konuşuyorum.', ask: 'Size nasıl yardımcı olabilirim?', need: 'Dokunun ve neye ihtiyacınız olduğunu söyleyin.' },
  ru: { name: 'Русский', hi: () => 'Здравствуйте!', line: 'Я говорю с вами по-русски.', ask: 'Чем могу помочь?', need: 'Нажмите и скажите, что вам нужно.' },
  uk: { name: 'Українська', hi: () => 'Вітаю!', line: 'Я розмовляю з вами українською.', ask: 'Чим можу допомогти?', need: 'Натисніть і скажіть, що вам потрібно.' },
};
// [language, pattern, Cyrillic]: Latin patterns run on the transcript in lower case without accents
const HELLO_WORDS = [
  ['de', /\b(guten (tag|morgen|abend)|gruezi|gruessech|gru(ß|ss) gott|servus|moin|hoi|sali|salu)\b/],
  ['fr', /\b(bonjour|bonsoir|salut)\b/],
  ['it', /\b(buongiorno|buon giorno|buonasera|buona sera|salve)\b/],
  ['es', /\b(hola|buenos dias|buenas (tardes|noches))\b/],
  ['pt', /\b(ola|bom dia|boa (tarde|noite))\b/],
  ['nl', /\b(goedemorgen|goedemiddag|goedenavond|goedendag|goeiedag)\b/],
  ['pl', /\b(czesc|dzien dobry|dobry wieczor|witam)\b/],
  ['tr', /\b(merhaba|selam|iyi aksamlar|gunayd[ıi]n)\b/],
  ['ru', /(привет|здравствуйте|добрый (день|вечер)|доброе утро)/, true],
  ['uk', /(привіт|добрий (день|вечір)|добридень|доброго дня|вітаю)/, true],
  ['en', /\b(hello|hi|hey|good (morning|afternoon|evening))\b/],
];
let helloTimer = 0;
function helloOn() { return micOk() && !(st.health && st.health.hello === false); }
function helloWord(text) {
  const raw = String(text || '').toLowerCase();
  const lat = raw.normalize ? raw.normalize('NFD').replace(/[̀-ͯ]/g, '') : raw;
  for (let i = 0; i < HELLO_WORDS.length; i++) {
    const w = HELLO_WORDS[i];
    if (w[1].test(w[2] ? raw : lat)) return w[0];
  }
  if (/\bhallo\b/.test(lat)) return 'hallo';   // German or Dutch: the label decides
  if (/\bciao\b/.test(lat)) return 'it';
  return null;
}
// -> { lang } when Hemy is sure, { ask: [two codes] } when the greeting word and the label disagree, null when
// nothing points to a language (the words then go to Ask Hemy as before)
function helloLang(res, text) {
  const top = res && typeof res.lang === 'string' && HELLO[res.lang] ? res.lang : null;
  const p = res ? Number(res.confidence) || 0 : 0;
  const ms = res ? Number(res.speech_ms) || 0 : 0;
  let word = helloWord(text);
  if (word === 'hallo') word = top === 'nl' && p >= 0.5 ? 'nl' : 'de';
  const four = LANGS.indexOf(top) >= 0;
  const long = !!top && (four ? p >= 0.8 && ms >= 1200 : p >= 0.9 && ms >= 2000);   // the label alone: a longer turn only
  if (word && (word === top || !top || p < 0.6)) return { lang: word };
  if (word) {
    // The word and the label disagree. Measured 5 Dec 13:52 with spoken greetings on an English screen: a Polish
    // or Turkish hello came back written in English ("Good morning!", "Hello, good evening."), because the service
    // writes a short turn in the screen's language. So a greeting word in the language the transcript was written
    // in does not speak against a label that is nearly certain (p 0.998, 0.999 there; today's wrong labels on
    // one-word turns had at most 0.94). Below that Hemy asks.
    const tl = res && typeof res.transcript_lang === 'string' ? res.transcript_lang : null;
    if (p >= 0.97 && ms >= 800 && tl === word) return { lang: top };
    return long && ms >= 3000 ? { lang: top } : { ask: [top, word] };
  }
  return long ? { lang: top } : null;
}
// a greeting and nothing else: a greeting word in at most three words ("I lost my key" is a request, not a hello)
function helloOnly(words) { return !!helloWord(words) && String(words || '').trim().split(/\s+/).filter(Boolean).length <= 3; }
function helloHintText() {
  const x = st.heard && ALL_LANGS.indexOf(st.heard) < 0 ? HELLO[st.heard] : null;
  if (x && x.need) return x.need;
  return L(helloOn() && !st.helloDone ? 'helloHint' : 'homeMicHint');
}
function helloReset() {
  st.heard = null; st.helloDone = false; st.helloAsked = false; st.helloLine = null;
  helloToast(null, null);
  langSheet(false);
}
// The globe (the captain, 5 Dec 14:00: "a little icon with option to change the language just in case it recognizes
// it incorrectly"): it opens the list of every language Hemy speaks. Picking one is the same as Hemy having heard
// it: the screen changes when it has that language's texts, the card shows it, and Hemy greets in it.
let langTimer = 0;
function globeIcon() {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('class', 'globe-ico'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  ['M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18z', 'M3 12h18',
    'M12 3c2.6 2.5 3.9 5.5 3.9 9s-1.3 6.5-3.9 9c-2.6-2.5-3.9-5.5-3.9-9s1.3-6.5 3.9-9z'].forEach((d) => {
    const p = document.createElementNS(SVGNS, 'path'); p.setAttribute('d', d); s.appendChild(p);
  });
  return s;
}
function globeButton() {
  const b = h('button', { class: 'globe-btn', type: 'button', 'aria-label': L('helloWhich') }, globeIcon());
  b.addEventListener('click', (ev) => { ev.stopPropagation(); langSheet(true); });
  return b;
}
function langSheet(open) {
  const old = $('#lang-sheet');
  if (old) old.remove();
  clearTimeout(langTimer);
  if (!open || st.screen !== 'home') return;
  helloToast(null, null);
  const now = st.heard || st.lang;
  const list = h('div', { class: 'lang-sheet-list' });
  ALL_LANGS.concat(Object.keys(HELLO).filter((lg) => ALL_LANGS.indexOf(lg) < 0)).forEach((lg) => {
    if (!HELLO[lg]) return;
    list.appendChild(h('button', {
      class: 'lang-sheet-opt' + (lg === now ? ' on' : ''), type: 'button', lang: lg,
      onclick: (ev) => { ev.stopPropagation(); langSheet(false); if (st.screen === 'home') helloSet(lg, '', true); },
    }, HELLO[lg].name));
  });
  const box = h('div', { class: 'lang-sheet-box', role: 'dialog', 'aria-label': L('helloWhich') },
    h('p', { class: 'lang-sheet-q', text: L('helloWhich') }), list);
  box.addEventListener('click', (ev) => ev.stopPropagation());
  const sheet = h('div', { id: 'lang-sheet', class: 'lang-sheet', onclick: () => langSheet(false) }, box);
  document.body.appendChild(sheet);
  if (!REDUCED && sheet.animate) sheet.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 180, easing: 'ease-out' });
  langTimer = setTimeout(() => langSheet(false), 20000);
}
// the card: the language heard (4.5 s), or the two candidates to tap (12 s)
function helloToast(lang, ask) {
  const old = $('#hello-toast');
  if (old) old.remove();
  clearTimeout(helloTimer);
  const x = lang ? HELLO[lang] : null;
  if (!x && !(ask && ask.length)) return;
  const box = h('div', { id: 'hello-toast', class: 'hello-toast' + (x ? '' : ' ask'), role: 'status', 'aria-live': 'polite' });
  if (x) {
    box.append(h('span', { class: 'hello-top' }, micIcon(), h('span', { class: 'hello-name', lang, text: x.name })),
      h('span', { class: 'hello-line', lang, text: x.line }), globeButton());   // the globe: not my language
  } else {
    const row = h('span', { class: 'hello-opts' });
    ask.forEach((lg) => row.appendChild(h('button', {
      class: 'hello-opt', type: 'button', lang: lg,
      onclick: (ev) => { ev.stopPropagation(); helloToast(null, null); if (st.screen === 'home') helloSet(lg, '', true); },
    }, HELLO[lg].name)));
    box.append(h('span', { class: 'hello-q', text: L('helloWhich') }), row);
  }
  document.body.appendChild(box);
  if (!REDUCED && box.animate) box.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, easing: 'ease-out' });
  helloTimer = setTimeout(() => { if (box.parentNode) box.remove(); }, x ? 6000 : 12000);
}
// The language is known. -> true when the turn is handled here (a greeting: home again, in that language, and Hemy
// greets by voice), false when the words are more than a greeting (the caller sends them to Ask Hemy).
function helloSet(lang, words, tapped) {
  if (!HELLO[lang]) return false;
  st.heard = lang; st.helloDone = true;
  if (ALL_LANGS.indexOf(lang) >= 0) { st.lang = lang; st.langTap = !!tapped; applyLang(); }   // 5 Dec: also the extra screen languages
  helloToast(lang, null);
  if (words && !helloOnly(words)) return false;
  const x = HELLO[lang];
  st.helloLine = { text: x.hi(isNightNow()) + ' ' + x.line + ' ' + x.ask, lang };
  if (hemy) hemy.play('nod');
  show('home', { instant: true });
  return true;
}
// the lobby microphone's turn on home: true when it was a greeting and is handled here
function helloHeard(words, res) {
  if (!helloOn()) return false;
  const r = helloLang(res, words);
  if (!r) return false;
  if (r.ask) { helloToast(null, r.ask); return true; }
  return helloSet(r.lang, words, false);
}
// what Hemy says when home is drawn: the greeting in the language just heard, once per visit the invitation to say
// hello, otherwise the headline as before (R8)
function helloSpeak() {
  const line = st.helloLine;
  st.helloLine = null;
  if (line) { speakLine(line.text, false, line.lang); return; }
  if (helloOn() && !st.helloDone && !st.helloAsked) { st.helloAsked = true; speakLine(L('helloSay')); return; }
  speakLine(L('homeH'));
}

// ================================================================================================ HOME
const TILES = {
  checkin: { title: 'tCheckin', detail: 'tCheckinD', pg: 'p-suitcase', lit: true, go: () => startCheckin() },
  lost: { title: 'tLost', detail: 'tLostD', pg: 'p-key', lit: true, litNight: true, go: () => startLostKey() },
  checkout: { title: 'tCheckout', detail: 'tCheckoutD', pg: 'p-out', go: () => show('checkout') },
  breakfast: { title: 'tBreakfast', detail: 'tBreakfastD', pg: 'p-cup', go: () => show('breakfast') },
  book: { title: 'tBook', detail: 'tBookD', pg: 'p-calendar', go: () => { st.bk = { step: 'kind' }; show('book'); } },
  ask: { title: 'tAsk', detail: 'tAskD', pg: 'p-ask', go: () => { st.ask = { context: 'lobby', room: null }; show('ask'); } },
};
SCREENS.home = () => {
  const night = isNightNow();
  const sec = screen('home');
  const langs = h('div', { class: 'langs h-langs', in: 2 });
  LANGS.forEach((lg) => langs.appendChild(h('button', {
    class: 'lang' + (lg === st.lang ? ' on' : ''), type: 'button', lang: lg,
    onclick: () => { if (lg === st.lang) return; st.lang = lg; st.langTap = true; applyLang(); if (hemy) hemy.play('nod'); show('home', { instant: true }); },
  }, LANG_NAMES[lg])));
  // wave 2 B: tap and say what you need; the words go to Ask Hemy (one code path for typed and spoken)
  const hint = h('p', { class: 't-s vx-hint', text: helloHintText() });
  const hv = lobbyMic((words, res) => { if (helloHeard(words, res)) return; st.ask = { context: 'lobby', room: null, preset: words, presetVia: 'voice', presetLang: st.heard || (res && vx.mod && typeof vx.mod.heardLang === 'function' ? vx.mod.heardLang(res) : null) }; show('ask'); }, 'on-field', null, hint);
  // R8: Hemy's voice off and on for this visit (only when the hotel has it on). On a wide screen it stands in the free
  // top right corner of the field (beside the mark); on a phone under the microphone, where the column has room.
  const spk = speakerButton();
  const spkWide = !!spk && !matchMedia('(max-width: 700px), (max-height: 500px)').matches;
  // 5 Dec: the globe (every language) stands in that corner too, on every screen size, left of the speaker
  const wide = !matchMedia('(max-width: 700px), (max-height: 500px)').matches;
  const corner = wide ? h('div', { class: 'field-corner', in: 2 }, globeButton(), spkWide ? spk : null) : null;
  if (!wide) langs.insertBefore(globeButton(), langs.firstChild);   // a phone: that corner holds the hotel's mark
  sec.appendChild(h('div', { class: 'field' }, mark(0), slot('hero', 'left'),
    hv || (spk && !spkWide) ? h('div', { class: 'home-vx', in: 2 }, hv ? hv.mic : null, hv ? h('div', { class: 'home-vx-t' }, hint, hv.said) : null, spkWide ? null : spk) : null,
    corner, langs));
  const order = night ? ['lost', 'checkin', 'ask', 'breakfast', 'checkout', 'book'] : ['checkin', 'lost', 'checkout', 'breakfast', 'book', 'ask'];
  const tiles = h('div', { class: 'tiles' });
  const bf = breakfastNext();
  order.forEach((k, i) => {
    const d = TILES[k];
    const lit = night ? (d.litNight ? ' lit-night' : '') : (d.lit ? ' lit' : '');
    tiles.appendChild(h('button', {
      class: 'tile' + lit, type: 'button', in: i + 1,
      onclick: tapGuard(function () { lookToward(this); st.busy = true; d.go(); }),
    },
    h('span', { class: 't-l tile-title' }, rich(L(d.title))),
    // the breakfast detail ("07:00–11:00, Rheinsaal") may break after the hours: glued, it pushed the cup out of the tile
    h('span', { class: 'tile-foot' }, h('span', { class: 'tile-detail' }, numify(k === 'breakfast' ? L(d.detail, { hours: bf.text }) : nbspLast(L(d.detail, { hours: bf.text })))), pg(d.pg))));
  });
  sec.appendChild(h('div', { class: 'work' }, h('h1', { class: 't-l head home-h', in: 0, text: L('homeH') }), tiles));
  sec._after = () => {
    fitHome(sec);
    if (hemy && hemy.state !== 'listen') later(() => { if (st.screen === 'home') hemy.setState('listen'); }, 1400);
    helloSpeak();   // R8: Hemy's greeting, after the screen is drawn (5 Dec: or the hello lines, see HELLO)
  };
  return sec;
};
// German and French words are long (Schlüssel verloren, Petit-déjeuner): the headline keeps one line, and a tile
// title shrinks until the tile holds the title and its detail. Layout only: the rise-in transforms do not matter.
function fitHome(sec) {
  const head = $('.home-h', sec);
  if (head) fitLine(head, 0.8);
  const tiles = $$('.tile', sec);
  const gap = unitPx();   // a title never touches its detail: at least 1u of air between them
  let min = 1;
  let base = 0;
  tiles.forEach((tile) => {
    const title = $('.tile-title', tile);
    const foot = $('.tile-foot', tile);
    base = base || parseFloat(getComputedStyle(title).fontSize);
    const over = () => title.scrollWidth > title.clientWidth + 1 || tile.scrollHeight > tile.clientHeight + 1
      || foot.getBoundingClientRect().top - title.getBoundingClientRect().bottom < gap;
    let k = 1;
    while (over() && k > 0.6) { k -= 0.05; title.style.fontSize = (base * k).toFixed(1) + 'px'; }
    min = Math.min(min, k);
  });
  // one title size for the whole screen (the smallest any tile needs), so the six tiles read as one set
  if (min < 1) tiles.forEach((tile) => { $('.tile-title', tile).style.fontSize = (base * min).toFixed(1) + 'px'; });
}
// At the pixel floor (1280 px wide) the mark is wider than at scale, and the box of Hemy's corner slot would reach
// into it. The box moves toward the field edge by that much; its drawing has a wide clear margin, so the art stays
// well inside the field. The shift is kept for the key screens (no mark there), so Hemy does not hop between them.
function fitCorner(sec) {
  const s = $('.slot-corner', sec);
  const mk = $('.field > .mark', sec);
  if (!s || !mk) return;
  document.body.style.setProperty('--corner-shift', '0px');
  const over = mk.getBoundingClientRect().right + 0.5 * unitPx() - s.getBoundingClientRect().left;
  if (over > 0) document.body.style.setProperty('--corner-shift', Math.min(over, 3 * unitPx()).toFixed(1) + 'px');
}
// A work column that is too full (a 16:9 screen in the longer languages) gives up some air before its buttons leave
// their place: .tight takes a little from the margins of the facts and the note. 16:10 screens never need it.
function fitWork(sec) {
  const w = $('.work', sec);
  const foot = w && $(':scope > .push', w);
  const prev = foot && foot.previousElementSibling;
  if (!prev) return;
  // offsetTop, not the drawn box: both rows are still rising in when this runs
  if (foot.offsetTop - (prev.offsetTop + prev.offsetHeight) < 1.2 * unitPx()) w.classList.add('tight');
}
function fitLine(el, min) {
  el.style.whiteSpace = 'nowrap';
  const base = parseFloat(getComputedStyle(el).fontSize);
  for (let k = 1; el.scrollWidth > el.clientWidth + 1 && k > min; ) { k -= 0.04; el.style.fontSize = (base * k).toFixed(1) + 'px'; }
  if (el.scrollWidth > el.clientWidth + 1) { el.style.whiteSpace = ''; el.style.fontSize = ''; }   // too long: wrap at full size
}
function lookToward(el) {
  if (!hemy || !el || !el.getBoundingClientRect) return;
  const r = el.getBoundingClientRect();
  const hr = $('#hemy').getBoundingClientRect();
  const dx = (r.left + r.width / 2) - (hr.left + hr.width / 2);
  const dy = (r.top + r.height / 2) - (hr.top + hr.height / 2);
  const len = Math.hypot(dx, dy) || 1;
  hemy.lookAt(dx / len, dy / len * 0.6);
}

// ================================================================================================ CHECK-IN
const ROUTE = ['routeBooking', 'routeId', 'routeForm', 'routeKey'];
let lastRoute = -1;
function route(at, inIdx) {
  const stops = h('div', { class: 'route-stops' });
  ROUTE.forEach((k, i) => stops.appendChild(h('div', { class: 'stop' + (i < at ? ' done' : i === at ? ' here' : '') }, h('i'), h('span', { text: L(k) }))));
  const el = h('div', { class: 'route', in: inIdx }, h('div', { class: 'route-line' }), stops);
  el._at = at;
  return el;
}
function animateRoute(sec) {   // the "you are here" ring moves on from the previous stop
  const r = $('.route', sec);
  if (!r) return;
  // Prenotazione, Documento, Modulo, Chiave do not fit side by side at 1280 px: keep only the current word
  const words = $$('.stop span', r).reduce((a, sp) => a + sp.getBoundingClientRect().width, 0);
  if (words + 4.8 * unitPx() > r.getBoundingClientRect().width) r.classList.add('tight');
  const at = r._at;
  if (!REDUCED && lastRoute >= 0 && lastRoute < at) {
    const stops = $$('.stop', r);
    const a = $('i', stops[lastRoute]).getBoundingClientRect();
    const b = $('i', stops[at]).getBoundingClientRect();
    $('i', stops[at]).animate([{ transform: `translateX(${a.left - b.left}px)` }, { transform: 'none' }], { duration: 480, easing: 'cubic-bezier(.65,0,.35,1)' });
  }
  lastRoute = at;
}
function ciField(sec, at, picture) {
  const f = h('div', { class: 'field' }, mark(0), slot('corner', 'right'), picture, route(at, 3));
  sec.appendChild(f);
  return f;
}
function stepCard() {   // the card of the form and notice steps: it carries the name and the dates
  const ci = st.ci || {};
  const m = ci.match || {};
  const name = ci.fields ? (titleCase(ci.fields.given_names) + ' ' + titleCase(ci.fields.surname)).trim() : null;
  return keyCard({ cls: 'step-card', w: 20.5, label: L('yourKey'), name: name || null, dates: ci.fields && m.arrival ? dayRange(m.arrival, m.departure, st.lang) : null });
}
const titleCase = (s) => String(s || '').toLowerCase().replace(/(^|[\s-])(\S)/g, (a, b, c) => b + c.toUpperCase());

function startCheckin() {
  st.ci = { step: 'find', matches: null, query: '' };
  lastRoute = -1;
  show('ci-find');
}

SCREENS['ci-find'] = () => {
  const sec = screen('ci-find');
  ciField(sec, 0, keyCard({ cls: 'step-card', w: 20.5, label: L('yourKey') }));
  const ci = st.ci;
  const input = h('input', { class: 'input', type: 'text', placeholder: L('findPh'), autocomplete: 'off', autocapitalize: 'words', spellcheck: 'false', enterkeyhint: 'search', value: ci.query || '' });
  const results = h('div', { class: 'results' });
  const search = async () => {
    const q = input.value.trim();
    if (q.length < 2 || st.busy) return;
    ci.query = q;
    input.blur();
    st.busy = true;
    try {
      const r = await thinking(api('/api/checkin/find', { query: q, lang: st.lang }), 'listen');
      ci.matches = r.matches || [];
    } catch (e) {
      if (!e.status || e.status >= 500) { deskHelp(); return; }   // no answer from the server is not "no booking"
      ci.matches = [];
    }
    st.busy = false;
    drawResults();
  };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') search(); });
  function drawResults() {
    results.textContent = '';
    if (!ci.matches) { results.appendChild(h('p', { class: 't-s soft note', in: 3, text: L('findHint') })); return; }
    if (!ci.matches.length) { results.appendChild(h('p', { class: 't-m found-none', text: L('findNone') })); say(700); return; }
    const box = h('div', { class: 'cards' });
    ci.matches.slice(0, 3).forEach((m, i) => {
      const n = m.nights === 1 ? L('night1') : L('nightN');
      box.appendChild(h('button', { class: 'ocard', type: 'button', in: i, onclick: tapGuard(() => pickBooking(m)) },
        h('span', null, h('span', { class: 'ocard-t', text: m.name }),
          h('span', { class: 'ocard-s' }, numify(dayRange(m.arrival, m.departure, st.lang) + ' · ' + m.nights + ' ' + n + ' · ' + roomType(m.room_type, st.lang))))));
    });
    results.appendChild(box);
    fitWork(sec);   // three bookings under a two-line headline fill a 16:9 screen
  }
  drawResults();
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L('findH') }),
    h('div', { class: 'input-row-wrap', in: 1 }, input, btn(L('search'), search, 'primary')),
    results,
    h('div', { class: 'row push', in: 4 }, btn(L('back'), () => show('home')), btn(L('noBooking'), () => show('ci-walkin')))));
  sec._after = () => { animateRoute(sec); if (hemy) { hemy.setState('listen'); hemy.lookAt(0.7, 0.1); } };
  return sec;
};

async function pickBooking(m) {
  st.busy = true;
  try {
    const r = await thinking(api('/api/checkin/start', { booking_ref: m.booking_ref, lang: st.lang }), 'listen');
    st.ci = { cid: r.cid, match: Object.assign({}, m, r.stay || {}), fields: null, kind: null };
    show('ci-doc');
  } catch (e) { deskHelp(); }
}

SCREENS['ci-walkin'] = () => {
  const sec = screen('ci-walkin');
  ciField(sec, 0, keyCard({ cls: 'step-card', w: 20.5, label: L('yourKey') }));
  const w = st.ci.walk || (st.ci.walk = { first: '', nights: 1, adults: 1, children: 0, breakfast: true });
  const input = h('input', { class: 'input', type: 'text', placeholder: L('firstName'), autocomplete: 'off', autocapitalize: 'words', spellcheck: 'false', enterkeyhint: 'done', value: w.first });
  const go = btn(L('continue'), async () => {
    w.first = input.value.trim();
    if (!w.first) return;
    st.busy = true;
    try {
      const m = await thinking(api('/api/checkin/walkin', { first: w.first, lang: st.lang, nights: w.nights, adults: w.adults, children: w.children, breakfast: w.breakfast, participant: null }), 'listen');
      st.busy = false;
      pickBooking(m);
    } catch (e) { deskHelp(); }
  }, 'primary');
  const sync = () => { go.disabled = !input.value.trim(); };
  input.addEventListener('input', sync);
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') input.blur(); });
  sync();
  const choice = (key, values, labels) => {
    const box = h('div', { class: 'choices' });
    values.forEach((v, i) => box.appendChild(h('button', {
      class: 'choice' + (w[key] === v ? ' on' : ''), type: 'button',
      onclick: function () { w[key] = v; $$('.choice', box).forEach((b) => b.classList.toggle('on', b === this)); if (hemy) hemy.play('nod'); },
    }, labels ? labels[i] : h('span', { class: 'n', text: String(v) }))));
    return box;
  };
  const pair = (label, el) => h('div', { class: 'pair' }, h('span', { class: 't-s', text: label }), el);
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0 }, lines(L('walkH'))),
    h('div', { class: 'walk-name', in: 1 }, input),
    h('div', { class: 'pairs', in: 2 },
      pair(L('nights'), choice('nights', [1, 2, 3])), pair(L('adults'), choice('adults', [1, 2])),
      pair(L('children'), choice('children', [0, 1, 2])), pair(L('breakfast'), choice('breakfast', [true, false], [L('yes'), L('no')]))),
    h('div', { class: 'row push', in: 4 }, btn(L('back'), () => show('ci-find')), h('span', { class: 'grow' }), go)));
  sec._after = () => { animateRoute(sec); if (hemy) { hemy.setState('listen'); hemy.lookAt(0.7, 0.1); } };
  return sec;
};

function docDrawing(kind) {
  const d = h('div', { class: 'doc' + (kind === 'id_card' ? ' idc' : ''), in: 1 });
  const bars = kind === 'id_card' ? [[34, 0], [62, 0], [26, 1], [48, 0], [40, 1]] : [[30, 0], [62, 0], [22, 1], [54, 0], [26, 1], [70, 0], [18, 1], [44, 0], [24, 1], [36, 0]];
  bars.forEach((b) => { const e = h('i', { class: 'bar' }); e.style.width = b[0] + '%'; if (b[1]) e.style.marginTop = 'var(--u)'; d.appendChild(e); });
  d.append(h('i', { class: 'gap' }), h('i', { class: 'mrz' }), h('i', { class: 'mrz' }), h('i', { class: 'scan' }));
  return d;
}

SCREENS['ci-doc'] = (p) => {
  const ci = st.ci;
  const sec = screen('ci-doc');
  const field = ciField(sec, 1, docDrawing(ci.kind || 'passport'));
  const work = h('div', { class: 'work' });
  sec.appendChild(work);
  const choose = () => {
    work.textContent = '';
    const card = (kind, label, icon, i) => h('button', { class: 'ocard tall', type: 'button', in: i, onclick: tapGuard(() => read(kind)) }, pg(icon), h('span', { class: 'ocard-t', text: label }));
    work.append(
      h('h1', { class: 't-l head', in: 0, text: L('docH') }),
      h('div', { class: 'cards two' }, card('passport', L('passport'), 'p-passport', 1), card('id_card', L('idCard'), 'p-idcard', 2)),
      h('p', { class: 't-s soft note', in: 3, text: L('docNote') }),
      h('div', { class: 'row push', in: 4 }, btn(L('back'), () => show('ci-find'))));
  };
  const showFields = (f) => {
    work.textContent = '';
    work.append(
      h('h1', { class: 't-l head', in: 0, text: L('docIsYou') }),
      facts([
        { label: L('surname'), value: titleCase(f.surname) },
        { label: L('givenNames'), value: titleCase(f.given_names) },
        { label: L('nationality'), value: countryName(f.nationality, st.lang) },
        { label: L('birthDate'), value: birthDate(f.birth_date, st.lang), num: true },
        { label: L('document'), value: L('docValid', { num: f.document_number_masked, exp: monthYear(f.expiry) }), num: true },
      ], 1),
      h('div', { class: 'row push', in: 6 }, btn(L('back'), () => { ci.fields = null; choose(); }), h('span', { class: 'grow' }), btn(L('thatsMe'), () => show('ci-form'), 'primary')));
    say();
  };
  async function read(kind) {
    st.busy = true;
    ci.kind = kind;
    const old = $('.doc', field);
    const fresh = docDrawing(kind);
    fresh.classList.add('no-in');
    old.replaceWith(fresh);
    $$('.ocard', work).forEach((b) => { b.disabled = true; });
    const noteEl = $('.note', work);   // "Reading the sample document." takes the place of the note under the cards
    if (noteEl) noteEl.textContent = L('docReading');
    if (hemy) { hemy.setState('work'); hemy.lookAt(-0.4, 0.8); }
    const scan = $('.scan', fresh);
    let sweep = null;
    if (!REDUCED) {
      const travel = fresh.getBoundingClientRect().height - scan.getBoundingClientRect().height;
      scan.style.opacity = '1';
      sweep = scan.animate([{ transform: 'translateY(0)' }, { transform: `translateY(${travel}px)` }], { duration: 1600, easing: 'ease-in-out', iterations: Infinity, direction: 'alternate' });
    }
    const t0 = performance.now();
    try {
      const r = await api('/api/checkin/' + encodeURIComponent(ci.cid) + '/document', { kind });
      const wait = Math.max(0, 1300 - (performance.now() - t0));
      await sleep(wait);
      if (st.screen !== 'ci-doc') return;
      if (sweep) sweep.cancel();
      scan.style.opacity = '0';
      ci.fields = r.fields;
      if (hemy) { hemy.lookAt(0.7, 0.1); hemy.setState('listen'); }
      st.busy = false;
      showFields(r.fields);
    } catch (e) { deskHelp(); }
  }
  if (p.read && ci.fields) showFields(ci.fields); else choose();
  sec._after = () => { animateRoute(sec); if (hemy) { hemy.setState('listen'); hemy.lookAt(0.7, 0.1); } };
  return sec;
};

SCREENS['ci-form'] = () => {
  const ci = st.ci;
  const f = ci.fields || {};
  const reg = ci.reg || (ci.reg = { city: '', country: countryName(f.nationality, st.lang), purpose: 'leisure' });
  const sec = screen('ci-form');
  ciField(sec, 2, stepCard());
  const city = h('input', { class: 'input', type: 'text', placeholder: L('cityPh'), autocomplete: 'off', autocapitalize: 'words', spellcheck: 'false', enterkeyhint: 'next', value: reg.city });
  const country = h('input', { class: 'input', type: 'text', placeholder: L('country'), autocomplete: 'off', autocapitalize: 'words', spellcheck: 'false', enterkeyhint: 'done', value: reg.country });
  city.addEventListener('keydown', (e) => { if (e.key === 'Enter') country.focus(); });
  country.addEventListener('keydown', (e) => { if (e.key === 'Enter') country.blur(); });
  const purpose = h('div', { class: 'choices' });
  [['leisure', 'leisure'], ['business', 'business']].forEach(([v, k]) => purpose.appendChild(h('button', {
    class: 'choice' + (reg.purpose === v ? ' on' : ''), type: 'button',
    onclick: function () { reg.purpose = v; $$('.choice', purpose).forEach((b) => b.classList.toggle('on', b === this)); if (hemy) hemy.play('nod'); },
  }, L(k))));
  const fullName = titleCase(f.given_names) + ' ' + titleCase(f.surname);
  const next = () => { reg.city = city.value.trim(); reg.country = country.value.trim(); show('ci-notice'); };
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L('formH') }),
    facts([
      { label: L('cityCountry'), cls: 'input-row', node: h('div', { class: 'row' }, city, country) },
      { label: L('purpose'), cls: 'input-row', node: purpose },
      { label: L('fromDoc'), node: numify(L('fromDocV', { name: fullName, country: countryName(f.nationality, st.lang), date: birthDate(f.birth_date, st.lang) })) },
    ], 1),
    h('p', { class: 't-s soft note', in: 4, text: L('formLaw') }),
    h('div', { class: 'row push', in: 5 }, btn(L('back'), () => show('ci-doc', { read: true })), h('span', { class: 'grow' }), btn(L('continue'), next, 'primary'))));
  sec._after = () => { animateRoute(sec); if (hemy) { hemy.setState('listen'); hemy.lookAt(0.7, 0.1); } };
  return sec;
};

SCREENS['ci-notice'] = () => {
  const sec = screen('ci-notice');
  ciField(sec, 3, stepCard());
  // the address of the privacy page is shown only when a guest's phone could open it (never localhost or a LAN IP)
  const local = !location.hostname || /^(localhost$|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|\[?::1|0\.0\.0\.0)/.test(location.hostname) || /\.local$/.test(location.hostname);
  const getKey = async () => {
    const ci = st.ci; const f = ci.fields || {}; const reg = ci.reg || {};
    st.busy = true;
    const registration = { surname: f.surname, given_names: f.given_names, nationality: f.nationality, birth_date: f.birth_date,
      address_city: reg.city || '', address_country: reg.country || '', travel_purpose: reg.purpose || 'leisure' };
    try {
      if (hemy) hemy.setState('work');
      const r = await api('/api/checkin/' + encodeURIComponent(ci.cid) + '/confirm', { registration, notice_ack: true });
      ci.result = r;
      show('ci-key');
    } catch (e) { deskHelp(); }
  };
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L('noticeH') }),
    h('p', { class: 't-m soft body lead', in: 1, text: L('noticeP') }),
    local ? null : h('p', { class: 't-s soft note', in: 2 }, L('noticeLink') + ': ', h('b', { class: 'n', text: location.host + '/privacy' })),
    // K6: the whole notice is readable here, in the guest's language (it used to point to the reception)
    h('div', { class: 'row pv-row', in: 3 }, btn(L('pvBtn'), openPrivacy)),
    h('div', { class: 'row push', in: 4 }, btn(L('back'), () => show('ci-form')), h('span', { class: 'grow' }), btn(L('getKey'), getKey, 'primary'))));
  sec._after = () => { animateRoute(sec); say(); };
  return sec;
};

// K6: the privacy notice on the kiosk itself, in four languages: a summary of /privacy in the kiosk's words, covering
// the whole screen (Hemy steps aside while it is open). Fixed strings only. Back, or any screen change, closes it.
function openPrivacy() {
  const sec = stage.lastElementChild;
  if (!sec || $('.pv-sheet', sec)) return;
  const close = () => { sheet.remove(); sec.classList.remove('pv-open'); if (hemy && hemy.setVisible) hemy.setVisible(true); };
  const sheet = h('div', { class: 'pv-sheet', role: 'dialog', 'aria-modal': 'true', lang: st.lang },
    h('div', { class: 'pv-top' }, h('h1', { class: 't-l', text: L('pvH') }), btn(L('back'), close, 'primary')),
    h('p', { class: 't-m pv-hero', text: L('pvHero') }),
    facts([
      { label: L('pvAskL'), value: L('pvAskV') },
      { label: L('pvWhoL'), value: L('pvWhoV') },
      { label: L('pvNeverL'), value: L('pvNeverV') },
      { label: L('pvStaffL'), value: L('pvStaffV') },
      { label: L('pvHumanL'), value: L('pvHumanV', { num: NIGHT_NUMBER.replace(/ /g, '\u00a0') }), num: true },   // the number never breaks
    ]));
  sec.appendChild(sheet);
  sec.classList.add('pv-open');   // the screen under the sheet is hidden (and out of the accessibility tree)
  tidy(sheet);
  if (hemy && hemy.setVisible) hemy.setVisible(false);
  // no scrolling on the kiosk: a notice too long for a 16:9 screen gives up air, then a step of type size
  if (sheet.scrollHeight > sheet.clientHeight + 1) sheet.classList.add('tight');
  if (sheet.scrollHeight > sheet.clientHeight + 1) sheet.classList.add('tighter');
  if (!REDUCED) sheet.animate([{ opacity: 0, transform: `translateY(${2 * unitPx()}px)` }, { opacity: 1, transform: 'none' }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
}

SCREENS['ci-key'] = () => {
  const ci = st.ci; const r = ci.result || {}; const f = ci.fields || {}; const m = ci.match || {};
  const sec = screen('ci-key');
  const until = parseDay(r.key && r.key.valid_until);
  const card = keyCard({ label: L('room'), num: r.room, footLabel: L('validUntil'), footValue: until ? shortDate(r.key.valid_until, st.lang) + ', ' + until.time : '', sheen: true });
  sec.appendChild(h('div', { class: 'field' }, slot('corner', 'right'), h('div', { class: 'mint' }, card), h('i', { class: 'slot' })));
  const first = titleCase(f.given_names || (m.name || '').split(' ').slice(-1)[0] || '').split(' ')[0];
  const bf = r.breakfast || {};
  const co = r.checkout || {};
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0 }, lines(first ? L('keyH', { first }) : L('keyHnoName'))),
    facts([
      { pg: 'p-lift', label: L('room'), node: h('span', null, h('b', { class: 'n', text: r.room }), numify(L('roomV', { room: '', floor: floorText(r.floor, st.lang) }).replace(/^, /, ', '))) },
      r.wifi && { pg: 'p-wifi', label: L('wifi'), node: h('span', null, h('b', { text: r.wifi.network }), ', ', L('wifiV', { net: '', pw: '' }).replace(/^, /, '').trim() + ' ', h('b', { class: 'n', text: r.wifi.password })) },
      { pg: 'p-cup', label: L('breakfast'), value: L(bf.included ? 'bfIncl' : 'bfNot', { hours: bf.hours || '', where: bf.where || '' }), num: true },
      { pg: 'p-out', label: L('checkout'), value: L('checkoutV', { date: longDate(co.day, st.lang), time: co.time || '11:00' }), num: true },
      { pg: 'p-key', label: L('yourKey'), value: L('keyUse') },
    ], 1),
    h('p', { class: 't-s soft note demo-note', in: 6, text: L('demoCard') }),
    h('div', { class: 'row push', in: 6 },
      btn(L('askSomething'), () => { st.ask = { context: 'checkin', room: r.room }; show('ask'); }),
      h('span', { class: 'grow' }),
      btn(L('done'), () => goAttract(false), 'primary'))));
  sec._after = () => {
    if (hemy) { hemy.setState('listen'); hemy.lookAt(-0.5, 0.8); }
    mintCard(card, { delay: 250, dur: 1000, stampAt: 1100, stagger: 120 }, () => cheer());
    lastRoute = -1;
  };
  return sec;
};

// the key is there: Hemy celebrates, points at the card (down-left of its corner), then stays happy
function cheer() {
  if (!hemy) return;
  hemy.setState('celebrate');
  later(() => { hemy.play('point'); }, 2300);
}
// the card rises out of the slot, the numerals stamp in, a sheen passes, then the arcs pulse
function mintCard(card, o, onLanded) {
  const nums = $$('.card-num span', card);
  const landed = o.stampAt + Math.max(0, nums.length - 1) * o.stagger + 320;
  if (sound.enabled) {
    nums.forEach((s, i) => later(() => sound.stamp(), REDUCED ? 0 : o.stampAt + i * o.stagger));
    later(() => sound.mint(), REDUCED ? 0 : landed);
  }
  if (REDUCED) { if (onLanded) onLanded(); return; }
  card.animate([{ transform: 'translateY(108%)' }, { transform: 'translateY(8%)' }], { duration: o.dur, delay: o.delay, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
  nums.forEach((s, i) => s.animate([{ transform: 'scale(1.5)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, delay: o.stampAt + i * o.stagger, easing: 'cubic-bezier(.3,1.5,.5,1)', fill: 'backwards' }));
  const foot = $('.card-foot', card);
  if (foot) foot.animate([{ opacity: 0, transform: 'translateY(20%)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay: o.stampAt + 200, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
  const sheen = $('.sheen', card);
  if (sheen) sheen.animate([{ opacity: 1, transform: 'translateX(-190%) skewX(-12deg)' }, { opacity: 1, transform: 'translateX(280%) skewX(-12deg)' }], { duration: 900, delay: Math.max(1500, landed), easing: 'ease-in-out' });
  if (o.arcs) $$('.nfc path', card).forEach((p, i) => p.animate([{ opacity: 1 }, { opacity: 0.2, offset: 0.3 }, { opacity: 1 }], { duration: 1500, delay: landed + 150 + i * 150, iterations: 3, easing: 'ease-in-out' }));
  if (onLanded) later(onLanded, landed);
}

// ================================================================================================ ASK HEMY
SCREENS.ask = () => {
  const a = st.ask || (st.ask = { context: 'lobby', room: null });
  const sec = screen('ask');
  sec.dataset.lang = st.lang;
  const first = a.preset ? { text: a.preset, via: a.presetVia || 'text', heardLang: a.presetLang || null } : null;
  a.preset = null; a.presetVia = null; a.presetLang = null;
  // Saturday: Ask Hemy is a conversation in its own module (src/web/kiosk/ask.js; its head comment says what each
  // member of this ctx means). show() closes it on every screen change (idle, Done, the lost-key jump, goAttract).
  askView = mountAsk(sec, {
    lang: () => st.lang,
    api: {
      ask: (body) => api('/api/assistant/ask', body, { timeoutMs: 12500 }),
      request: (body) => api('/api/assistant/request', body),
      call: (body) => api('/api/assistant/call', body, { timeoutMs: 8000 }),   // B3: "Call the night manager"
    },
    voice: vx.mod ? {
      create: (o) => vx.mod.createVoice(o),
      status: () => (!voiceWanted() ? 'off' : vx.denied ? 'denied' : (vx.noDevice || !vx.supported) ? 'nomic' : 'ok'),
      report: (kind) => { if (kind === 'denied') vx.denied = true; else if (kind === 'nomic') vx.noDevice = true; },
      source: () => (st.langTap ? 'tap' : 'default'),
      heardLang: typeof vx.mod.heardLang === 'function' ? vx.mod.heardLang : undefined,
    } : null,
    speakOn: () => speechReady(),
    speak: (text, lang) => { if (!speechReady() || vx.turn) return Promise.resolve(false); try { return Promise.resolve(sp.obj.speak(text, lang)).catch(() => false); } catch (e) { return Promise.resolve(false); } },
    stopSpeaking: () => stopSpeech(),
    speakToggle: { allowed: () => speechWanted() && !!sp.obj && sp.ok, set: (on) => { st.speak = !!on; if (!on) stopSpeech(); } },
    hemy: (w) => {
      if (!hemy) return;
      if (w === 'say') say(900);
      else if (w === 'happy') hemy.play('happy');
      else if (w === 'speaking') { hemy.setState('talk'); hemy.setSpeaking(true); }
      else if (w === 'quiet') { hemy.setSpeaking(false); if (hemy.state === 'talk') hemy.setState('listen'); }
      else if (w === 'hide') { if (hemy.setVisible) hemy.setVisible(false); }
      else if (w === 'show') { if (hemy.setVisible) hemy.setVisible(true); placeHemy(false); }
      else hemy.setState(w);
    },
    activity: () => { lastAct = Date.now(); },
    home: () => (a.context === 'checkin' ? goAttract(false) : show('home')),
    startLostKey: () => startFromAsk(),
    catalog: () => st.catalog,
    context: () => ({ context: a.context === 'checkin' ? 'checkin' : 'lobby', room: a.room || null, proof: (kind) => proof(a, kind) }),
    first,
    hotelNow: () => nowWall(),
    night: () => isNightNow(),
    nightNumber: NIGHT_NUMBER,
    tap: () => { sound.tap(); if (hemy) hemy.play('nod'); },
  });
  sec._after = () => { if (hemy) { hemy.setState('listen'); hemy.lookAt(0.7, -0.1); } };
  return sec;
};
// Where a request comes from, for the server: `cid` is the check-in of this visit (the only proof the kiosk has that
// the room is the guest's own), `via` says whether the guest came from the check-in key screen or from the lobby.
// K1: the id goes with the first question ('ask') and the first request ('request') only, as "Ask me one thing" says.
function proof(a, kind) {
  const ci = st.ci;
  const own = !!(a && a.context === 'checkin' && ci && ci.cid && ci.used && !ci.used[kind]);
  if (own) ci.used[kind] = true;
  return { cid: own ? ci.cid : null, via: own ? 'checkin' : 'lobby' };
}

// ================================================================================================ BOOK
const BOOK_KINDS = [
  { kind: 'table_booking', label: 'bkTable', name: 'bkTableN', pg: 'p-cup', times: ['18:30', '19:00', '19:30', '20:00', '20:30', '21:00'] },
  { kind: 'spa_booking', label: 'bkSpa', name: 'bkSpaN', pg: 'p-calendar', times: ['09:00', '11:00', '14:00', '16:00', '18:00', '19:30'] },
  { kind: 'taxi', label: 'bkTaxi', name: 'bkTaxiN', pg: 'p-taxi', times: null },
  { kind: 'wake_up', label: 'bkWake', name: 'bkWakeN', pg: 'p-bell', times: ['06:00', '06:30', '07:00', '07:30', '08:00', '08:30'] },
];
// R13 (T1, 5 Dec): a request can carry a day as well as a time, today up to six days ahead, when the server takes it
// (/api/catalog "request_day": true). A wake-up call starts on tomorrow, everything else on today.
function requestDays() { return !!(st.catalog && st.catalog.request_day === true); }
function dayLabel(iso) {
  if (iso === hotelDayIso(0)) return L('today');
  if (iso === hotelDayIso(1)) return L('tomorrow');
  return shortDate(iso, st.lang);
}
function taxiTimes() {   // the next six half hours from the hotel clock
  const d = new Date(nowWall());
  let m = d.getUTCHours() * 60 + d.getUTCMinutes() + 20;
  m = Math.ceil(m / 30) * 30;
  const out = [];
  for (let i = 0; i < 6; i++) { const x = (m + i * 30) % 1440; out.push(pad2(Math.floor(x / 60)) + ':' + pad2(x % 60)); }
  return out;
}
SCREENS.book = () => {
  const b = st.bk || (st.bk = { step: 'kind' });
  const def = BOOK_KINDS.find((k) => k.kind === b.kind);
  const sec = screen('book');
  const work = h('div', { class: 'work' });
  if (b.step === 'room') {
    sec.appendChild(roomField());
    work.append(h('h1', { class: 't-l head', in: 0, text: L('bookRoomH') }), h('p', { class: 't-m soft body lead', in: 1, text: L('bookRoomP') }),
      keypad(async (room) => {
        b.room = room;
        st.busy = true;
        try {
          const pad = $('.pad', stage);
          if (pad) pad.classList.add('busy');
          const body = { room, kind: b.kind, detail: b.time || b.detail || '', lang: st.lang, cid: null, via: 'lobby' };
          if (b.day && requestDays()) body.day = b.day;   // R13: only when the server takes it
          const r = await thinking(api('/api/assistant/request', body), 'listen');
          b.confirmation = r.confirmation || '';
          b.step = 'done';
          show('book');
        } catch (e) { b.failed = true; b.step = 'done'; show('book'); }
      }));
  } else if (b.step === 'done') {
    const time = b.time || (/(\d{2}:\d{2})/.exec(b.detail || '') || [])[1] || '';
    const card = keyCard({ label: def ? L(def.name) : '', num: time || null, time: true, roomDots: true, sheen: true });
    sec.appendChild(h('div', { class: 'field' }, slot('corner', 'right'), h('div', { class: 'mint' }, card), h('i', { class: 'slot' })));
    const tomorrow = time && (b.kind === 'wake_up' || time < hotelHM());
    const when = b.day && requestDays() && time ? dayLabel(b.day) + ', ' + time : null;   // R13: the day the guest chose
    add(work, [   // add() skips what is missing (Element.append would print "null")
      h('h1', { class: 't-l head', in: 0, text: b.failed ? L('deskH') : L('bookedH') }),
      h('p', { class: 't-m soft body lead', in: 1 }, rich(b.failed ? L('actionFailed') : b.confirmation, true)),
      b.failed ? null : facts([
        time && { pg: 'p-calendar', label: L('bkWhenL'), value: when || L(tomorrow ? 'bkWhenTomorrow' : 'bkWhenToday', { time }), num: true },
        { pg: 'p-ask', label: L('bkChangeL'), value: L('bkChangeV') },
      ], 2),
      h('div', { class: 'row push', in: 4 }, h('span', { class: 'grow' }), btn(L('done'), () => goAttract(false), 'primary'))]);
    sec._after = () => {
      if (hemy) { hemy.setState(b.failed ? 'reassure' : 'listen'); hemy.lookAt(-0.5, 0.8); }
      if (!b.failed) mintCard(card, { delay: 250, dur: 1000, stampAt: 1100, stagger: 90, arcs: true }, () => hemy && hemy.setState('happy'));
    };
    sec.appendChild(work);
    return sec;
  } else {
    const card = keyCard({ cls: 'step-card', w: 20.5, label: def ? L(def.name) : L('tBook'), num: b.time || null, time: true });
    sec.appendChild(h('div', { class: 'field' }, mark(0), slot('corner', 'right'), card));
    if (b.step === 'kind') {
      const kinds = h('div', { class: 'kinds', in: 1 });
      BOOK_KINDS.forEach((k) => kinds.appendChild(h('button', { class: 'ocard', type: 'button', onclick: tapGuard(() => { b.kind = k.kind; b.step = 'time'; show('book'); }) }, pg(k.pg), h('span', { class: 'ocard-t', text: L(k.label) }))));
      work.append(h('h1', { class: 't-l head', in: 0, text: L('bookH') }), kinds, h('p', { class: 't-s soft note', in: 2 }, numify(L('bookHint'))),
        h('div', { class: 'row push', in: 4 }, btn(L('back'), () => show('home'))));
    } else {
      const withDay = requestDays();
      if (withDay && !b.day) b.day = hotelDayIso(b.kind === 'wake_up' ? 1 : 0);
      const times = h('div', { class: 'times', in: 1 });
      const drawTimes = () => {
        times.textContent = '';
        const today = !withDay || b.day === hotelDayIso(0);
        const list = def.times || (today ? taxiTimes() : ['06:00', '07:00', '08:00', '10:00', '14:00', '18:00']);
        list.forEach((tm) => {
          // today, a time that has passed cannot be booked (a wake-up call without a day stays "tomorrow", as before)
          const past = withDay && today && tm <= hotelHM() && b.kind !== 'taxi';
          times.appendChild(h('button', { class: 'key', type: 'button', disabled: past, onclick: tapGuard(() => { b.time = tm; b.step = 'room'; show('book'); }) }, tm));
        });
      };
      drawTimes();
      let days = null;
      if (withDay) {
        days = h('div', { class: 'choices days', in: 1, role: 'group', 'aria-label': L('bkDayL') });
        days.style.flexWrap = 'wrap';
        days.style.marginTop = 'calc(2 * var(--u))';
        for (let k = 0; k <= 6; k++) {
          const iso = hotelDayIso(k);
          days.appendChild(h('button', {
            class: 'choice' + (b.day === iso ? ' on' : ''), type: 'button', 'data-day': iso,
            onclick: function () { b.day = iso; $$('.choice', days).forEach((x) => x.classList.toggle('on', x === this)); drawTimes(); if (hemy) hemy.play('nod'); },
          }, numify(dayLabel(iso))));
        }
      }
      work.append(h('h1', { class: 't-l head', in: 0 }, lines(L(def.label) + '.\n' + L(withDay ? 'bookWhenH' : 'bookTimeH'))), days, times,
        h('div', { class: 'row push', in: 4 }, btn(L('back'), () => { b.step = 'kind'; b.time = null; b.day = null; show('book'); })));
    }
  }
  sec.appendChild(work);
  sec._after = sec._after || (() => { if (hemy) { hemy.setState('listen'); hemy.lookAt(0.7, 0.1); } });
  return sec;
};

// ================================================================================================ CHECK-OUT, BREAKFAST
SCREENS.checkout = () => {
  const sec = screen('checkout');
  const card = keyCard({ label: L('coCard'), footLabel: 'Hotel Apertus Basel', footValue: L('coCardFoot') });
  sec.appendChild(h('div', { class: 'field' }, slot('corner', 'right'), h('div', { class: 'mint' }, card), h('i', { class: 'slot' })));
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L('coH') }),
    h('p', { class: 't-m soft body lead', in: 1, text: L('coP') }),
    facts([
      { pg: 'p-key', label: L('coKeyL'), value: L('coKeyV') },
      { pg: 'p-ask', label: L('coBillL'), value: L('coBillV') },
      { pg: 'p-out', label: L('coLateL'), value: L('coLateV'), num: true },
      { pg: 'p-suitcase', label: L('coLuggageL'), value: L('coLuggageV') },
    ], 2),
    h('div', { class: 'row push', in: 6 }, btn(L('back'), () => show('home')), h('span', { class: 'grow' }), btn(L('done'), () => goAttract(false), 'primary'))));
  sec._after = () => {
    if (hemy) { hemy.setState('listen'); hemy.lookAt(-0.5, 0.8); }
    if (!REDUCED) card.animate([{ transform: 'translateY(8%)' }, { transform: 'translateY(8%)', offset: 0.3 }, { transform: 'translateY(46%)' }], { duration: 1500, delay: 400, easing: 'cubic-bezier(.65,0,.35,1)', fill: 'forwards' });
  };
  return sec;
};

SCREENS.breakfast = () => {
  const bf = breakfastNext();
  const sec = screen('breakfast');
  sec.appendChild(h('div', { class: 'field' }, mark(0), slot('corner', 'right'),
    h('div', { class: 'bf-times', in: 1 }, h('span', { class: 't-xl', text: bf.from }), h('span', { class: 't-xl', text: bf.to }), h('span', { class: 't-m', text: 'Rheinsaal' }))));
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L(bf.today ? 'bfHToday' : 'bfH') }),
    facts([
      { pg: 'p-lift', label: L('bfWhereL'), value: L('bfWhereV') },
      { pg: 'p-cup', label: L('bfHoursL'), value: L('bfHoursV'), num: true },
      { pg: 'p-calendar', label: L('bfPriceL'), value: L('bfPriceV'), num: true },
      { pg: 'p-bell', label: L('bfWhatL'), value: L('bfWhatV') },
    ], 1),
    h('div', { class: 'row push', in: 6 },
      btn(L('bfAsk'), () => { st.ask = { context: 'lobby', room: null, preset: L('qBreakfast') }; show('ask'); }),
      h('span', { class: 'grow' }), btn(L('done'), () => show('home'), 'primary'))));
  // "See you at breakfast": a playful wink once the times are in (K5; never in the lost-key flow)
  sec._after = () => { if (hemy) { hemy.setState('listen'); hemy.lookAt(-0.5, 0.4); later(() => hemy.play('wink'), 900); } };
  return sec;
};

// ================================================================================================ LOST KEY
function startLostKey(o) {
  st.lk = { room: null, sid: null };
  st.digits = [];
  if (hemy && !(o && o.fromAsk)) { hemy.setState('sad'); }
  show('lk-room', o && o.fromAsk ? { fromAsk: true } : {});
}
function roomField() {
  const dots = h('div', { class: 'dots' });
  const f = h('div', { class: 'field' }, mark(0), slot('corner', 'right'),
    h('div', { class: 't-l dots-label', in: 1, text: L('room') }), dots,
    h('p', { class: 't-s dots-note', in: 2, text: L('dotsNote') }));
  f._dots = dots;
  drawDots(dots, false);
  return f;
}
// R10 (T8, 5 Dec): the pad took 4 digits and showed 3 dots. It now takes at most as many digits as the hotel's longest
// room number (/api/catalog room_digits_max; 4 when the server does not say), and shows exactly that many places:
// a filled dot for each digit typed, an empty ring for each place left. A spoken number follows the same limit.
function roomMax() {
  const v = Number(st.catalog && st.catalog.room_digits_max);
  return v >= 1 && v <= 8 ? Math.floor(v) : 4;
}
function roomMin() { return Math.min(3, roomMax()); }
function roomOk(s) { return new RegExp('^\\d{' + roomMin() + ',' + roomMax() + '}$').test(String(s || '')); }
function drawDots(box, popLast) {
  if (!box) return;
  box.textContent = '';
  const max = roomMax();
  box.dataset.max = String(max);
  for (let i = 0; i < max; i++) {
    const filled = i < st.digits.length;
    const s = h('i', { class: 'dot' + (filled ? '' : ' empty') });
    // an empty place is a ring (inline: needs no rule in kiosk.css), the same size as a dot
    if (!filled) { s.style.background = 'transparent'; s.style.boxShadow = 'inset 0 0 0 calc(.5 * var(--u)) var(--c-field-ink)'; s.style.opacity = '.55'; }
    box.appendChild(s);
    if (filled && popLast && i === st.digits.length - 1 && !REDUCED) s.animate([{ transform: 'scale(0)' }, { transform: 'none' }], { duration: 220, easing: 'cubic-bezier(.3,1.5,.5,1)' });
  }
}
function keypad(onGo) {
  const pad = h('div', { class: 'pad', in: 2 });
  const go = h('button', { class: 'key word go', type: 'button' }, L('continue'));
  const sync = () => { go.disabled = st.digits.length < roomMin(); };
  const dotsBox = () => $('.dots', stage);
  const push = (d) => { if (st.digits.length >= roomMax()) return; st.digits.push(String(d)); drawDots(dotsBox(), true); sync(); };
  const pop = () => { st.digits.pop(); drawDots(dotsBox(), false); sync(); };
  for (let d = 1; d <= 9; d++) pad.appendChild(h('button', { class: 'key', type: 'button', onclick: tapGuard(() => push(d)) }, h('span', { class: 'n', text: String(d) })));
  pad.appendChild(h('button', { class: 'key word', type: 'button', onclick: tapGuard(() => pop()) }, L('delete')));
  pad.appendChild(h('button', { class: 'key', type: 'button', onclick: tapGuard(() => push(0)) }, h('span', { class: 'n', text: '0' })));
  go.addEventListener('click', tapGuard(() => { if (st.digits.length < roomMin()) return; pad.classList.add('busy'); onGo(st.digits.join('')); }));
  pad.appendChild(go);
  // a laptop or a phone with a keyboard: digits, Backspace and Enter type on the pad too ("the typing doesn't work")
  pad._key = (e) => {
    if (!pad.isConnected || st.busy || pad.classList.contains('busy') || $('.sheet', stage)) return;
    const a = document.activeElement;
    if (a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA' || (a.tagName === 'BUTTON' && e.key === 'Enter'))) return;
    if (/^[0-9]$/.test(e.key)) { e.preventDefault(); push(e.key); } else if (e.key === 'Backspace') { e.preventDefault(); pop(); } else if (e.key === 'Enter' && !go.disabled) { e.preventDefault(); go.click(); }
  };
  sync();
  return pad;
}
addEventListener('keydown', (e) => { const pad = $('.pad', stage); if (pad && pad._key && !e.ctrlKey && !e.metaKey && !e.altKey) pad._key(e); });

SCREENS['lk-room'] = (p) => {
  const sec = screen('lk-room');
  const rv = roomMic(sec);   // wave 2 A (3.5)
  const said = rv ? rv.said : h('p', { class: 't-m vx-said', 'aria-live': 'polite' });
  if (p && p.fromAsk) said.textContent = L('lkFromAsk');   // wave 2 B: Hemy's one fixed line after "I lost my key"
  const field = roomField();
  field.appendChild(h('div', { class: 'field-foot', in: 3 },
    btn(L('back'), () => { st.digits = []; show('home'); }, 'on-field'),
    btn(L('nightManagerBtn'), () => humanNow(), 'on-field')));
  sec.appendChild(field);
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L('lkRoomH') }),
    h('p', { class: 't-m soft body lead', in: 1, text: L('lkRoomP') }),
    said,
    keypad((room) => lkBegin(room)),
    rv ? rv.row : null));
  sec._after = () => {
    speakLine(p && p.fromAsk ? L('lkFromAsk') + ' ' + L('lkRoomH') : L('lkRoomH'));   // R8
    if (p && p.fromAsk && hemy) { hemy.lookAt(0.7, 0.3); say(900); return; }
    if (hemy) {
      if (hemy.state === 'sad' || hemy.state === 'reassure') later(() => { hemy.setState('listen'); hemy.lookAt(0.7, 0.3); }, 1500);
      else { hemy.setState('listen'); hemy.lookAt(0.7, 0.3); }
    }
  };
  return sec;
};

// After Continue the question screen comes at once, with "One moment." where the question will stand. With the live
// model the first question takes 5 to 10 s (start, then choose and phrase): each server step now changes the screen
// (the greeting under Hemy, then the question), so the kiosk never looks frozen. The path is the same for every room.
async function lkBegin(room) {
  st.busy = true;
  const lk = st.lk = { room, sid: null, n: 0, max: 6, busy: true };
  st.digits = [];
  const shown = show('lk-question', {});
  try {
    const s = await api('/api/lostkey/start', { room, lang: st.lang });
    if (st.lk !== lk || lk.done) {   // the guest asked for the night manager meanwhile: the new session is closed again
      if (s && s.sid) call('/api/lostkey/' + encodeURIComponent(s.sid) + '/cancel', {}).catch(() => {});
      return;
    }
    lk.sid = s.sid;
    lk.greeting = s.greeting || '';
    lk.max = s.max_questions || 6;
    saveLk();
    await shown;
    if (st.lk !== lk || lk.done) return;
    showGreeting();
    const q = await api('/api/lostkey/' + encodeURIComponent(s.sid) + '/question');
    if (st.lk !== lk || lk.done) return;
    lkNext(q);
  } catch (e) { if (st.lk === lk && !lk.done) lkError(); }
}
function lkClose() {   // the open session, if any, is cancelled on the server
  const lk = st.lk;
  if (lk && lk.sid && !lk.done) api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/cancel', {}).catch(() => {});
}
function lkError() { lkClose(); showResult({ done: true, outcome: 'HUMAN', night_number: NIGHT_NUMBER }, 'error'); }
function humanNow() { lkClose(); showResult({ done: true, outcome: 'HUMAN', night_number: NIGHT_NUMBER }, 'guest_asked'); }
function lkNext(x) {
  if (!x) { lkError(); return; }
  if (x.done) { lkFinish(x); return; }   // wave 2 C: the open question first, when the server asks for it
  if (st.screen === 'lk-question') dealQuestion(x, true);
  else show('lk-question', { q: x });
}
function showResult(res, why) {
  const sid = st.lk && st.lk.sid;
  if (st.lk) st.lk.done = true;
  st.digits = [];
  dropLk();
  if (res.outcome === 'FULL' || res.outcome === 'LIMITED') show('lk-key', { res });
  else toNightManager(res, why, sid);
}
// The night-manager screen promises a person. When the server decided that itself, it has told the staff pages. When
// the guest tapped a night-manager button ('guest_asked') or a call failed ('error'), the kiosk asks for the alert.
// With the night call (docs/night/NIGHT-CALL.md: /api/health says night_call and the answer carries "help") Hemy has
// alerted the night manager and the guest waits at Hemy; otherwise the screen of this evening (the reception phone).
function nightCallOn() { return !!(st.health && st.health.night_call === true); }
// a kiosk setting from /api/health: on unless the server says false (the server's HEMY_KIOSK_* settings, if added)
function kioskFlag(name) { return !(st.health && st.health[name] === false); }
function toNightManager(res, why, sid) {
  res = res || {};
  const help = res.help && res.help.call ? res.help : null;
  if (nightCallOn() && help) { show('lk-human', { res, help }); return; }
  const asked = why ? handover(why, sid) : null;
  if (nightCallOn() && asked) show('lk-human', { res, help: { call: null, state: 'calling', wait_s: 60 }, pending: asked });
  else show('lk-human', { res });
}
// Best effort: resolves to the server's answer ({ok, help?}) or null. No room is sent: the server knows the session's.
function handover(why, sid) {
  return call('/api/lostkey/handover', { sid: sid || null, lang: st.lang, reason: why }, { timeoutMs: 6000 }).then((r) => r || null, () => null);
}
// "One moment." stands where the question will be: it rises in at once and looks the same whatever was answered
function showWait(wait, delay) {
  if (!wait || wait.style.opacity === '1') return;
  wait.style.opacity = '1';
  if (!REDUCED) wait.animate([{ transform: `translateY(${unitPx()}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 300, delay: delay || 0, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
}
function hideWait(wait) {
  if (!wait || wait.style.opacity !== '1') return;
  wait.style.opacity = '0';
  if (!REDUCED) wait.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 140, easing: 'ease-in' });
}
// the question screen before its first question: empty ticks, Hemy thinking, the waiting line
function waitForFirst(sec) {
  const { ticks, wait } = sec._parts;
  const max = (st.lk && st.lk.max) || 6;
  ticks.textContent = '';
  for (let i = 1; i <= max; i++) ticks.appendChild(h('i', { class: 'tick' }, h('i')));
  showWait(wait, 60);
  st.busy = false;   // the night-manager button works while Hemy waits for the server
  if (hemy) { hemy.lookAt(0.75, -0.25); hemy.setState('think'); }
}
// the porter's greeting appears under Hemy as soon as the session exists (the first question is still on its way)
function showGreeting() {
  const sec = stage.lastElementChild;
  const lk = st.lk;
  if (!sec || !sec._parts || !lk || lk.q) return;
  const { note } = sec._parts;
  const g = (lk.greeting || '').trim();
  note.textContent = g && g.length <= 140 ? g : L('greetFallback');
  speakLine(/\d/.test(note.textContent) ? L('greetFallback') : note.textContent);   // R8: never a number aloud
  if (!REDUCED) note.animate([{ transform: `translateY(${unitPx()}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 420, easing: 'cubic-bezier(.16,1,.3,1)' });
  if (hemy) {
    hemy.setState('talk'); hemy.setSpeaking(true);
    later(() => { hemy.setSpeaking(false); if (st.lk === lk && !lk.q && hemy.state === 'talk') hemy.setState('think'); }, 1100);
  }
}

SCREENS['lk-question'] = (p) => {
  const sec = screen('lk-question');
  const count = h('h2', { class: 't-l' });
  const note = h('p', { class: 't-s' });
  const ticks = h('div', { class: 'ticks', in: 3 });
  sec.appendChild(h('div', { class: 'field' }, mark(0), slot('hero', 'left'), h('div', { class: 'qcount', in: 1 }, count, note), ticks));
  const block = h('div', { class: 'qblock' });
  const wait = h('p', { class: 't-l soft wait', text: L('oneMoment') });
  const typeBtn = btn(L('typeAnswer'), () => openSheet('answer'));
  if (!p.q) typeBtn.disabled = true;   // nothing to answer yet
  const work = h('div', { class: 'work' }, block, wait,
    h('div', { class: 'row q-actions', in: 4 }, typeBtn, btn(L('talkManager'), () => humanNow())));
  sec.appendChild(work);
  sec._parts = { count, note, ticks, block, wait, work, typeBtn };
  sec._after = () => { if (p.q) dealQuestion(p.q, false); else waitForFirst(sec); };
  return sec;
};

function dealQuestion(q, animate) {
  const sec = stage.lastElementChild;
  if (!sec || !sec._parts) return;
  const { count, note, ticks, block, wait, typeBtn } = sec._parts;
  const lk = st.lk;
  vxDrop();   // wave 2: a turn of the previous question is stopped and dropped
  lk.q = q;
  lk.n = q.n;
  saveLk();
  const max = q.max || lk.max || 6;
  // the waiting line goes and the question block comes back (it was moved away after the last answer)
  hideWait(wait);
  block.style.opacity = '';
  try { block.getAnimations().forEach((a) => a.cancel()); } catch (e) { /* ignore */ }
  if (typeBtn) typeBtn.disabled = false;
  // the count, and the topic pictogram when the payload names it (only minibar has one today)
  const fresh = !count.textContent;
  count.textContent = '';
  if (q.family === 'minibar') count.appendChild(pg('p-minibar'));
  count.appendChild(document.createTextNode(L('question', { n: q.n })));
  if (fresh && animate && !REDUCED) count.animate([{ transform: `translateY(${unitPx()}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 420, easing: 'cubic-bezier(.16,1,.3,1)' });
  // first question: the porter's greeting (falls back to the fixed line when long)
  const g = (lk.greeting || '').trim();
  const noteText = q.n === 1 ? (g && g.length <= 140 ? g : L('greetFallback')) : L('qNote');
  if (note.textContent !== noteText) note.textContent = noteText;
  // ticks: filled count = n, nothing else ever moves them
  ticks.textContent = '';
  for (let i = 1; i <= max; i++) {
    const tk = h('i', { class: 'tick' + (i <= q.n ? ' on' : '') }, h('i'));
    ticks.appendChild(tk);
    if (i === q.n && !REDUCED) $('i', tk).animate([{ transform: 'scaleX(0)' }, { transform: 'none' }], { duration: 320, delay: animate ? 120 : 600, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
  }
  block.textContent = '';
  block.classList.remove('locked');
  const qt = h('h1', { class: 't-l qtext', text: nbspLast(q.text) });
  block.appendChild(qt);
  if (q.retry && q.hint) block.appendChild(h('p', { class: 't-m soft hint', text: q.hint }));
  // K3: the same line under every question, whatever was answered before: "I don't know" is better than a guess
  if (kioskFlag('kiosk_dk_hint')) block.appendChild(h('p', { class: 't-s soft dk-hint', text: L('dkHint') }));
  const opts = h('div', { class: 'options' });
  (q.options || []).forEach((o) => opts.appendChild(h('button', { class: 'opt', type: 'button', 'data-id': o.id, onclick: function () { pickOption(this, o.id); } }, o.label)));
  block.appendChild(opts);
  // wave 2 A: the microphone under the options (the options stay tappable at every moment)
  const qv = questionMic(block, q);
  if (qv) { block.insertBefore(qv.said, opts); block.appendChild(qv.row); }
  fitQuestion(block);
  if (!REDUCED) {
    const u = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')) || 12;
    block.animate([{ transform: `translateX(${6 * u}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 460, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards', delay: animate ? 0 : 200 });
    $$('.opt', opts).forEach((b, i) => b.animate([{ transform: `translateX(${3 * u}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 460, delay: (animate ? 60 : 260) + i * 40, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' }));
  }
  lk.shownAt = performance.now() + (REDUCED ? 0 : 460);
  st.busy = false;
  // An answer is taken only once the question has landed: a second tap that arrives while the next question is
  // still sliding in must not answer a question nobody has read.
  const deal = lk.deal = (lk.deal || 0) + 1;
  const open = () => { if (st.lk !== lk || lk.deal !== deal || lk.q !== q) return; block.classList.remove('locked'); lk.busy = false; };
  if (REDUCED) open(); else { lk.busy = true; block.classList.add('locked'); setTimeout(open, animate ? 520 : 720); }
  // K5: the same face for every typed answer, read or not (no 'confused'): the face never tells anything about an answer
  if (hemy) { hemy.lookAt(0.75, -0.25); say(900); }
  // R8: the question's text aloud (never its options), once per question; the first one after the greeting
  if (sp.lastQ !== q.qid) { sp.lastQ = q.qid; speakLine(q.text, q.n === 1); }
}
function fitQuestion(block) {
  const qt = $('.qtext', block);
  const opts = $('.options', block);
  const lh = parseFloat(getComputedStyle(qt).lineHeight) || 50;
  if (qt.getBoundingClientRect().height > lh * 3.3) qt.classList.add('small');
  if (opts.scrollHeight > opts.clientHeight + 2) qt.classList.add('small');
}

async function pickOption(button, optionId) {
  const lk = st.lk;
  if (!lk || lk.busy || !lk.q) return;
  vxDrop();   // wave 2: a tap wins over a recording, a pending transcript and the 4 s ring
  lk.busy = true; st.busy = true;
  const rms = Math.max(0, Math.round(performance.now() - lk.shownAt));
  const sec = stage.lastElementChild;
  const { block } = sec._parts;
  block.classList.add('locked');
  if (button) button.classList.add('picked');
  sound.tap();
  if (hemy) hemy.play('nod');
  const req = api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/answer', { qid: lk.q.qid, option_id: optionId, response_ms: rms });
  await afterAnswer(req);
}
// the same choreography for every answer: pick 180 ms, away 220 ms, think >= 700 ms, then deal or the result
async function afterAnswer(req) {
  const answered = Promise.resolve(req).then((x) => x, () => null);   // handled at once: no unhandled rejection
  const sec = stage.lastElementChild;
  const { block, wait } = sec._parts;
  await sleep(REDUCED ? 0 : 180);
  if (!REDUCED) {
    const u = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')) || 12;
    const away = block.animate([{ transform: 'none', opacity: 1 }, { transform: `translateX(${-4 * u}px)`, opacity: 0 }], { duration: 220, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards' });
    try { await Promise.race([away.finished, sleep(400)]); } catch (e) { /* ignore */ }   // R15: never waits on a frame
    block.style.opacity = '0';
    away.cancel();   // Chrome 106: a filled animation cancelled later at the next question can leave the block invisible
  }
  block.style.opacity = '0';
  if (hemy) hemy.setState('think');
  const tThink = performance.now();
  showWait(wait);   // at once and the same for every answer: the column is never empty while the porter works
  const res = await answered;
  await sleep(Math.max(0, 700 - (performance.now() - tThink)));
  if (st.screen !== 'lk-question' || stage.lastElementChild !== sec) return;
  if (!res) { lkError(); return; }
  if (res.confirm) { hideWait(wait); openConfirm(res.confirm); return; }
  // a next question puts the block back (dealQuestion); before a result the old question never shows again
  lkNext(res.next);
}

function openSheet(mode) {
  const sec = stage.lastElementChild;
  if (!sec || !sec._parts || !st.lk || !st.lk.q || st.lk.busy) return;
  vxDrop();
  const work = sec._parts.work;
  const old = $('.sheet', work);
  if (old) old.remove();
  const isSay = mode === 'say';
  const input = h('input', { class: 'input', type: 'text', placeholder: L(isSay ? 'sayPh' : 'answerPh'), autocomplete: 'off', spellcheck: 'false', enterkeyhint: 'send', maxlength: '300' });
  const send = async () => {
    const text = input.value.trim();
    if (!text || st.lk.busy) return;
    input.blur();
    st.lk.busy = true; st.busy = true;
    const lk = st.lk;
    if (isSay) {
      let res = null;
      try { res = await thinking(api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/say', { text }), 'listen'); } catch (e) { res = null; }
      if (!res) { lkError(); return; }
      if (res.explain === 'two_ways') { lk.busy = false; st.busy = false; openTwoWays(res.text); return; }   // B2: nothing changed
      if (res.lowered || (res.next && res.next.done)) { closeSheet(); lkNext(res.next); return; }
      sheet.textContent = '';
      sheet.appendChild(h('h1', { class: 't-l head', text: L('sayThanks') }));
      await sleep(1100);
      closeSheet();
      lk.busy = false; st.busy = false;
      if (res.next && res.next.qid !== (lk.q && lk.q.qid)) lkNext(res.next);
      return;
    }
    const rms = Math.max(0, Math.round(performance.now() - lk.shownAt));
    closeSheet();
    if (hemy) hemy.play('nod');
    // the same choreography as a tapped option, running while the server reads the text
    const req = api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/answer', { qid: lk.q.qid, free_text: text, response_ms: rms });
    stage.lastElementChild._parts.block.classList.add('locked');
    await afterAnswer(req);
  };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
  const sheet = h('div', { class: 'sheet' },
    h('p', { class: 't-m soft sheet-q', text: isSay ? L('sayH') : nbspLast(st.lk.q.text) }),
    h('div', { class: 'input-row-wrap' }, input, btn(L('send'), send, 'primary')),
    isSay ? null : h('p', { class: 't-s soft type-hint', style: 'margin-top: calc(1.2 * var(--u))', text: L('typeHint') }),   // T6 for typing: what a typed answer can be
    h('div', { class: 'btns' }, btn(L('backToAnswers'), () => closeSheet()), isSay ? null : btn(L('tellElse'), () => openSheet('say'))));
  work.classList.add('sheet-open');   // the question underneath is hidden, never seen through the sheet
  work.appendChild(sheet);
  if (!REDUCED) {
    const u = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')) || 12;
    sheet.animate([{ transform: `translateY(${3 * u}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
  }
  if (hemy) { hemy.setState('listen'); }
  setTimeout(() => { try { input.focus(); } catch (e) { /* ignore */ } }, REDUCED ? 0 : 340);
}
// B2 (addendum, 5 Dec): the server answered a remark ("I don't want to answer", "is there another way?", "why do you
// ask?") with explain "two_ways" and changed nothing (no score, no counter). Its line stands over the question with two
// ways on: back to the same question (nothing tapped, typed or counted is lost), or the page's "I need a person".
function openTwoWays(text) {
  const sec = stage.lastElementChild;
  if (!sec || !sec._parts || !st.lk || st.screen !== 'lk-question') return;
  const work = sec._parts.work;
  const old = $('.sheet', work);
  if (old) old.remove();
  const line = String(text || '').trim();
  const sheet = h('div', { class: 'sheet two-ways', role: 'dialog' },
    h('p', { class: 't-m sheet-q two-ways-text' }, rich(nbspLast(line), true)),
    h('div', { class: 'btns' },
      btn(L('twoContinue'), () => { closeSheet(); if (hemy) hemy.setState('listen'); }, 'primary two-continue'),
      btn(L('callManager'), () => { closeSheet(); humanNow(); }, 'two-call')));
  work.classList.add('sheet-open');   // the question underneath is hidden while the line is up; it comes back unchanged
  work.appendChild(sheet);
  if (hemy) hemy.setState('reassure');
  if (line && !/\d/.test(line)) speakLine(line);   // R8: never a number aloud
}
function closeSheet() {
  const s = $('.sheet', stage);
  if (s) s.remove();
  const w = $('.work.sheet-open', stage);
  if (w) w.classList.remove('sheet-open');
  if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
  setUnit();
}
function openConfirm(c) {
  const sec = stage.lastElementChild;
  const work = sec._parts.work;
  const lk = st.lk;
  const yes = async () => {
    if (lk.busy) return;
    lk.busy = true; st.busy = true;
    view.remove();
    work.classList.remove('sheet-open');
    sec._parts.block.style.opacity = '0';
    showWait(sec._parts.wait);
    const rms = Math.max(0, Math.round(performance.now() - lk.shownAt));
    if (hemy) hemy.play('nod');
    const req = api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/answer', { qid: lk.q.qid, option_id: c.option_id, response_ms: rms });
    sec._parts.block.classList.add('locked');
    await afterAnswer(req);
  };
  const view = h('div', { class: 'sheet' },
    h('h1', { class: 't-l head confirm-h', text: nbspLast(c.text) }),
    h('div', { class: 'row push' }, btn(L('confirmNo'), () => { view.remove(); work.classList.remove('sheet-open'); lk.busy = false; st.busy = false; dealQuestion(lk.q, true); }), h('span', { class: 'grow' }), btn(L('yes'), yes, 'primary')));
  work.classList.add('sheet-open');
  work.appendChild(view);
  lk.busy = false; st.busy = false;
  if (!REDUCED) {
    const u = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')) || 12;
    view.animate([{ transform: `translateY(${3 * u}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
  }
  say(900);
}

SCREENS['lk-key'] = (p) => {
  const res = p.res || {};
  const full = res.outcome === 'FULL';
  const sec = screen('lk-key');
  const vu = parseDay(res.key && res.key.valid_until);
  const time = vu ? vu.time : (full ? '11:00' : '07:00');
  const card = keyCard({ label: L(full ? 'newKeyUntil' : 'tonightUntil'), num: time, time: true, sub: full && vu ? longDate(res.key.valid_until, st.lang) : null, roomDots: true, sheen: true });
  sec.appendChild(h('div', { class: 'field' }, slot('corner', 'right'), h('div', { class: 'mint' }, card), h('i', { class: 'slot' })));
  // the message comes from Apertus with the room in it: the room is masked (never shown after the keypad)
  // The words "for room 214" are taken out of the sentence; if the number still stands anywhere it becomes dots.
  const room = String((st.lk && st.lk.room) || (res.key && res.key.room) || '');
  const roomEsc = room.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const roomWords = new RegExp('\\s+(?:for|to|of|für|zu|von|pour|de|per|della|alla)\\s+(?:(?:your|the|Ihr|Ihrem|dem|das|la|votre|Sua)\\s+)?(?:room|Zimmer|chambre|camera)\\s+(?:(?:number|Nummer|Nr\\.?|numéro|numero|n°)\\s*)?' + roomEsc + '(?!\\d)', 'gi');
  const mask = (x) => (room ? String(x || '').replace(roomWords, '').split(room).join('•••') : String(x || ''));
  // a key the night manager released from the staff page (night call): one line says so, the rest is a night key's
  const rel = !!res.released;
  const msg = rel ? L('relP', { time }) : mask(res.message);
  const title = rel ? L('relH') : mask(res.title);
  const msgEl = h('p', { class: 't-m soft result-msg', in: 1 }, rich(msg || L(full ? 'fullMsg' : 'limitedMsg'), true));
  const co = st.lk && st.lk.checkout;
  const rows = full ? [
    { pg: 'p-key', label: L('yourDoor'), value: L('yourDoorV') },
    { pg: 'p-out', label: L('oldCard'), value: L('oldCardV') },
    vu && { pg: 'p-calendar', label: L('checkout'), value: L('checkoutV', { date: longDate(res.key.valid_until, st.lang), time }), num: true },
  ] : [
    { pg: 'p-key', label: L('yourKey'), value: L('limKeyV', { time }), num: true },
    { pg: 'p-ask', label: L('aMessage'), value: L('aMessageV') },
    { pg: 'p-passport', label: L('inMorning'), value: L('inMorningV') },
  ];
  void co;
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: nbspLast(title || L(full ? 'fullMsg' : 'limitedMsg')) }),
    msgEl,
    facts(rows, 2),
    h('p', { class: 't-s soft note demo-note', in: 5, text: L('demoCard') }),
    h('div', { class: 'row push', in: 5 }, h('span', { class: 'grow' }), btn(isNightNow() ? L('goodNight') : L('done'), () => goAttract(false), 'primary'))));
  sec._after = () => {
    // the API message may be long: at most 3 lines, else the fixed line
    const lh = parseFloat(getComputedStyle(msgEl).lineHeight) || 30;
    if (!rel && msgEl.getBoundingClientRect().height > lh * 3.3) msgEl.textContent = L(full ? 'fullMsg' : 'limitedMsg');
    speakLine(rel ? L('relH') : L(full ? 'fullMsg' : 'limitedMsg'));   // R8: fixed words only (no room, no time)
    if (hemy) { hemy.setSpeaking(false); hemy.setState(full || rel ? 'listen' : 'reassure'); hemy.lookAt(-0.5, 0.8); }
    // FULL: celebrate, then point. Released by the night manager: glad (a smile), then point. LIMITED: calm, point.
    mintCard(card, { delay: 300, dur: 1100, stampAt: 1300, stagger: 80, arcs: true }, () => {
      if (full) cheer();
      else if (rel && hemy) { hemy.play('happy'); later(() => hemy.play('point'), 1300); }
      else if (hemy) later(() => hemy.play('point'), 900);
    });
  };
  return sec;
};

// Without the night call: this evening's screen, worded right (K3): the night manager is on call, nobody is "on duty
// all night". With it: the waiting screen below. Both keep the screen name lk-human (the integrator's tests use it).
SCREENS['lk-human'] = (p) => (p.help ? callScreen(p) : helpScreen('lk-human', 'humanH', 'humanP', [
  { label: L('humanCallL'), value: L('humanCallV') },
  { cls: 'phone', label: L('nightNumber'), node: h('span', { class: 'phone-num', text: (p.res && p.res.night_number) || NIGHT_NUMBER }) },
]));
SCREENS['desk-help'] = (p) => helpScreen('desk-help', 'deskH', 'deskP', [
  { label: L('reception'), value: L('receptionV'), num: true },
  { cls: 'phone', label: L('nightNumber'), node: h('span', { class: 'phone-num', text: NIGHT_NUMBER }) },
], p && p.sad);
// one calm screen for every hand-over: fixed strings only, so every cause gives the same bytes
function helpScreen(name, hKey, pKey, rows, sad) {
  const sec = screen(name);
  sec.appendChild(h('div', { class: 'field' }, mark(0), slot('outcome', 'center')));
  sec.appendChild(h('div', { class: 'work' },
    h('h1', { class: 't-l head', in: 0, text: L(hKey) }),
    h('p', { class: 't-m soft body lead', in: 1, text: L(pKey) }),
    facts(rows, 2),
    h('div', { class: 'row push', in: 5 }, callManagerBtn(name), h('span', { class: 'grow' }), btn(L('backToStart'), () => goAttract(false)))));
  sec._after = () => {
    sound.soft();
    speakLine(L(hKey) + ' ' + L(pKey));   // R8: the night manager's (or the reception's) line, never the number
    if (!hemy) return;
    hemy.setSpeaking(false); hemy.lookAt(0, 0);
    // a server error by day: a moment of empathy, then calm (K5: the face used to be replaced before it showed)
    if (sad) { hemy.setState('sad'); later(() => hemy.setState('reassure'), 1600); } else hemy.setState('reassure');
  };
  return sec;
}
// B3 (addendum, 5 Dec): a guest without a phone. Beside the number on a screen without a running night call, when
// /api/catalog says call: true. After a lost-key check (lk-human) it is the check's own hand-over; elsewhere (the
// error screen) POST /api/assistant/call. Either way the waiting screen of the night call follows, which falls back
// to the number by itself. One alert per tap: the button stays off. call: false -> no button (null), as before.
function callManagerBtn(name) {
  if (!(st.catalog && st.catalog.call === true)) return null;
  const b = btn(L('callManager'), async () => {
    if (b.disabled) return;
    b.disabled = true;
    if (name === 'lk-human') { toNightManager({ night_number: NIGHT_NUMBER }, 'guest_asked', null); return; }
    let r = null;
    try { r = await call('/api/assistant/call', { lang: st.lang }, { timeoutMs: 8000 }); } catch (e) { r = null; }
    if (st.screen !== name) return;
    if (r && r.ok === true && r.call_id) show('lk-human', { res: { night_number: r.number || NIGHT_NUMBER }, help: { call: r.call_id, state: 'calling', wait_s: r.wait_s } });
    // ok false or an error: the number stays on screen, the button stays off (one alert per tap)
  }, 'primary call-manager');
  return b;
}
function deskHelp() {
  // the reception is staffed 06:30-23:00; at night every hand-over is the night manager's (that screen is never sad)
  if (isNightNow()) toNightManager({ night_number: NIGHT_NUMBER }, 'error', null);
  else show('desk-help', { sad: true });
}

// ------------------------------------------------------------------------------------------------ R8: Hemy speaks
// Hemy says its own line of a screen aloud through the local Piper voices (voice.speak: /api/voice/tts), only when
// /api/health says "speak": "on" (HEMY_SPEAK, default off) and the voice service's health says "tts_ok": true. Never
// an answer option, a room number or a name (only fixed lines and the question's text). Never waited for: the text and
// the buttons are on screen first. Stopped on every screen change (show) and before the microphone opens (micButton).
// voice.unlock() on every tap (browsers play sound only after a gesture). The speaker button on the home screen turns
// it off and on for this visit. With "speak": "off" nothing here runs and the page behaves exactly as before.
// A voice object of its own, so that a speech error never reaches a turn of the microphone.
const sp = { obj: null, ok: false, seq: 0, chain: Promise.resolve(), lastQ: null };
function speechWanted() { return !!(st.health && st.health.speak === 'on'); }
function speechReady() { return speechWanted() && !!sp.obj && sp.ok && st.speak !== false; }
async function spBoot() {
  if (!speechWanted() || sp.obj) return;
  let mod = null;
  try {
    mod = MOCK ? await import('./mock.js').then((m) => ({ createVoice: (o) => m.createFakeVoice(P, o) })) : await import('/static/shared/voice.js');
  } catch (e) { return; }
  try { sp.obj = mod.createVoice({ base: '/api/voice', endOnPageHide: false }); } catch (e) { sp.obj = null; return; }
  const check = async () => {
    let r = null;
    try { r = await sp.obj.health(); } catch (e) { r = null; }
    sp.ok = !!(r && r.ok && r.tts_ok === true);
  };
  await check();
  setInterval(check, 60000);
}
addEventListener('pointerdown', () => { if (sp.obj && speechWanted()) { try { sp.obj.unlock(); } catch (e) { /* ignore */ } } }, true);
// after: wait for the line being spoken (the first question after the porter's greeting); otherwise it replaces it
function speakLine(text, after, lng) {   // lng: the language of this line when it is not the screen's (HELLO)
  if (!speechReady()) return;
  const words = String(text || '').replace(/\s+/g, ' ').trim();
  if (!words) return;
  if (!after) stopSpeech();
  const my = sp.seq;
  const lang = lng || st.lang;
  const go = () => {
    if (my !== sp.seq || vx.turn || !speechReady()) return false;
    try { return Promise.resolve(sp.obj.speak(words, lang)).catch(() => false); } catch (e) { return false; }
  };
  sp.chain = (after ? sp.chain : Promise.resolve()).then(() => sleep(0)).then(go, go);
}
function stopSpeech() {
  sp.seq++;
  sp.chain = Promise.resolve();
  if (sp.obj) { try { sp.obj.stopSpeaking(); } catch (e) { /* ignore */ } }
}
function speakerIcon(on) {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('class', 'mic-ico'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  const paths = ['M4 9h4l5-4v14l-5-4H4z'].concat(on ? ['M16.5 8.5a5 5 0 0 1 0 7', 'M19 6a8.5 8.5 0 0 1 0 12'] : ['M16 9l5 6', 'M21 9l-5 6']);
  paths.forEach((d) => { const p = document.createElementNS(SVGNS, 'path'); p.setAttribute('d', d); s.appendChild(p); });
  return s;
}
// the speaker button (home screen, beside the microphone): Hemy's voice off and on for this visit
function speakerButton() {
  if (!speechWanted() || !sp.obj || !sp.ok) return null;
  const disc = h('span', { class: 'mic-disc' });
  const lab = h('span', { class: 'mic-label' });
  const b = h('button', { class: 'mic compact on-field speak-btn', type: 'button' }, disc, lab);
  const draw = () => {
    const on = st.speak !== false;
    disc.textContent = '';
    disc.appendChild(speakerIcon(on));
    lab.textContent = L(on ? 'speakOff' : 'speakOn');
    b.setAttribute('aria-label', L(on ? 'speakOff' : 'speakOn'));
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.dataset.speak = on ? 'on' : 'off';
  };
  b.addEventListener('click', (ev) => {
    ev.stopPropagation();
    st.speak = st.speak === false;
    if (!st.speak) stopSpeech();
    draw();
    if (hemy) hemy.play('nod');
  });
  draw();
  return b;
}

// ------------------------------------------------------------------------------------------------ wave 2: speaking instead of tapping
// docs/night/WAVE2.md A (3.4 the questions, 3.5 the room number), B (4.2 home and Ask), C (5.6 the open question).
// The microphone is offered only when all hold: /api/health says "voice_answers": true (HEMY_VOICE_ANSWERS=on),
// voice.js is supported here (a secure page with getUserMedia: not on plain http from another host), and
// GET /api/voice/health answered ok (at boot and every 60 s). A spoken answer becomes exactly a tap: the heard option
// goes to /answer with the body of a tap, through pickOption(). The screen shows only the option the guest named and
// never whether it is right. Nothing heard is kept: a transcript lives in the closure of one turn, and a new turn, a
// tap, a new screen or the end of the visit drops it (vx.seq). No storage is used.
const HEARD_CONFIRM_MS = 8000;   // R9 (T9, 5 Dec): 8 s to check "I understood …" (was 4 s)
const vx = {
  mod: null,          // voice.js (or the mock's fake), loaded at boot when the server offers spoken answers
  supported: false,   // voice.js says the page may use a microphone
  healthOk: false,    // /api/voice/health
  denied: false,      // the guest refused the permission: the button is dimmed and says so (a tap asks again)
  noDevice: false,    // the browser found no microphone during this visit: the button is disabled and says so
  obj: null, objKey: '',
  turn: null,         // the turn in progress: {seq, el, ui(state), onText(text, res), onError(kind)}
  seq: 0,
  hidden: {},         // where the microphone is hidden for now: 'q:<qid>', 'room', 'open'
  roomFails: 0,
  group: '',         // 'lk' (room, questions, open question: one voice object) or 'lobby'
};
function voiceWanted() { return !!(st.health && st.health.voice_answers === true); }
// R11: a refused permission or a missing device no longer hides the button (micButton shows it blocked, with a line)
function micOk() { return voiceWanted() && !!vx.mod && vx.supported && vx.healthOk; }
function openOn() { return !!(st.health && st.health.open_answers === 'shadow'); }
async function vxBoot() {
  if (!voiceWanted() || vx.mod) return;
  try {
    vx.mod = MOCK ? await import('./mock.js').then((m) => ({ createVoice: (o) => m.createFakeVoice(P, o) })) : await import('/static/shared/voice.js');
  } catch (e) { vx.mod = null; return; }
  const probe = vx.mod.createVoice({ base: '/api/voice', endOnPageHide: false });
  vx.supported = !!probe.supported;
  if (!vx.supported) return;   // no_mic, insecure_context: the microphone is never shown
  const check = async () => { try { const r = await probe.health(); vx.healthOk = !!(r && r.ok); } catch (e) { vx.healthOk = false; } };
  await check();
  setInterval(check, 60000);
}
// one voice object per context: the lost-key visit in the session language (ui_source "tap": locked), or home/Ask
function vxObj(lang, source) {
  const key = lang + '/' + source;
  if (vx.obj && vx.objKey === key) return vx.obj;
  vxEnd();
  const o = vx.mod.createVoice({ base: '/api/voice', uiLang: lang, uiSource: source, maxMs: 10000, silenceMs: 800 });
  o.on('listening', (e) => vxEvent(o, 'listening', e));
  o.on('result', (r) => vxEvent(o, 'result', r));
  o.on('error', (e) => vxEvent(o, 'error', e));
  o.on('level', (e) => vxEvent(o, 'level', e));
  vx.obj = o; vx.objKey = key;
  return o;
}
// stop and drop the turn in progress (a tap won, the screen changed): its transcript, if one comes, is thrown away
function vxDrop() {
  vx.seq++;
  const t = vx.turn;
  vx.turn = null;
  if (vx.obj) { try { vx.obj.cancel(); } catch (e) { /* ignore */ } }
  if (t && t.ui) { try { t.ui('idle'); } catch (e) { /* the element is gone */ } }
  const hs = $('.sheet.heard', stage);
  if (hs) { hs.remove(); const w = $('.work.sheet-open', stage); if (w) w.classList.remove('sheet-open'); }
}
// the lost-key visit (or the guest's visit) is over: the recording stops, POST /api/voice/end, nothing kept
function vxEnd() {
  vxDrop();
  if (vx.obj) { try { vx.obj.end(); } catch (e) { /* ignore */ } }
  vx.obj = null; vx.objKey = '';
}
function vxForget() {   // the guest left: also the counters and the refused permission go
  vxEnd();
  vx.denied = false; vx.noDevice = false; vx.hidden = {}; vx.roomFails = 0;
}
function vxEvent(o, kind, e) {
  if (o !== vx.obj) return;
  const t = vx.turn;
  if (!t) return;
  if (kind === 'level') { if (t.level) t.level(e.level || 0); return; }
  if (kind === 'listening') {
    if (e.on) { t.ui('listening'); return; }
    if (e.why === 'cancel') { vx.turn = null; t.ui('idle'); return; }
    if (o.state === 'sending') { t.ui('sending'); return; }
    vx.turn = null; t.ui('idle'); t.onText('', null);   // stopped before anything was heard: as an empty transcript
    return;
  }
  vx.turn = null;
  t.ui('idle');
  if (kind === 'result') { t.onText(String((e && e.transcript) || '').trim().slice(0, 300), e); return; }
  const code = (e && e.code) || 'network';
  if (code === 'too_long' || code === 'bad_audio') { t.onText('', null); return; }
  if (code === 'no_mic' || code === 'insecure_context' || code === 'no_audio') { vx.noDevice = true; t.onError('never'); return; }
  if (code === 'permission_denied') { vx.denied = true; t.onError('denied'); return; }
  t.onError('down');   // voice_offline, voice_loading, busy, network and the wiring codes
}
function micIcon() {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('class', 'mic-ico'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  ['M12 3a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z', 'M6 11a6 6 0 0 0 12 0', 'M12 17v4', 'M9 21h6'].forEach((d) => {
    const p = document.createElementNS(SVGNS, 'path'); p.setAttribute('d', d); s.appendChild(p);
  });
  return s;
}
// A round microphone button with its label. o: {lang, source, cls, label, hint (the line beside it), hintKey,
// onStart(), onText(text, res), onError(kind), sending()} . The first tap opens the microphone (the browser asks
// once), a tap while it listens ends the turn. R11 (T4, 5 Dec): the button never goes away after a failed turn.
// Only a missing microphone (disabled) or a refused permission (dimmed; a tap asks the browser again) block it, and
// the line beside it says so (el._block()).
function micButton(o) {
  const ring = h('span', { class: 'mic-ring' });
  const lab = h('span', { class: 'mic-label', text: o.label || L('micTap') });
  const disc = h('span', { class: 'mic-disc' }, ring, micIcon());
  const el = h('button', { class: 'mic' + (o.cls ? ' ' + o.cls : ''), type: 'button', 'data-state': 'idle', 'aria-label': L('micTap') }, disc, lab);
  const ui = (state) => {
    el.dataset.state = state;
    lab.textContent = state === 'listening' ? L('micListening') : (o.label || L('micTap'));
    if (state !== 'listening') ring.style.transform = '';
    if (state === 'sending' && o.sending) o.sending();
  };
  el._ui = ui;
  el._blocked = () => !!(vx.noDevice || vx.denied);
  el._block = () => {
    if (!el._blocked()) return false;
    el.dataset.state = 'off';
    el.setAttribute('aria-disabled', 'true');
    el.disabled = !!vx.noDevice;
    disc.style.opacity = '.45';
    lab.textContent = L('micOff');
    if (o.hint) o.hint.textContent = L(vx.noDevice ? 'micNoDevice' : 'micBlocked');
    return true;
  };
  const unblock = () => {
    el.removeAttribute('aria-disabled');
    el.disabled = false;
    disc.style.opacity = '';
    lab.textContent = o.label || L('micTap');
    if (o.hint && o.hintKey) o.hint.textContent = L(o.hintKey);
  };
  el.addEventListener('click', (ev) => {
    ev.stopPropagation();
    if (!micOk() || vx.noDevice || (o.can && !o.can())) return;
    if (vx.denied) { vx.denied = false; unblock(); }   // the guest may have allowed it meanwhile: the browser decides again
    const v = vxObj(o.lang(), o.source ? o.source() : 'tap');
    if (vx.turn && vx.turn.el === el && (v.state === 'listening' || v.state === 'opening')) { v.stop(); return; }
    if (v.state === 'sending' || v.state === 'opening' || v.state === 'listening') return;
    stopSpeech();   // R8: Hemy never talks while the microphone is open
    lastAct = Date.now();
    vx.seq++;
    const seq = vx.seq;
    vx.turn = {
      seq, el, ui,
      level: (lv) => { if (!REDUCED) ring.style.transform = 'scale(' + (1 + Math.min(1, lv) * 0.5).toFixed(3) + ')'; },
      onText: (text, res) => { if (seq === vx.seq) o.onText(text, res, seq); },
      onError: (kind) => { if (seq === vx.seq) o.onError(kind); },
    };
    if (o.onStart) o.onStart();
    if (hemy) hemy.setState('listen');
    v.start(o.turn ? o.turn() : undefined);   // inside the tap: the permission prompt may appear (once)
  });
  el._block();
  return el;
}
// a line Hemy says on the work column (the "bubble" of WAVE2.md): talk, then listen
function vxSay(lineEl, text, talk) {
  if (!lineEl) return;
  lineEl.textContent = text || '';
  lineEl.style.opacity = text ? '1' : '0';
  if (text && talk !== false) say(900);
}
// R11: what a failed turn says; the microphone stays in every case
function micFailLine(kind) { return L(kind === 'never' ? 'micNoDevice' : kind === 'denied' ? 'micBlocked' : 'micAgain'); }

// ---- A: a lost-key question (3.4)
function questionMic(block, q) {
  if (!micOk()) return null;
  const lk = st.lk;
  const said = h('p', { class: 't-m vx-said', 'aria-live': 'polite' });
  const hint = h('p', { class: 't-s soft vx-hint', text: L('answerSayHint') });
  const row = h('div', { class: 'vx-row' });
  const dim = (on) => block.classList.toggle('vx-dim', !!on);
  const mic = micButton({
    lang: () => st.lang, source: () => 'tap', hint, hintKey: 'answerSayHint',
    can: () => st.lk === lk && lk.q === q && !lk.busy && !lk.done,
    onStart: () => vxSay(said, '', false),
    sending: () => { dim(true); vxSay(said, L('oneMoment'), false); if (hemy) hemy.setState('think'); },
    onText: async (text, res, seq) => {
      if (st.lk !== lk || lk.q !== q) return;
      let r = null;
      try {
        r = await api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/spoken', { qid: q.qid, text });
      } catch (e) { r = { error: e && e.status === 409 ? 'stale' : 'down' }; }
      if (seq !== vx.seq || st.lk !== lk || lk.q !== q || lk.busy || lk.done || st.screen !== 'lk-question') return;   // a tap won meanwhile
      dim(false);
      if (!r || r.error === 'down') { vxSay(said, L('micAgain')); return; }   // R11: the microphone stays
      if (r.error) { vxSay(said, '', false); return; }
      // B2: "I don't want to answer" / "is there another way?": never an understood answer; the question stays open
      if (r.explain === 'two_ways') { vxSay(said, '', false); openTwoWays(r.text); return; }
      if (r.next && !r.heard && r.heard !== null) {   // the session ended (screening) or moved on: as /answer's next
        vxSay(said, '', false);
        lk.busy = true; st.busy = true;
        block.classList.add('locked');
        await afterAnswer(Promise.resolve({ next: r.next }));
        return;
      }
      if (r.heard && r.heard.option_id) { vxSay(said, '', false); openHeard(r, q, mic); return; }
      // nothing heard, or not one of the answers: Hemy says so and the microphone stays (also after "please tap")
      vxSay(said, text ? (r.text || L('micAgain')) : L('micNone'));
    },
    onError: (kind) => {
      dim(false);
      // a missing device or a refused permission: the reason stands beside the blocked button (not twice)
      if (kind === 'never' || kind === 'denied') { mic._block(); vxSay(said, '', false); } else vxSay(said, micFailLine(kind), false);
      if (hemy) hemy.setState('listen');
    },
  });
  row.append(mic, hint);
  return { row, said };
}
// "I understood: …" with Yes (or 8 s), No (the answers again) and Say it again. Only the option the guest named.
// R9 (T9, 5 Dec): 8 s instead of 4, the ring under Yes counts down by a timer set here (it needs no animation, so it
// also runs with reduced motion), and any touch on the screen, or a new spoken turn, stops the countdown: then
// only Yes or No goes on.
function openHeard(r, q, mic) {
  const sec = stage.lastElementChild;
  const lk = st.lk;
  if (!sec || !sec._parts || !lk) return;
  const work = sec._parts.work;
  const old = $('.sheet', work);
  if (old) old.remove();
  const seq = vx.seq;
  let tick = 0;
  const stopCount = (hintToo) => {
    if (tick) { clearInterval(tick); tick = 0; }
    removeEventListener('pointerdown', onTouch, true);
    ring.style.visibility = 'hidden';
    if (hintToo) hint.textContent = L('heardHintTap');
  };
  const close = () => { stopCount(false); view.remove(); work.classList.remove('sheet-open'); };
  const yes = () => {
    if (seq !== vx.seq || st.lk !== lk || lk.q !== q || lk.busy) return;
    close();
    const b = $$('.opt', sec._parts.block).find((x) => x.dataset.id === r.heard.option_id) || null;
    pickOption(b, r.heard.option_id);   // exactly a tap: the same request body and the same choreography
  };
  const no = () => { close(); vx.seq++; if (hemy) hemy.setState('listen'); };
  const again = h('button', { class: 'mic mic-again', type: 'button' }, h('span', { class: 'mic-disc' }, h('span', { class: 'mic-ring' }), micIcon()), h('span', { class: 'mic-label', text: L('sayAgain') }));
  again.addEventListener('click', (ev) => { ev.stopPropagation(); close(); mic.click(); });
  const yesBtn = btn(L('yes'), yes, 'primary heard-yes');
  const ring = h('i', { class: 'heard-ring' });
  ring.style.animation = 'none';   // the countdown below draws it (kiosk.css's 4 s animation is not used)
  ring.style.transform = 'scaleX(1)';
  yesBtn.appendChild(ring);
  const hint = h('p', { class: 't-m soft heard-hint', text: L('heardHint') });
  const view = h('div', { class: 'sheet heard' },
    h('h1', { class: 't-l head confirm-h', text: nbspLast(r.text || '') }),
    hint,
    h('div', { class: 'vx-row heard-again' }, again),
    h('div', { class: 'row push heard-btns' }, btn(L('confirmNo'), no), h('span', { class: 'grow' }), yesBtn));
  // a touch anywhere but Yes stops the countdown (No and "Say it again" do their own thing as well)
  function onTouch(ev) {
    if (!view.isConnected) { stopCount(false); return; }
    if (yesBtn.contains(ev.target)) return;
    stopCount(true);
  }
  work.classList.add('sheet-open');
  work.appendChild(view);
  const t0 = performance.now();
  tick = every(() => {
    if (!view.isConnected) { stopCount(false); return; }
    const left = 1 - (performance.now() - t0) / HEARD_CONFIRM_MS;
    if (left <= 0) { stopCount(false); yes(); return; }
    ring.style.transform = 'scaleX(' + left.toFixed(3) + ')';
  }, 100);
  addEventListener('pointerdown', onTouch, true);
  if (!REDUCED) {
    const u = unitPx();
    view.animate([{ transform: `translateY(${3 * u}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
  }
  say(900);
  speakLine(L('heardHint'));   // R8: the fixed line of this screen, never the option
}

// ---- A: the room number (3.5). The kiosk counts the failures itself (no session exists yet).
function roomMic(sec) {
  if (!micOk()) return null;
  const said0 = h('p', { class: 't-m vx-said', 'aria-live': 'polite' });
  const hint = h('p', { class: 't-s soft vx-hint', text: L('roomSayHint') });
  const row = h('div', { class: 'vx-row' });
  // Hemy's line takes the place of the lead paragraph, so the keypad keeps its size (1920x1200 and phones)
  const said = { set textContent(v) { said0.textContent = v; const lead = $('.lead', sec); if (lead) lead.style.display = v ? 'none' : ''; }, get textContent() { return said0.textContent; }, style: said0.style };
  // R11: a number not caught never takes the microphone away; Hemy says what happened and it stays
  const fail = (text) => { vx.roomFails += 1; vxSay(said, text ? L('roomHeardNone') : L('micNone')); if (hemy) hemy.setState('listen'); };
  const mic = micButton({
    lang: () => st.lang, source: () => 'tap', hint, hintKey: 'roomSayHint',
    onStart: () => vxSay(said, '', false),
    sending: () => { vxSay(said, L('oneMoment'), false); if (hemy) hemy.setState('think'); },
    onText: async (text, res, seq) => {
      if (!text) { fail(''); return; }
      let r = null;
      try { r = await api('/api/lostkey/room-heard', { text, lang: st.lang }); } catch (e) { r = null; }
      if (seq !== vx.seq || st.screen !== 'lk-room') return;
      if (!r) { vxSay(said, L('micAgain'), false); if (hemy) hemy.setState('listen'); return; }
      if (r.room && roomOk(r.room)) { vxSay(said, '', false); openRoomHeard(sec, String(r.room)); return; }   // R10: the pad's limit
      fail(text);
    },
    onError: (kind) => {
      if (kind === 'never' || kind === 'denied') { mic._block(); vxSay(said, '', false); } else vxSay(said, micFailLine(kind), false);
      if (hemy) hemy.setState('listen');
    },
  });
  row.append(mic, hint);
  return { row, said: said0 };
}
function openRoomHeard(sec, room) {
  const work = $('.work', sec);
  if (!work) return;
  const old = $('.sheet', work);
  if (old) old.remove();
  const parts = L('roomHeard', { room: '\u0001' }).split('\u0001');
  const close = () => { view.remove(); work.classList.remove('sheet-open'); };
  const view = h('div', { class: 'sheet room-heard' },
    h('h1', { class: 't-l head confirm-h' }, parts[0], h('span', { class: 'room-big n', text: room }), parts[1] || ''),
    h('div', { class: 'row push' }, btn(L('no'), () => { close(); st.digits = []; drawDots($('.dots', stage), false); if (hemy) hemy.setState('listen'); }), h('span', { class: 'grow' }),
      btn(L('yes'), () => { close(); st.digits = room.split(''); drawDots($('.dots', stage), false); const pad = $('.pad', stage); if (pad) pad.classList.add('busy'); lkBegin(room); }, 'primary')));
  work.classList.add('sheet-open');
  work.appendChild(view);
  if (!REDUCED) {
    const u = unitPx();
    view.animate([{ transform: `translateY(${3 * u}px)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
  }
  say(900);
}

// ---- B: home and Ask (4.2). The words go to Ask Hemy; the server decides whether they start the lost-key flow.
function lobbyMic(onWords, cls, label, hint) {
  if (!micOk()) return null;
  const said = h('p', { class: 't-s vx-said', 'aria-live': 'polite' });
  const mic = micButton({
    cls, label, hint, hintKey: hint ? 'homeMicHint' : null,
    lang: () => st.lang, source: () => (st.langTap ? 'tap' : 'default'),
    // the words are a question for Ask (T5, R1): a pause of 1.6 s, up to 30 s, the transcript in the language spoken
    // 5 Dec: the first turn on home is usually a hello (HELLO): 1 s of quiet ends it
    turn: () => ({ silenceMs: st.screen === 'home' && helloOn() && !st.helloDone ? 1000 : 1600, maxMs: 30000, decode: 'heard' }),
    onStart: () => { vxSay(said, '', false); if (hint) hint.textContent = L('homeMicHint'); },
    sending: () => { vxSay(said, L('oneMoment'), false); if (hemy) hemy.setState('think'); },
    onText: (text, res) => {
      vxSay(said, '', false);
      if (hemy) hemy.setState('listen');
      if (!text) {
        // R11: nothing heard: Hemy says so and the microphone stays. On home the line takes the hint's place (no new
        // line under it, the field has little room); where the hint is not shown (a phone) it is the line under the button.
        if (hint && hint.getClientRects().length) hint.textContent = L('micNone'); else vxSay(said, L('micNone'), false);
        return;
      }
      onWords(text, res);   // R1: a question never changes the screen language (Ask answers in the question's language)
    },
    onError: (kind) => {
      if (kind === 'never' || kind === 'denied') mic._block();
      vxSay(said, L(kind === 'never' ? 'micNoDevice' : kind === 'denied' ? 'micBlockedShort' : 'micAgain'), false);
      if (hemy) hemy.setState('listen');
    },
  });
  if (mic._blocked()) vxSay(said, L(vx.noDevice ? 'micNoDevice' : 'micBlockedShort'), false);
  return { mic, said };
}
// an Ask reply that says "start": "lost_key": the lost-key flow at the room number, as the home tile does
function startFromAsk() {
  vxEnd();
  startLostKey({ fromAsk: true });
}

// ---- C: one open question in shadow mode (5.6). The result is held, never changed, and shown after send or skip.
async function lkFinish(res) {
  const lk = st.lk;
  if (!openOn() || !lk || !lk.sid || lk.done) { showResult(res); return; }
  lk.done = true;   // the session has ended on the server: nothing is cancelled from here on
  dropLk();
  vxDrop();
  if (hemy) hemy.setState('think');
  let o = null;
  try { o = await api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/open', {}, { timeoutMs: 6000 }); } catch (e) { o = null; }
  if (st.lk !== lk) return;
  if (!o || !o.open || !o.open.oid) { showResult(res); return; }
  show('lk-open', { o: o.open, res });
}
SCREENS['lk-open'] = (p) => {
  const lk = st.lk;
  const o = p.o;
  const sec = screen('lk-open');
  sec.appendChild(h('div', { class: 'field' }, mark(0), slot('hero', 'left')));
  const head = h('h1', { class: 't-l head', in: 0, text: nbspLast(o.text) });
  const input = h('input', { class: 'input', type: 'text', placeholder: L('openPh'), autocomplete: 'off', spellcheck: 'false', enterkeyhint: 'send', maxlength: String(Math.min(300, Number(o.max_chars) || 300)) });
  const said = h('p', { class: 't-m vx-said', 'aria-live': 'polite' });
  let heardText = '';
  let sent = false;
  let restarted = false;
  let timer = 0;
  const waitMs = Math.max(10, Math.min(120, Number(o.wait_s) || 30)) * 1000;
  const arm = () => { clearTimeout(timer); timer = later(() => finish(input.value.trim() ? 'send' : 'skip'), waitMs); };
  const touch = () => { if (!restarted) { restarted = true; arm(); } };
  async function finish(how) {
    if (sent || st.lk !== lk) return;
    sent = true;
    clearTimeout(timer);
    vxDrop();
    const text = how === 'skip' ? '' : input.value.trim().slice(0, 300);
    const via = how === 'skip' || !text ? 'skip' : (heardText && text === heardText ? 'voice' : 'typed');
    input.disabled = true;
    input.blur();
    $$('button', sec).forEach((b) => { b.disabled = true; });
    vxSay(said, L('oneMoment'), false);
    if (hemy) hemy.setState('think');
    let r = null;
    try { r = await api('/api/lostkey/' + encodeURIComponent(lk.sid) + '/open-answer', { oid: o.oid, text: via === 'skip' ? '' : text, via }, { timeoutMs: 6000 }); } catch (e) { r = null; }
    input.value = ''; heardText = '';
    if (st.lk !== lk || st.screen !== 'lk-open') return;
    if (r && r.text) { vxSay(said, r.text); await sleep(1200); if (st.lk !== lk || st.screen !== 'lk-open') return; }
    showResult(p.res);
  }
  // Fixer (FIX.md): with the night call on, a HUMAN result already has a call. While the guest answers the open
  // question, ask for it every 2 s as the call screen does, so /staff sees the guest at Hemy and its key button is
  // not disabled for up to 30 s. The reply is not used here; the call screen polls again once it is shown.
  const heldCall = p.res && p.res.help && p.res.help.call;
  if (heldCall) {
    const ping = () => { if (st.lk === lk && st.screen === 'lk-open') call('/api/lostkey/call/' + encodeURIComponent(heldCall), undefined, { timeoutMs: 3000 }).catch(() => {}); };
    ping();
    every(ping, 2000);
  }
  const sendBtn = btn(L('send'), () => finish('send'), 'primary');
  input.addEventListener('keydown', (e) => { touch(); if (e.key === 'Enter') finish('send'); });
  input.addEventListener('input', () => { touch(); });
  let micRow = null;
  if (micOk()) {
    const mic = micButton({
      lang: () => st.lang, source: () => 'tap',
      turn: () => ({ silenceMs: 1600 }),   // a sentence, not one word: a pause of 1.6 s ends the turn (voice.start's per-turn value)
      onStart: () => { touch(); vxSay(said, '', false); },
      sending: () => { vxSay(said, L('oneMoment'), false); if (hemy) hemy.setState('think'); },
      onText: (text) => { vxSay(said, text ? '' : L('micNone'), false); if (hemy) hemy.setState('listen'); if (sent || !text) return; input.value = text; heardText = text; },
      onError: (kind) => {   // R11: the microphone stays (blocked only without a device or permission)
        if (kind === 'never' || kind === 'denied') mic._block();
        vxSay(said, micFailLine(kind), false);
        if (hemy) hemy.setState('listen');
      },
    });
    micRow = h('div', { class: 'vx-row', in: 2 }, mic);
  }
  sec.appendChild(h('div', { class: 'work' },
    head,
    h('p', { class: 't-s soft note open-note', in: 1, text: L('openNote') }),
    micRow,
    h('div', { class: 'input-row-wrap', in: 3 }, input, sendBtn),
    said,
    h('div', { class: 'row push', in: 4 }, btn(L('skip'), () => finish('skip')))));
  sec._after = () => { arm(); if (hemy) { hemy.lookAt(0.7, -0.1); say(900); } };
  return sec;
};

// ------------------------------------------------------------------------------------------------ the night call
// docs/night/NIGHT-CALL.md, "Robot screen". One calm screen whatever the reason; only the night manager's action
// changes it: calling -> seen -> the key screen | coming. No decision after wait_s, or three failed polls in a row:
// the fallback (the reception phone and the night number). The screen asks every 2 s while it is shown; leaving it
// stops the poll and forgets the call id (forgetOnLeave, goAttract). It never leaves by itself while it waits.
const CALL_PHASES = {
  calling: { h: 'humanH', p: 'callP', s: 'stCalling', live: true },
  seen: { h: 'humanH', p: 'callP', s: 'stSeen', live: true },
  coming: { h: 'comingH', p: 'comingP', s: null },
  fallback: { h: 'humanH', p: 'fallbackP', s: 'stOpen' },
};
const callWait = (s) => Math.max(10, Math.min(600, Number(s) || 60)) * 1000;
function callScreen(p) {
  const sec = screen('lk-human');
  sec.classList.add('call');
  sec.appendChild(h('div', { class: 'field' }, mark(0), slot('outcome', 'center')));
  const head = h('h1', { class: 't-l head', in: 0 });
  const lead = h('p', { class: 't-m soft body lead', in: 1 });
  const stText = h('span', { class: 'call-st' });
  const status = h('p', { class: 't-m call-status', in: 2, role: 'status' }, h('span', { class: 'beacon', 'aria-hidden': 'true' }, h('i'), h('i')), stText);
  const extra = h('div', { class: 'call-extra' });
  sec.appendChild(h('div', { class: 'work' }, head, lead, status, extra,
    h('div', { class: 'row push', in: 5 }, h('span', { class: 'grow' }), btn(L('backToStart'), () => goAttract(false)))));
  const help = p.help || {};
  const c = { id: help.call || null, phase: null, waitMs: callWait(help.wait_s), t0: Date.now(), fails: 0, busy: false, seen: false,
    number: (p.res && p.res.night_number) || NIGHT_NUMBER, sec, parts: { head, lead, status, stText, extra } };
  st.call = c;
  setCallPhase(c, 'calling', true);
  sec._after = () => {
    sound.soft();
    if (hemy) { hemy.setSpeaking(false); hemy.lookAt(0, 0.15); hemy.setState('listen'); }   // attentive, never sad
    if (p.pending) {
      p.pending.then((r) => {
        if (st.call !== c) return;
        if (r && r.help && r.help.call) { c.id = r.help.call; c.waitMs = callWait(r.help.wait_s); pollCall(c); } else setCallPhase(c, 'fallback');
      });
    }
    pollCall(c);
    every(() => pollCall(c), 2000);
  };
  return sec;
}
async function pollCall(c) {
  if (st.call !== c) return;
  if ((c.phase === 'calling' || c.phase === 'seen') && Date.now() - c.t0 >= c.waitMs) setCallPhase(c, 'fallback');
  if (!c.id || c.busy) return;
  c.busy = true;
  let r = null;
  try { r = await call('/api/lostkey/call/' + encodeURIComponent(c.id), undefined, { timeoutMs: 3000 }); } catch (e) { r = null; }
  c.busy = false;
  if (st.call !== c) return;
  if (!r || !r.state) {
    c.fails += 1;
    if (c.fails >= 3 && (c.phase === 'calling' || c.phase === 'seen')) setCallPhase(c, 'fallback');
    return;
  }
  c.fails = 0;
  if (r.state === 'key' && r.key && r.key.valid_until) {
    st.call = null;
    show('lk-key', { res: { outcome: 'LIMITED', key: { room: r.key.room || null, valid_until: r.key.valid_until }, released: true } });
    return;
  }
  if (r.state === 'coming') { setCallPhase(c, 'coming'); return; }
  if (r.state === 'seen' && !c.seen) {
    c.seen = true;
    if (c.phase === 'calling') setCallPhase(c, 'seen');
    else if (c.phase === 'fallback') { swapIn([c.parts.status], () => { c.parts.stText.textContent = L('stSeen'); }); if (hemy) hemy.play('nod'); }
  }
}
function setCallPhase(c, phase, first) {
  if (st.call !== c || c.phase === phase) return;
  const prev = c.phase;
  c.phase = phase;
  lastAct = Date.now();   // after a change the guest has the whole idle time to read it
  const d = CALL_PHASES[phase];
  const { head, lead, status, stText, extra } = c.parts;
  const fill = () => {
    head.textContent = L(d.h);
    lead.textContent = L(d.p);
    status.style.display = d.s ? '' : 'none';
    status.classList.toggle('live', !!d.live);
    stText.textContent = d.s ? L(phase === 'fallback' && c.seen ? 'stSeen' : d.s) : '';
    if (phase !== 'seen') speakLine(phase === 'fallback' ? L(d.p) : L(d.h) + ' ' + L(d.p));   // R8: never the number
    extra.textContent = '';
    if (phase === 'fallback') extra.appendChild(facts([{ cls: 'phone', label: L('nightNumber'), node: h('span', { class: 'phone-num', text: c.number }) }]));
    tidy(c.sec);
  };
  if (first) { fill(); return; }
  if (prev === 'calling' && phase === 'seen') swapIn([status], fill);   // only the status line changes
  else swapIn([head, lead, status, extra], fill);
  if (!hemy) return;
  if (phase === 'seen') hemy.play('nod');
  else if (phase === 'coming') { hemy.play('happy'); later(() => hemy.setState('reassure'), 1300); }
  else if (phase === 'fallback') hemy.setState('reassure');
}
// a calm change in place: the parts fade out (160 ms), change, and rise in again (transform and opacity only)
function swapIn(els, change) {
  if (REDUCED) { change(); return; }
  if (document.hidden) { change(); return; }   // R15: a tab in the background changes at once
  const outs = els.map((el) => el.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, easing: 'ease-in', fill: 'forwards' }));
  let done = false;
  Promise.race([Promise.all(outs.map((a) => a.finished.catch(() => null))), sleep(400)]).then(() => {
    if (done) return;
    done = true;
    change();
    const u = unitPx();
    els.forEach((el, i) => {
      outs[i].cancel();
      el.animate([{ opacity: 0, transform: `translateY(${u}px)` }, { opacity: 1, transform: 'none' }], { duration: 420, delay: i * 70, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
    });
  });
}

// ================================================================================================ boot
// The browser's Back must not leave the kiosk (about:blank, or the page that was open before). Chrome skips history
// entries made without a tap, so an entry is pushed at the start, after every Back, and on the next tap after those.
function trapBack() {
  const push = () => { try { history.pushState({ hemy: 1 }, '', location.href); } catch (e) { /* ignore */ } };
  let armed = false;
  push();
  addEventListener('popstate', () => { push(); armed = false; });
  addEventListener('pointerdown', () => { if (!armed) { armed = true; push(); } }, true);
}
// K6: a closed tab cancels its open lost-key session at once (keepalive: the request outlives the page). A reload by
// keyboard (F5, Ctrl+R) keeps the session for resumeLostKey(), and kiosk.css switches pull-to-refresh off. Any other
// reload (a browser's reload button) cannot be told from a close: it cancels too, and the guest starts again.
let reloadKey = false;
addEventListener('keydown', (e) => { if (e.key === 'F5' || ((e.ctrlKey || e.metaKey) && (e.key === 'r' || e.key === 'R'))) reloadKey = true; }, true);
addEventListener('pagehide', (e) => {
  const lk = st.lk;
  if (e.persisted || reloadKey || MOCK || !lk || !lk.sid || lk.done || !kioskFlag('kiosk_close_cancels')) return;
  lk.done = true;
  dropLk();
  // sendBeacon is made for this moment (the page is going away); fetch with keepalive where it is missing or refused
  const url = '/api/lostkey/' + encodeURIComponent(lk.sid) + '/cancel';
  let sent = false;
  try { sent = !!(navigator.sendBeacon && navigator.sendBeacon(url, new Blob(['{}'], { type: 'application/json' }))); } catch (err) { sent = false; }
  if (!sent) {
    try { fetch(url, { method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' }, body: '{}' }).catch(() => {}); } catch (err) { /* best effort */ }
  }
});

// K2: the first health answer decides the test switches. The real server says "test_switches": false (the release
// script sets HEMY_TEST_SWITCHES=off); a server without the field behaves as before; no answer at all: no switches.
async function firstHealth() {
  for (let i = 0; i < 3; i++) {
    try { const r = await httpApi('/api/health', undefined, { timeoutMs: 4000 }); if (r && typeof r === 'object') return r; } catch (e) { /* again */ }
    await sleep(800);
  }
  return null;
}
async function boot() {
  applyLang();
  const hl = await firstHealth();
  if (hl) st.health = hl;
  SWITCHES = !!hl && hl.test_switches !== false;
  MOCK = SWITCHES && P.has('mock');
  startIdle();
  if (MOCK) {
    const m = await import('./mock.js');
    call = m.createMock(P);
    try { st.health = Object.assign({}, st.health, await call('/api/health')); } catch (e) { /* keep the server's */ }
  }
  // Both font files are in before the first screen is measured (fonts.ready alone resolves at once while no text
  // uses them yet): after a reload in the middle of the questions the first screen is a question, fitted at once.
  try {
    const fonts = document.fonts;
    if (fonts && fonts.load) await Promise.race([Promise.all([fonts.load('1em Archivo'), fonts.load('1em "Instrument Sans"')]).then(() => fonts.ready), sleep(2500)]);
  } catch (e) { /* ignore */ }
  try {
    hemy = await mountCharacter($('#hemy'), { placement: 'hero', placeholder: P.has('placeholder') });
  } catch (e) { console.warn('Hemy: no character', e); hemy = null; }
  await vxBoot();   // wave 2: only when /api/health says voice_answers
  await spBoot();   // R8: only when /api/health says speak "on"
  try { const c = await call('/api/catalog', undefined, { timeoutMs: 4000 }); if (c && typeof c === 'object') st.catalog = c; } catch (e) { /* the defaults */ }
  await syncClock();
  applyTime();
  setInterval(syncClock, 60000);
  refreshBadge();
  setInterval(refreshBadge, 60000);
  trapBack();
  if (MOCK) document.body.appendChild(h('div', { id: 'mock-badge', text: 'Mock data' }));   // a fake key screen is marked as one
  if (MOCK && P.get('screen')) {
    const m = await import('./mock.js');
    await m.jump(P.get('screen'), { st, show, api, lkNext, dealQuestion, openSheet, openConfirm, showResult, deskHelp, openPrivacy, SCREENS, P });
  } else if (!(await resumeLostKey())) {
    show('attract');
  }
  if (SWITCHES) window.__hemy = { st, show, hemy, goAttract, vx, sp };   // for the Playwright checks (a test switch, K2)
}
boot();
