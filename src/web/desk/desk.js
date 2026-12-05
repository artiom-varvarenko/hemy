// /desk: teammates log real check-ins and the stay events Hemy will later ask about.
// Speed first: every tap logs at once for the room on the card; a 5-second undo window before it is sent;
// events that cannot be sent wait on this device (localStorage) and retry by themselves.
// Bystander rule: the page never lists what a guest took or ordered, only counts; the last entry shows for a few seconds.
import { api, stream, replayBadge } from '/static/shared/api.js';
import {
  el, svg, clear, $, hm, weekday, CATALOG_FALLBACK, REQUEST_LABELS, REQUEST_NEEDS_TIME, TOPIC_LABELS, LANG_NAMES,
  outcomeOf, watchConnection, reducedMotion, handoverBanner,
} from '/static/shared/ops.js';

const UNDO_MS = 5000;
const QKEY = 'hemy.desk.queue.v1';
const LABELS = [['genuine', 'Genuine'], ['stranger', 'Stranger'], ['watched', 'Watched'], ['companion', 'Companion'], ['told', 'Told']];
const LABEL_TEXT = Object.fromEntries(LABELS);
const TIME_PICKS = {
  wake_up: ['06:00', '06:30', '07:00', '07:30', '08:00'],
  taxi: ['06:30', '08:00', '09:30', '12:00', '18:00'],
  late_checkout: ['12:00', '13:00', '14:00'],
  table_booking: ['19:00', '19:30', '20:00', '20:30'],
  spa_booking: ['08:00', '10:00', '17:00', '19:00'],
};
const TAXI_TO = [['airport', 'Airport'], ['station', 'Station'], ['city', 'City'], ['other', 'Other']];

const S = {
  catalog: CATALOG_FALLBACK, stays: [], sessions: [], target: null, last: null,
  tab: 'minibar', tray: [], req: { kind: null, time: '', dest: 'airport' },
  showAll: false, now: '', seen: new Set(), rooms: new Set(), editing: new Set(), who: {}, loadedOnce: false,
};

// ================= check-in form =================
const form = $('#ci');
const go = $('#go');
const errBox = $('#ci-err');
const segs = {};
form.querySelectorAll('.o-seg').forEach((seg) => {
  segs[seg.dataset.name] = seg;
  setSeg(seg, seg.dataset.value);
  seg.addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setSeg(seg, b.dataset.v); });
});
function setSeg(seg, v) { seg.dataset.value = v; seg.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v))); }

const F = form.elements;
F.participant.dataset.auto = '1';
F.participant.addEventListener('input', () => { F.participant.dataset.auto = F.participant.value ? '0' : '1'; });
F.room.addEventListener('input', () => { F.room.value = F.room.value.replace(/\D/g, ''); });

function normCode(v) {
  const m = /^\s*[pP]?\s*(\d{1,3})\s*$/.exec(v || '');
  if (!m || !Number(m[1])) return null;
  return 'P' + String(Number(m[1])).padStart(2, '0');
}
function nextCode() {
  let max = 0;
  for (const s of S.stays) for (const c of codesOf(s)) { const m = /^P(\d+)$/.exec(c); if (m) max = Math.max(max, Number(m[1])); }
  return 'P' + String(max + 1).padStart(2, '0');
}
function codesOf(s) { return [s.participant].concat(Array.isArray(s.co_participants) ? s.co_participants : []).map((x) => String(x || '')).join(' ').split(/[^A-Za-z0-9]+/).filter(Boolean); }
function suggestCode() { if (F.participant.dataset.auto === '1') F.participant.value = nextCode(); }

function fail(msg, input) { errBox.textContent = msg; if (input) input.focus(); }

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  errBox.textContent = '';
  const first = F.first.value.trim();
  const participant = normCode(F.participant.value);
  const togetherRaw = F.together.value.trim();
  const together = togetherRaw ? normCode(togetherRaw) : null;
  const room = F.room.value.trim();
  if (!first) return fail('First name is missing.', F.first);
  if (!participant) return fail('The code should look like P07.', F.participant);
  if (togetherRaw && !together) return fail('"Shares room with" needs a code like P06.', F.together);
  if (together && together === participant) return fail('A guest cannot share a room with their own code.', F.together);
  if (room && !/^\d{3,4}$/.test(room)) return fail('Room is three digits, or leave it empty.', F.room);
  const body = {
    first, participant, lang: segs.lang.dataset.value,
    adults: Number(segs.adults.dataset.value), children: Number(segs.children.dataset.value),
    nights: Number(segs.nights.dataset.value), breakfast: segs.breakfast.dataset.value === 'yes',
    room: room || null, together_with: together,
  };
  go.disabled = true; go.setAttribute('aria-busy', 'true'); go.textContent = 'Checking in…';
  try {
    const r = await api('/api/desk/checkin', body, { timeoutMs: 12000 });
    const roomOut = String(r.room);
    S.last = Object.assign({}, body, r, { room: roomOut });
    F.first.value = ''; F.together.value = ''; F.room.value = '';
    F.participant.dataset.auto = '1';
    setSeg(segs.adults, '1'); setSeg(segs.children, '0');
    await loadStays();
    selectRoom(roomOut, { mint: true });
    setTab('minibar');
  } catch (ex) {
    fail(ex.status ? 'Not checked in: ' + (ex.message || 'server said no') : 'Server not reachable. Write this guest on the paper sheet.');
  } finally {
    go.disabled = false; go.removeAttribute('aria-busy'); go.textContent = 'Check in';
  }
});

$('#newguest').addEventListener('click', () => { showForm(); });
function showForm() {
  $('#cardview').hidden = true; form.hidden = false;
  suggestCode();
  F.first.focus();
}

// ================= the key card (left) =================
function waveIcon() {
  const a = { fill: 'none', stroke: 'currentColor', 'stroke-width': '2.2', 'stroke-linecap': 'round' };
  return svg('svg', { class: 'kc-wave', viewBox: '0 0 24 24', 'aria-hidden': 'true' },
    svg('path', Object.assign({ d: 'M6.54 8.46A5 5 0 0 1 6.54 15.54' }, a)),
    svg('path', Object.assign({ d: 'M9.36 5.64A9 9 0 0 1 9.36 18.36' }, a)),
    svg('path', Object.assign({ d: 'M12.19 2.81A13 13 0 0 1 12.19 21.19' }, a)));
}
function showCard(room, mint) {
  const stay = stayOf(room) || { room };
  const isLast = S.last && S.last.room === room;
  const code = isLast ? S.last.participant : (stay.participant || '');
  const card = el('div', { class: 'keycard' + (mint && !reducedMotion() ? ' is-new' : ''), role: 'img', 'aria-label': 'Key card for room ' + room },
    el('div', { class: 'kc-top' }, el('span', { text: 'Hotel Apertus Basel' }), el('span', { class: 'kc-code o-num', text: code }), waveIcon()),
    el('div', { class: 'kc-room o-num' }, String(room).split('').map((ch, i) => el('span', { text: ch, style: 'animation-delay:' + (200 + i * 70) + 'ms' }))),
    el('div', { class: 'kc-sweep' }));
  clear($('#cardstage')).append(card);
  const facts = clear($('#facts'));
  if (isLast) {
    const L = S.last;
    const people = L.adults + (L.adults === 1 ? ' adult' : ' adults') + (L.children ? ', ' + L.children + (L.children === 1 ? ' child' : ' children') : '');
    facts.append(...[
      el('span', { text: L.first }),
      el('span', { text: L.nights + (L.nights === 1 ? ' night' : ' nights') }),
      el('span', { text: LANG_NAMES[L.lang] || L.lang }),
      el('span', { text: people }),
      el('span', { text: L.breakfast ? 'Breakfast' : 'No breakfast' }),
      L.together_with ? el('span', { text: 'With ' + L.together_with }) : null,
      L.booking_ref ? el('span', { class: 'd-ref o-num', text: 'Booking ' + L.booking_ref }) : null].filter(Boolean));
  } else {
    facts.append(...[
      stay.first ? el('span', { text: stay.first }) : null,
      el('span', { text: stay.solo === false ? 'Shared room' : 'One guest' }),
      stay.locked ? el('span', { text: 'Self-service locked' }) : null].filter(Boolean));
  }
  renderSteps();
  form.hidden = true; $('#cardview').hidden = false;
}

// what has been logged for this guest from this desk (kinds only, never the items: bystanders can see the screen)
const DKEY = 'hemy.desk.done.v1';
const done = (() => { try { return JSON.parse(localStorage.getItem(DKEY) || '{}') || {}; } catch (e) { return {}; } })();
function markDone(room, where, delta) {
  const r = done[room] || (done[room] = {});
  r[where] = Math.max(0, (r[where] || 0) + delta);
  try { localStorage.setItem(DKEY, JSON.stringify(done)); } catch (e) { /* memory only */ }
  renderSteps();
}
const STEPS = [['minibar', 'Minibar', 'minibar'], ['bar', 'Bar drink', 'bar'], ['asked Hemy', 'Asked Hemy', 'topic'], ['request', 'Request', 'request']];
function renderSteps() {
  const box = clear($('#steps'));
  if (!S.target) return;
  const r = done[S.target.room] || {};
  const tick = () => svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' }, svg('path', { d: 'M4 12.5l5 5L20 6.5', fill: 'none', stroke: 'currentColor', 'stroke-width': '3.2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
  for (const [where, text, tab] of STEPS) {
    const ok = (r[where] || 0) > 0;
    box.append(el('li', { class: 'd-step' + (ok ? ' is-done' : ''), onclick: () => setTab(tab) },
      el('span', { class: 'd-step-mark' }, tick()), el('span', { text })));
  }
}

// ================= target room + logging (right) =================
function stayOf(room) { return S.stays.find((s) => String(s.room) === String(room)) || null; }
function selectRoom(room, opts) {
  opts = opts || {};
  room = String(room);
  const stay = stayOf(room);
  const changed = !S.target || S.target.room !== room;
  S.target = { room, participant: stay ? stay.participant : (S.last && S.last.room === room ? S.last.participant : ''), first: stay ? stay.first : '' };
  if (changed) { S.tray = []; S.req.kind = null; }
  renderTarget(changed);
  renderSteps();
  renderRack();
  renderGrids();
  renderTray();
  if (opts.mint || form.hidden || !F.first.value.trim()) showCard(room, !!opts.mint);
}
function renderTarget(flash) {
  const t = $('#target');
  if (!S.target) {
    t.classList.add('is-empty');
    $('#t-room').textContent = 'No room';
    $('#t-who').textContent = 'Check a guest in, or pick a room below';
  } else {
    t.classList.remove('is-empty');
    $('#t-room').textContent = 'Room ' + S.target.room;
    $('#t-who').textContent = [S.target.participant, S.target.first].filter(Boolean).join(' · ');
    if (flash && !reducedMotion()) { t.classList.remove('is-flash'); void t.offsetWidth; t.classList.add('is-flash'); }
  }
}

// tabs
$('#tabs').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setTab(b.dataset.tab); });
function setTab(tab) {
  S.tab = tab;
  document.querySelectorAll('#tabs button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.tab === tab)));
  document.querySelectorAll('.d-panel').forEach((p) => p.classList.toggle('is-on', p.dataset.panel === tab));
  renderTray();
}

function chip(label, onTap, sub) {
  const m = /^(.*?)\s*\((.+)\)\s*$/.exec(label);
  const main = m ? m[1] : label;
  const small = sub || (m ? m[2] : null);
  const b = el('button', { type: 'button', class: 'd-chip' }, el('span', { text: main }), small ? el('small', { text: small }) : null);
  b.addEventListener('click', () => {
    if (!S.target) return;
    if (!reducedMotion()) { b.classList.remove('is-hit'); void b.offsetWidth; b.classList.add('is-hit'); }
    onTap(b);
  });
  return b;
}
function itemsOf(list) { return (list || []).map((x) => (typeof x === 'string' ? x : (x && (x.name || x.label || x.id)) || '')).filter(Boolean); }
function kindsOf(list) { return (list || []).map((x) => (typeof x === 'string' ? x : (x && (x.id || x.kind || x.name)) || '')).filter(Boolean); }

function renderGrids() {
  const off = !S.target;
  const room = () => S.target.room;
  // minibar: one tap = one item taken (like the sensor minibar)
  const gm = clear($('#g-minibar'));
  for (const item of itemsOf(S.catalog.minibar)) {
    const b = chip(item, () => enqueue({ type: 'minibar', room: room(), item }, item, 'minibar'));
    b.disabled = off; gm.append(b);
  }
  // bar: build the order, then log it once
  const gb = clear($('#g-bar'));
  for (const item of itemsOf(S.catalog.bar)) {
    const n = S.tray.filter((x) => x === item).length;
    const b = chip(item, () => { S.tray.push(item); renderGrids(); renderTray(); });
    b.disabled = off;
    if (n) { b.setAttribute('aria-pressed', 'true'); b.append(el('span', { class: 'd-count o-num', text: '×' + n })); }
    gb.append(b);
  }
  // requests: pick the kind, then the time if it needs one
  const gr = clear($('#g-request'));
  for (const kind of kindsOf(S.catalog.request_kinds)) {
    const b = chip(REQUEST_LABELS[kind] || kind, () => { S.req.kind = S.req.kind === kind ? null : kind; S.req.time = ''; renderGrids(); renderDetail(); });
    b.disabled = off;
    if (S.req.kind === kind) b.setAttribute('aria-pressed', 'true');
    gr.append(b);
  }
  // asked Hemy: one tap
  const gt = clear($('#g-topic'));
  for (const topic of kindsOf(S.catalog.hemy_topics)) {
    const b = chip(TOPIC_LABELS[topic] || topic, () => enqueue({ type: 'hemy_topic', room: room(), topic }, TOPIC_LABELS[topic] || topic, 'asked Hemy'));
    b.disabled = off; gt.append(b);
  }
  renderDetail();
}

function renderDetail() {
  const box = clear($('#req-detail'));
  const kind = S.req.kind;
  if (!kind || !S.target) { box.hidden = true; return; }
  box.hidden = false;
  const name = REQUEST_LABELS[kind] || kind;
  if (REQUEST_NEEDS_TIME[kind]) {
    box.append(el('span', { class: 'd-lab', text: 'Time' }));
    for (const t of TIME_PICKS[kind] || []) {
      box.append(el('button', { type: 'button', class: 'o-btn o-num', 'aria-pressed': String(S.req.time === t), text: t, onclick: () => { S.req.time = t; renderDetail(); } }));
    }
    const inp = el('input', { class: 'o-input o-num', type: 'time', value: S.req.time, 'aria-label': 'Other time' });
    inp.addEventListener('change', () => { S.req.time = inp.value; renderDetail(); });
    box.append(inp);
    if (kind === 'taxi') {
      box.append(el('span', { class: 'd-lab', text: 'To', style: 'margin-left:16px' }));
      for (const [v, t] of TAXI_TO) box.append(el('button', { type: 'button', class: 'o-btn', 'aria-pressed': String(S.req.dest === v), text: t, onclick: () => { S.req.dest = v; renderDetail(); } }));
    }
  }
  const ready = !REQUEST_NEEDS_TIME[kind] || /^\d\d:\d\d$/.test(S.req.time);
  const detail = kind === 'taxi' ? (S.req.time + ' ' + S.req.dest) : (REQUEST_NEEDS_TIME[kind] ? S.req.time : '');
  const logBtn = el('button', {
    type: 'button', class: 'o-btn o-btn-field', text: ready ? 'Log ' + name.toLowerCase() + (S.req.time ? ' ' + S.req.time : '') : 'Pick a time',
    style: 'margin-left:auto',
    onclick: () => {
      if (!ready) return;
      enqueue({ type: 'request', room: S.target.room, kind, detail }, name + (detail ? ' ' + detail : ''), 'request');
      S.req.kind = null; S.req.time = ''; renderGrids();
    },
  });
  logBtn.disabled = !ready;
  box.append(logBtn);
}

function traySummary() {
  const counts = new Map();
  for (const x of S.tray) counts.set(x, (counts.get(x) || 0) + 1);
  return Array.from(counts.entries()).map(([k, n]) => (n > 1 ? k + ' ×' + n : k)).join(' · ');
}
function renderTray() {
  const tray = $('#tray');
  const on = S.tab === 'bar' && S.tray.length > 0 && !!S.target;
  tray.hidden = !on;
  $('#toast').style.display = on ? 'none' : '';
  if (!on) return;
  clear(tray).append(
    el('span', { class: 'd-tray-text', text: traySummary() }),
    el('button', { type: 'button', class: 'o-btn o-btn-quiet', text: 'Clear', onclick: () => { S.tray = []; renderGrids(); renderTray(); } }),
    el('button', {
      type: 'button', class: 'o-btn o-btn-field', text: 'Log bar order',
      onclick: () => { const items = S.tray.slice(); const sum = traySummary(); S.tray = []; enqueue({ type: 'pos', room: S.target.room, outlet: 'bar', items }, sum, 'bar'); renderGrids(); renderTray(); },
    }));
}

// ================= event queue with undo =================
let queue = loadQueue();
function loadQueue() {
  try { const q = JSON.parse(localStorage.getItem(QKEY) || '[]'); return Array.isArray(q) ? q.map((it) => Object.assign(it, { state: 'pending' })) : []; } catch (e) { return []; }
}
function saveQueue() { try { localStorage.setItem(QKEY, JSON.stringify(queue)); } catch (e) { /* private mode: keep in memory */ } }
function enqueue(body, label, where) {
  const it = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), body, label, where, due: Date.now() + UNDO_MS, tries: 0, state: 'pending' };
  queue.push(it); saveQueue();
  markDone(body.room, where, 1);
  showToast({ kind: 'pending', it });
}
function undo() {
  for (let i = queue.length - 1; i >= 0; i--) {
    const it = queue[i];
    if (it.state === 'pending' && it.tries === 0) { queue.splice(i, 1); saveQueue(); markDone(it.body.room, it.where, -1); showToast({ kind: 'undone', it }); return true; }
  }
  return false;
}
async function send(it) {
  it.state = 'sending';
  try {
    await api('/api/desk/event', it.body, { timeoutMs: 8000 });
    queue = queue.filter((x) => x !== it); saveQueue();
    if (toastNow && toastNow.it === it) showToast({ kind: 'saved', it });
    softRefresh();
  } catch (e) {
    if (e.status && e.status >= 400 && e.status < 500 && e.status !== 401) {   // 401: the login is gone, keep it
      queue = queue.filter((x) => x !== it); saveQueue();
      markDone(it.body.room, it.where, -1);
      showToast({ kind: 'error', it, msg: e.message || 'refused' });
    } else {
      it.state = 'pending'; it.tries += 1; it.due = Date.now() + 4000; saveQueue();
      if (toastNow && toastNow.it === it) toastNow = null;   // its Undo no longer applies: show "N entries wait"
      showWaiting();
    }
  }
}
setInterval(() => { const t = Date.now(); for (const it of queue) if (it.state === 'pending' && it.due <= t) send(it); }, 300);
window.addEventListener('pagehide', () => {
  // leaving inside the undo window: send what is pending now (the user meant it). An entry that already failed
  // once stays in the queue on this device: the server is not reachable, and fetch() would not say so in time.
  for (const it of queue.slice()) {
    if (it.state !== 'pending' || it.tries > 0) continue;
    try { fetch('/api/desk/event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(it.body), keepalive: true }); queue = queue.filter((x) => x !== it); } catch (e) { /* keep it */ }
  }
  saveQueue();
});
document.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !/^(INPUT|TEXTAREA)$/.test((e.target && e.target.tagName) || '')) { if (undo()) e.preventDefault(); }
});

let toastNow = null;
let toastHide = null;
function showToast(t) {
  toastNow = t;
  const box = clear($('#toast'));
  box.classList.toggle('is-error', t.kind === 'error');
  clearTimeout(toastHide);
  const it = t.it;
  const where = it.where === 'minibar' ? 'minibar' : it.where === 'bar' ? 'bar' : it.where === 'request' ? 'request' : 'asked Hemy';
  if (t.kind === 'pending') {
    box.append(
      el('span', { class: 'd-toast-text' }, it.label, el('span', { class: 'o-soft', text: '  ·  ' + where + ', room ' + it.body.room })),
      el('button', { type: 'button', class: 'o-btn', text: 'Undo', onclick: () => undo() }));
    const bar = el('div', { class: 'd-toast-bar' });
    box.append(bar);
    if (!reducedMotion() && bar.animate) bar.animate([{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], { duration: Math.max(0, it.due - Date.now()), easing: 'linear', fill: 'forwards' });
  } else if (t.kind === 'saved') {
    box.append(el('span', { class: 'd-toast-text' }, 'Saved: ' + it.label, el('span', { class: 'o-soft', text: '  ·  room ' + it.body.room })));
    toastHide = setTimeout(hideToast, 2600);
  } else if (t.kind === 'undone') {
    box.append(el('span', { class: 'd-toast-text' }, 'Undone: ' + it.label, el('span', { class: 'o-soft', text: '  ·  room ' + it.body.room })));
    toastHide = setTimeout(hideToast, 2600);
  } else if (t.kind === 'error') {
    box.append(el('span', { class: 'd-toast-text', text: 'Not saved: ' + it.label + ' (' + t.msg + ')' }),
      el('button', { type: 'button', class: 'o-btn', text: 'OK', onclick: hideToast }));
  }
  box.classList.add('is-on');
  showWaiting();
}
function hideToast() { $('#toast').classList.remove('is-on'); toastNow = null; showWaiting(); }
function showWaiting() {
  const waiting = queue.filter((x) => x.tries > 0).length;
  if (!waiting || (toastNow && toastNow.kind === 'pending')) return;
  const box = clear($('#toast'));
  box.classList.add('is-error', 'is-on');
  box.append(el('span', { class: 'd-toast-text', text: waiting + (waiting === 1 ? ' entry waits' : ' entries wait') + ' for the server; kept on this device and sent by itself.' }));
  toastNow = { kind: 'waiting', it: {} };
}

// ================= the house: key rack + lost-key tries =================
$('#all').addEventListener('click', () => { S.showAll = !S.showAll; $('#all').setAttribute('aria-pressed', String(S.showAll)); renderRack(); });
const jump = $('#jump');
jump.addEventListener('input', () => { jump.value = jump.value.replace(/\D/g, ''); jumpErr(''); });
jump.addEventListener('keydown', (e) => {
  if (e.key !== 'Enter') return;
  e.preventDefault();
  const r = jump.value.trim();
  if (!r) return;
  if (stayOf(r)) { selectRoom(r); jump.value = ''; jump.blur(); } else jumpErr('Room ' + r + ' is not in house');
});
function jumpErr(t) {
  let n = $('#jump-err');
  if (!t) { if (n) n.remove(); return; }
  if (!n) { n = el('p', { id: 'jump-err', class: 'd-jump-err' }); $('#rack').before(n); }
  n.textContent = t;
}

function renderRack() {
  const rack = clear($('#rack'));
  const byRoom = new Map();
  for (const s of S.stays) {
    if (s.status && s.status !== 'in_house') continue;
    const k = String(s.room);
    const prev = byRoom.get(k);
    if (!prev) byRoom.set(k, Object.assign({}, s, { room: k, codes: codesOf(s) }));
    else {
      prev.codes = prev.codes.concat(codesOf(s)); prev.events = (prev.events || 0) + (s.events || 0);
      prev.sessions_tonight = Math.max(prev.sessions_tonight || 0, s.sessions_tonight || 0); prev.locked = prev.locked || s.locked;
    }
  }
  let list = Array.from(byRoom.values());
  const withCode = list.filter((s) => s.codes.length);
  if (!S.showAll) list = withCode;
  list.sort((a, b) => (parseInt(a.room, 10) || 0) - (parseInt(b.room, 10) || 0) || a.room.localeCompare(b.room));
  $('#n-in').textContent = String(list.length);
  // every in-house room locked at once = the hotel-wide pause after 3 failed tries (reset in /staff)
  const all = Array.from(byRoom.values()).filter((s) => s.room && s.room !== 'null');
  $('#paused').hidden = !(all.length > 1 && all.every((s) => s.locked));
  // night pass (HEMY_HOTEL_LOCK=alert): the pause ends by itself; say when
  $('#paused').textContent = S.pausedUntil ? 'Self-service is paused hotel-wide after 3 failed tries, until ' + hm(S.pausedUntil) + ' (no key meanwhile). Staff can end it in /staff.' : 'Self-service is paused hotel-wide after 3 failed tries. Staff can reset it in /staff.';
  if (!list.length) {
    rack.append(el('p', { class: 'd-empty', text: S.showAll ? 'Nobody in house yet.' : 'No desk guests yet. Check the first one in on the left.' }));
    return;
  }
  for (const s of list) {
    const tries = s.sessions_tonight || 0;
    const fresh = S.loadedOnce && !S.rooms.has(s.room);
    const b = el('button', {
      type: 'button', class: 'rk' + (s.codes.length ? '' : ' is-synthetic') + (s.locked ? ' is-locked' : '') + (fresh && !reducedMotion() ? ' is-fresh' : ''),
      'aria-pressed': String(!!S.target && S.target.room === s.room),
      'aria-label': 'Room ' + s.room + (s.codes.length ? ', ' + s.codes.join(' and ') : ''),
      onclick: () => selectRoom(s.room),
    },
    el('span', { class: 'rk-line' },
      el('span', { class: 'rk-room o-num', text: s.room }),
      s.locked ? el('span', { class: 'rk-tries', text: 'locked' }) : tries ? el('span', { class: 'rk-tries o-num', text: tries + (tries === 1 ? ' try' : ' tries') }) : null),
    el('span', { class: 'rk-line' },
      el('span', { class: 'rk-code o-num', text: s.codes.length ? s.codes.join(' + ') : 'Hotel guest' }),
      dots(s.events || 0)));
    rack.append(b);
  }
  for (const s of list) S.rooms.add(s.room);
}

function dots(n) {
  const box = el('span', { class: 'rk-dots', title: n + ' logged', 'aria-label': n + ' logged' });
  if (!n) box.append(el('span', { class: 'rk-dot is-none' }));
  for (let i = 0; i < Math.min(n, 5); i++) box.append(el('span', { class: 'rk-dot' }));
  if (n > 5) box.append(el('span', { class: 'rk-more', text: '+' }));
  return box;
}

function renderSessions() {
  const box = $('#sessions');
  if (box.contains(document.activeElement) && document.activeElement.tagName === 'INPUT') return; // do not wipe a code being typed
  clear(box);
  const list = S.sessions.slice(0, 40);
  let open = 0;
  if (!list.length) box.append(el('p', { class: 'd-empty', text: 'No lost-key tries yet. They appear here live.' }));
  for (const s of list) {
    if (!s.label && s.outcome) open += 1;
    const o = outcomeOf(s.outcome);
    const fresh = S.loadedOnce && !S.seen.has(s.sid);
    const item = el('div', { class: 'ss' + (fresh && !reducedMotion() ? ' is-new' : '') },
      el('div', { class: 'ss-top' },
        el('span', { class: 'ss-time o-num', text: hm(s.started || s.ended || '') }),
        el('span', { class: 'ss-room o-num', text: 'Room ' + (s.room || s.room_masked || '?') }),
        s.n_questions != null ? el('span', { class: 'ss-n o-num', text: s.n_questions + (s.n_questions === 1 ? ' question' : ' questions') }) : null,
        el('span', { class: 'ss-out tone-' + o.tone, text: s.outcome ? o.short : 'Still asking' })));
    if (s.label && !S.editing.has(s.sid)) {
      item.append(el('div', { class: 'ss-done' },
        el('span', { class: 'ss-done-text', text: (LABEL_TEXT[s.label] || s.label) + (s.participant ? ' · tried by ' + s.participant : '') }),
        el('button', { type: 'button', class: 'o-btn o-btn-quiet', text: 'Change', onclick: () => { S.editing.add(s.sid); renderSessions(); } })));
    } else {
      const who = el('input', { class: 'o-input o-num', placeholder: 'Tried by P__', maxlength: '4', value: S.who[s.sid] || s.participant || '', 'aria-label': 'Code of the person who tried' });
      who.addEventListener('input', () => { S.who[s.sid] = who.value; });
      const grid = el('div', { class: 'ss-labels' });
      for (const [kind, text] of LABELS) {
        grid.append(el('button', { type: 'button', class: 'o-btn', 'aria-pressed': String(s.label === kind), text, onclick: () => label(s, kind, who.value) }));
      }
      grid.append(who);
      item.append(grid);
    }
    box.append(item);
  }
  for (const s of list) S.seen.add(s.sid);
  $('#n-open').textContent = open ? open + ' to label' : '';
}
async function label(s, kind, whoRaw) {
  const participant = whoRaw && whoRaw.trim() ? normCode(whoRaw) : null;
  const prev = { label: s.label, participant: s.participant };
  s.label = kind; s.participant = participant; S.editing.delete(s.sid);
  if (document.activeElement) document.activeElement.blur();
  renderSessions();
  try { await api('/api/desk/attempt', { sid: s.sid, kind, participant }); }
  catch (e) { s.label = prev.label; s.participant = prev.participant; renderSessions(); showToast({ kind: 'error', it: { label: 'label for room ' + (s.room || '?'), body: {} }, msg: e.message || 'server not reachable' }); }
}

// ================= data =================
async function loadStays() {
  try {
    const r = await api('/api/desk/stays', undefined, { timeoutMs: 8000 });
    S.stays = (r.stays || r || []).map((s) => Object.assign({}, s, { room: String(s.room) }));
    S.pausedUntil = r.paused_until || null;   // night pass: the end of the hotel-wide pause (HEMY_HOTEL_LOCK=alert)
    if (S.target) { const st = stayOf(S.target.room); if (st) { S.target.participant = st.participant || S.target.participant; S.target.first = st.first || S.target.first; renderTarget(false); } }
    renderRack(); suggestCode();
  } catch (e) { /* connection strip shows it */ }
}
async function loadSessions() {
  try {
    const r = await api('/api/desk/sessions', undefined, { timeoutMs: 8000 });
    const list = Array.isArray(r) ? r : (r.sessions || []);
    list.sort((a, b) => String(b.started || b.ended || '').localeCompare(String(a.started || a.ended || '')));
    S.sessions = list;
    renderSessions();
  } catch (e) { /* retry on the next tick */ }
}
async function loadCatalog() {
  try { const c = await api('/api/catalog', undefined, { timeoutMs: 8000 }); if (c && c.minibar) S.catalog = Object.assign({}, CATALOG_FALLBACK, c); } catch (e) { /* fallback list from the contract */ }
  renderGrids();
}
async function loadClock() {
  try { const c = await api('/api/clock', undefined, { timeoutMs: 6000 }); S.now = c.now; $('#clock').textContent = weekday(c.now) + ' ' + hm(c.now); } catch (e) { /* keep the last */ }
}
let softT = null;
function softRefresh() { clearTimeout(softT); softT = setTimeout(loadStays, 400); }

async function boot() {
  setTab('minibar');
  renderTarget(false);
  renderGrids();
  replayBadge();
  watchConnection(api);
  await Promise.all([loadCatalog(), loadStays(), loadSessions(), loadClock()]);
  S.loadedOnce = true;
  suggestCode();
  F.first.focus();
  if (queue.length) showWaiting();
  const waiting = handoverBanner(api);
  stream({
    checkin: () => loadStays(),
    session_started: () => loadSessions(),
    decision: () => { loadSessions(); loadStays(); },
    key_issued: () => loadStays(),
    handover: (d) => waiting.add(d),
    call: () => waiting.refresh(),
  });
  setInterval(loadStays, 15000);
  setInterval(loadSessions, 12000);
  setInterval(loadClock, 30000);
}
boot();
