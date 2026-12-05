// /staff: morning report (Apertus), every lost-key try of the hotel night, mock outbox, counters + reset, demo clock.
// Staff see outcome, caps and right/wrong per topic, never the answers themselves (the API never sends them).
import { api, stream, replayBadge } from '/static/shared/api.js';
import { el, svg, clear, $, hm, weekday, isoDay, outcomeOf, capText, familyLabel, watchConnection, reducedMotion, handoverBanner } from '/static/shared/ops.js';

const RES = { right: '✓', wrong: '✗', dont_know: '?' };
const LABEL_TEXT = { genuine: 'Genuine', stranger: 'Stranger', watched: 'Watched', companion: 'Companion', told: 'Told' };
let R = null;
let clockNow = '';
const seen = new Set();
let firstRender = true;

function oddsText(bits) {
  const v = Math.pow(2, Math.abs(bits));
  const r = v >= 1000 ? (Math.round(v / 10) * 10).toLocaleString('en-US') : v >= 10 ? String(Math.round(v)) : (Math.round(v * 10) / 10).toFixed(1).replace(/\.0$/, '');
  return bits >= 0 ? r + '×' : '1/' + r;
}
function dayNum(d) { const [y, m, dd] = d.split('-').map(Number); return Date.UTC(y, m - 1, dd) / 86400000; }
// minutes since 12:00 on the hotel night's date
function nightMinutes(iso, night) {
  const m = /^(\d{4}-\d\d-\d\d)T(\d\d):(\d\d)/.exec(iso || '');
  if (!m || !night) return null;
  return (dayNum(m[1]) - dayNum(night)) * 1440 + Number(m[2]) * 60 + Number(m[3]) - 720;
}
function longDate(day) {
  if (!day) return '';
  const [y, mo, d] = day.split('-').map(Number);
  const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  return weekday(day + 'T12:00') + ' ' + d + ' ' + M[mo - 1] + ' ' + y;
}

// ---------- band ----------
function renderTimeline() {
  const box = $('#timeline');
  const w = Math.max(600, box.clientWidth || 1200);
  box.setAttribute('viewBox', '0 0 ' + w + ' 150');
  clear(box);
  const L = 24, Rr = 24, base = 112, W0 = 240, W1 = 1440; // 16:00 to 12:00 next day
  const x = (min) => L + ((Math.max(W0, Math.min(W1, min)) - W0) / (W1 - W0)) * (w - L - Rr);
  box.append(svg('rect', { class: 'tl-night', x: x(600), y: 6, width: x(1140) - x(600), height: base + 6, rx: 8 }));
  box.append(svg('text', { class: 'tl-nightlab', x: x(600) + 12, y: 28 }, 'Night, 22:00 to 07:00'));
  box.append(svg('line', { class: 'tl-axis', x1: x(0), x2: x(1440), y1: base, y2: base }));
  for (let h = 4; h <= 24; h += 2) {
    const xx = x(h * 60);
    box.append(svg('line', { class: 'tl-tick', x1: xx, x2: xx, y1: base, y2: base + 8 }));
    box.append(svg('text', { class: 'tl-hour', x: xx, y: base + 30, 'text-anchor': h === 4 ? 'start' : h === 24 ? 'end' : 'middle' }, String((12 + h) % 24).padStart(2, '0') + ':00'));
  }
  const nowMin = nightMinutes(clockNow, R && R.hotel_night);
  if (nowMin != null && nowMin >= W0 && nowMin <= W1) {
    box.append(svg('line', { class: 'tl-now', x1: x(nowMin), x2: x(nowMin), y1: 40, y2: base + 2 }));
    box.append(svg('text', { class: 'tl-nowlab', x: x(nowMin) + 8, y: 52 }, 'now ' + hm(clockNow)));
  }
  const list = ((R && R.sessions) || []).filter((s) => s.started).slice().sort((a, b) => String(a.started).localeCompare(String(b.started)));
  // tries close in time stack upwards, oldest on the axis (three dots, then "+N"); one room label per stack.
  // The table below lists every try, so a label that does not fit is left out rather than overlapped.
  const groups = [];
  for (const s of list) {
    const mm = nightMinutes(s.started, R.hotel_night);
    if (mm == null) continue;
    const xx = x(mm);
    const g = groups[groups.length - 1];
    if (g && xx - g.x < 22) g.items.push(s); else groups.push({ x: xx, items: [s] });
  }
  const lanes = [-1e9, -1e9, -1e9];
  for (const g of groups) {
    const shown = g.items.length > 4 ? g.items.slice(0, 3) : g.items;
    const extra = g.items.length - shown.length;
    const top = base - (shown.length - 1 + (extra ? 1 : 0)) * 22;
    const rooms = Array.from(new Set(g.items.map((s) => String(s.room || '?')))).join(' ');
    const half = (rooms.length * 10 + 12) / 2;
    const lane = lanes.findIndex((lx) => g.x - half - lx > 6);
    const ly = top - 22 - Math.max(0, lane) * 20;
    if (lane >= 0 && ly >= 16) {
      lanes[lane] = g.x + half;
      box.append(svg('line', { class: 'tl-stem', x1: g.x, x2: g.x, y1: ly + 4, y2: top - 10 }));
      box.append(svg('text', { class: 'tl-room', x: g.x, y: ly, 'text-anchor': 'middle' }, rooms));
    }
    shown.forEach((s, i) => {
      const tone = outcomeOf(s.outcome).tone;
      box.append(svg('circle', { class: 'tl-dot tl-' + tone + (!seen.has(s.sid) && !firstRender && !reducedMotion() ? ' tl-pop' : ''), cx: g.x, cy: base - i * 22, r: 10 },
        svg('title', null, hm(s.started) + ', room ' + (s.room || '?') + ': ' + outcomeOf(s.outcome).label)));
    });
    if (extra) box.append(svg('text', { class: 'tl-room', x: g.x, y: base - shown.length * 22 + 6, 'text-anchor': 'middle' }, '+' + extra));
  }
}
function renderStats() {
  const box = clear($('#stats'));
  const list = (R && R.sessions) || [];
  const done = list.filter((s) => s.outcome);
  const n = (o) => done.filter((s) => s.outcome === o).length;
  const tile = (label, value, sw, alert) => el('div', { class: 's-stat' + (alert ? ' is-alert' : '') },
    el('span', { class: 's-stat-lab' }, sw ? el('span', { class: 's-sw s-sw-' + sw }) : null, label),
    el('span', { class: 's-stat-val', text: String(value) }));
  box.append(
    tile('Tries tonight', list.length),
    tile('Key until checkout', n('FULL'), 'ok'),
    tile('Key until 07:00', n('LIMITED'), 'warn'),
    tile('Manager', n('HUMAN'), 'stop'),
    tile('Self-service', R && R.locked ? 'Paused' : 'On', null, R && R.locked));
}

// ---------- report + table ----------
// who wrote the report: the backend says apertus / code / "code (Apertus is writing the report)";
// in replay mode no model runs at all, whatever report_by says
let HEALTH = null;
function reportNote() {
  const by = String((R && R.report_by) || '');
  if (HEALTH && HEALTH.mode === 'replay') return 'Replay: written by fixed code from the session log, no model';
  if (by.indexOf('writing') >= 0) return 'Plain summary for now; Apertus is still writing the report';
  if (by.indexOf('apertus') === 0) return 'Written by Apertus from the session log, without any answers';
  return 'Plain summary from the session log, without any answers';
}
function renderReport() {
  $('#report-note').textContent = reportNote();
  const box = clear($('#report'));
  const text = (R && R.report_text) || '';
  if (!text.trim()) { box.append(el('p', { class: 's-empty', text: 'No report yet. It is written from tonight’s tries.' })); return; }
  // plain text from Apertus or code: blank lines split paragraphs, lines starting with "- " or "* " become a list
  let list = null, para = null;
  for (const raw of text.split('\n')) {
    const line = raw.trim();
    if (!line) { list = null; para = null; continue; }
    const m = /^[-*•]\s+(.*)$/.exec(line);
    if (m) {
      if (!list) { list = el('ul', { class: 's-report-list' }); box.append(list); }
      list.append(el('li', { text: m[1] })); para = null;
    } else {
      list = null;
      if (!para) { para = el('p'); box.append(para); } else para.append(el('br'));
      para.append(line);
    }
  }
}
function renderSessions() {
  const body = clear($('#sessions'));
  const list = ((R && R.sessions) || []).slice().sort((a, b) => String(b.started || '').localeCompare(String(a.started || '')));
  $('#n-sessions').textContent = list.length ? list.length + (list.length === 1 ? ' try' : ' tries') + ', newest first' : '';
  if (!list.length) { body.append(el('tr', null, el('td', { colspan: '7', class: 's-empty', text: 'No lost-key tries yet tonight.' }))); return; }
  for (const s of list) {
    const o = outcomeOf(s.outcome);
    const trace = el('div', { class: 's-trace' });
    for (const t of s.trace || []) trace.append(el('span', { text: familyLabel(t.family) + (t.remark ? ' (said not used)' : ' ' + (RES[t.result] || '')) }));
    if (!(s.trace || []).length) trace.append(el('span', { class: 'o-soft', text: '—' }));
    const caps = el('div', { class: 's-caps' });
    for (const c of s.caps || []) caps.append(el('span', { class: 's-cap', text: capText(c) }));
    // night call: the outcome stays HUMAN (what code decided); the key the manager released is shown beside it
    if (s.released) caps.append(el('span', { class: 's-cap', text: 'Manager released a key until ' + hm(s.released.until) }));
    const label = s.label ? (LABEL_TEXT[s.label] || s.label) + (s.participant ? ' · ' + s.participant : '') : '—';
    const score = typeof s.score_bits === 'number' ? s.score_bits : (s.trace || []).reduce((a, t) => a + (Number(t.delta_bits) || 0), 0);
    body.append(el('tr', { class: !seen.has(s.sid) && !firstRender && !reducedMotion() ? 'is-new' : '' },
      el('td', { class: 'o-num', text: hm(s.started) }),
      el('td', { class: 's-room', text: String(s.room || '?') }),
      el('td', null, el('span', { class: 's-out' }, el('span', { class: 's-sw s-sw-' + o.tone }), s.outcome ? o.label : (s.status === 'active' ? 'Still asking' : '—')), caps),
      el('td', { class: 'num', text: String(s.n_questions != null ? s.n_questions : (s.trace || []).length) }),
      el('td', { class: 'num', text: oddsText(score) }),
      el('td', null, trace),
      el('td', { text: label })));
  }
}

// ---------- side ----------
function renderOutbox() {
  const box = clear($('#outbox'));
  const list = ((R && R.outbox) || []).slice().sort((a, b) => String(b.ts || '').localeCompare(String(a.ts || '')));
  if (!list.length) { box.append(el('p', { class: 's-empty', text: SET.HEMY_FULL_KEY_NOTICE === 'off' ? 'No messages. A night key until 07:00 sends one to the booking e-mail.' : 'No messages. Every key Hemy issues sends one to the booking e-mail.' })); return; }
  for (const m of list) {
    box.append(el('div', { class: 's-mail' },
      el('div', { class: 's-mail-head' }, el('span', { text: 'To ' + (m.to_addr || m.to || '?') }), el('span', { class: 'o-soft o-num', text: hm(m.ts) + (m.room ? ' · room ' + m.room : '') })),
      el('p', { text: m.text || m.subject || '' })));
  }
}
function armed(btn, label, run) {
  // two taps: the first arms the button for 4 s, the second runs it
  btn.addEventListener('click', async () => {
    if (!btn.classList.contains('is-arm')) {
      btn.classList.add('is-arm'); const old = btn.textContent; btn.textContent = label;
      setTimeout(() => { btn.classList.remove('is-arm'); btn.textContent = old; }, 4000);
      return;
    }
    btn.disabled = true;
    try { await run(); } catch (e) { btn.textContent = 'Failed: ' + (e.message || 'server'); } finally { btn.disabled = false; load(); }
  });
}
function renderCounters() {
  const box = clear($('#counters'));
  const c = (R && R.counters) || {};
  let rooms = null;
  if (c.rooms && typeof c.rooms === 'object') rooms = c.rooms;
  else { const vals = Object.values(c); if (vals.length && vals.every((v) => v && typeof v === 'object')) rooms = c; }
  const facts = Object.entries(c).filter(([, v]) => typeof v === 'number' || typeof v === 'boolean');
  // night pass (HEMY_HOTEL_LOCK): alert = a pause of a few minutes, stop = until the reset, off = alerts only
  $('#lockstate').textContent = c.paused_until ? 'Paused until ' + hm(c.paused_until) + ' (no key meanwhile)' : R && R.locked ? 'Stopped after 3 failed tries, until the reset' : 'On for every room';
  // the backend's numbers in words (GLOBAL_FAILED_LOCK = 3 in hemy/config.py); other numbers stay as they come
  const parts = [];
  const pauses = c.lock_mode === 'off' ? 'staff are alerted' : c.lock_mode === 'alert' ? 'self-service pauses' : 'self-service stops';
  if (typeof c.failed_tonight === 'number') parts.push(R && R.locked ? c.failed_tonight + ' failed tries tonight' : c.failed_tonight + ' of 3 failed tries before ' + pauses);
  if (typeof c.sessions_tonight === 'number') parts.push(c.sessions_tonight + (c.sessions_tonight === 1 ? ' try' : ' tries') + ' tonight');
  if (c.reset_at) parts.push('reset at ' + hm(c.reset_at));
  const known = ['failed_tonight', 'sessions_tonight', 'locked', 'reset_at', 'lock_mode', 'paused_until', 'stopped'];
  for (const [k, v] of facts) if (known.indexOf(k) < 0) parts.push(k.replace(/_/g, ' ') + ': ' + v);
  if (parts.length) box.append(el('p', { class: 's-empty', text: parts.join(' · ') }));
  const entries = rooms ? Object.entries(rooms).sort((a, b) => (parseInt(a[0], 10) || 0) - (parseInt(b[0], 10) || 0)) : [];
  if (!entries.length) { box.append(el('p', { class: 's-empty', text: 'No room has used self-service tonight.' })); return; }
  const t = el('table', { class: 's-ctr' }, el('thead', null, el('tr', null, el('th', { text: 'Room' }), el('th', { text: 'Tries' }), el('th', { text: 'Failed' }), el('th'))));
  const tb = el('tbody');
  for (const [room, v] of entries) {
    const b = el('button', { class: 'o-btn', type: 'button', text: 'Reset' });
    armed(b, 'Sure?', () => api('/api/staff/reset', { room }));
    // Fixer (FIX.md): for the test with people, every attempt must be a first try: tries, questions and key.
    const f = el('button', { class: 'o-btn', type: 'button', text: 'Fresh try', title: 'Reset tries, asked questions and tonight\'s key of this room' });
    armed(f, 'Sure?', () => api('/api/staff/reset', { room, templates: true, key: true }));
    tb.append(el('tr', null, el('td', { text: room }), el('td', { text: String(v.sessions != null ? v.sessions : '—') }), el('td', { text: String(v.failed != null ? v.failed : '—') }), el('td', null, b, ' ', f)));
  }
  t.append(tb); box.append(t);
}
armed($('#resetall'), 'Tap again to reset every room', () => api('/api/staff/reset', { room: null }));

// ---------- alerts and settings (night pass) ----------
const ALERT_TEXT = {
  hotel_pause: (a) => a.failed + ' failed tries tonight: self-service paused for ' + a.minutes + ' min, until ' + hm(a.until),
  hotel_stop: (a) => a.failed + ' failed tries tonight: self-service stopped until the reset',
  failed_sessions: (a) => a.failed + ' failed tries tonight (self-service keeps going: HEMY_HOTEL_LOCK=off)',
  empty_starts: (a) => a.count + ' starts without any answer in ' + a.window_min + ' min' + (a.wait_s ? ': every new start waits ' + a.wait_s + ' s' : ''),
  room_limit: (a) => 'Room ' + a.room + ' has used both tries tonight: the next try goes to the manager',
};
function renderAlerts() {
  const box = clear($('#alerts'));
  const list = (R && R.alerts) || [];
  $('#n-alerts').textContent = list.length ? String(list.length) : '';
  if (!list.length) { box.append(el('p', { class: 's-empty', text: 'No alerts tonight.' })); return; }
  for (const a of list.slice(0, 12)) {
    const f = ALERT_TEXT[a.kind];
    box.append(el('p', { class: 's-empty' }, el('span', { class: 'o-num', text: hm(a.at || a.ts) + '  ' }), f ? f(a) : String(a.kind || 'alert')));
  }
}
let SET = {};
async function loadSettings() {
  try {
    const d = await api('/api/staff/settings', undefined, { timeoutMs: 8000 });
    SET = {};
    const box = clear($('#settings'));
    const changed = (d.settings || []).filter((s) => s.changed).length;
    $('#settings-note').textContent = changed ? changed + ' changed' : 'all default';
    const t = el('table', { class: 's-ctr' });
    const tb = el('tbody');
    for (const s of d.settings || []) {
      SET[s.name] = s.value;
      tb.append(el('tr', { title: s.meaning || '' }, el('td', { text: s.name.replace(/^HEMY_/, '') }), el('td', { class: 'o-num', text: (s.value === '' ? '(none)' : s.value) + (s.changed ? '  (default ' + (s.default === '' ? 'none' : s.default) + ')' : '') })));
    }
    t.append(tb); box.append(t);
    if ((d.not_read || []).length) box.append(el('p', { class: 's-empty', text: 'Set but not read by this build: ' + d.not_read.join(', ') }));
    if (R) renderOutbox();
  } catch (e) { clear($('#settings')).append(el('p', { class: 's-empty', text: 'Settings not available: ' + (e.message || 'server') })); }
}

// ---------- demo clock ----------
function minutesTo(hhmm) {
  const [h, m] = hhmm.split(':').map(Number);
  const now = new Date();
  const target = new Date(now.getFullYear(), now.getMonth(), now.getDate(), h, m, 0);
  // ceil: the hotel clock lands on the preset minute (23:30:xx), never a few seconds before it
  let diff = Math.ceil((target - now) / 60000);
  if (diff < -5) diff += 1440;
  return diff;
}
function renderPresets() {
  const box = clear($('#presets'));
  const items = [['Real time', ''], ['Evening 21:30', '21:30'], ['Night 23:30', '23:30'], ['Late 01:30', '01:30'], ['Morning 08:30', '08:30'], ['Checkout 10:30', '10:30']];
  // the offset is worked out at the tap, not when the buttons were drawn
  for (const [t, at] of items) box.append(el('button', { class: 'o-btn', type: 'button', text: t, onclick: () => setClock(at ? minutesTo(at) : 0) }));
}
async function setClock(mins) {
  try { const c = await api('/api/staff/clock', { offset_minutes: Math.round(mins) }); if (c && c.now) clockNow = c.now; await tickClock(); load(); }
  catch (e) { $('#offset').textContent = 'Not set: ' + (e.message || 'server'); }
}
$('#setclock').addEventListener('click', () => { const v = Number($('#mins').value); if (Number.isFinite(v)) setClock(v); });
async function tickClock() {
  try {
    const c = await api('/api/clock', undefined, { timeoutMs: 6000 });
    clockNow = c.now;
    const off = Math.round((Date.parse(c.now) - Date.now()) / 60000);
    $('#clock').textContent = 'Hotel clock ' + weekday(c.now) + ' ' + hm(c.now) + (c.night ? ', night' : '');
    $('#offset').textContent = Math.abs(off) <= 1 ? 'Real time' : 'Offset ' + (off > 0 ? '+' : '') + off + ' min';
    if (document.activeElement !== $('#mins')) $('#mins').value = Math.abs(off) <= 1 ? 0 : off;
  } catch (e) { /* keep */ }
}

// ---------- load ----------
async function load() {
  try {
    R = await api('/api/staff/report', undefined, { timeoutMs: 20000 });
    $('#night').textContent = 'Night of ' + longDate(R.hotel_night);
    renderTimeline(); renderStats(); renderReport(); renderSessions(); renderOutbox(); renderCounters(); renderAlerts();
    for (const s of R.sessions || []) seen.add(s.sid);
    firstRender = false;
  } catch (e) { if (!R) clear($('#report')).append(el('p', { class: 's-empty', text: 'Report not available yet: ' + (e.message || 'server not reachable') })); }
}
let soon = null;
function loadSoon() { clearTimeout(soon); soon = setTimeout(load, 600); }
addEventListener('resize', () => { if (R) renderTimeline(); });
replayBadge();
watchConnection(api, (h) => { const was = HEALTH && HEALTH.mode; HEALTH = h; if (R && was !== h.mode) renderReport(); });
renderPresets();
tickClock().then(load);
loadSettings();
const waiting = handoverBanner(api, { full: true });   // the night calls panel (docs/night/NIGHT-CALL.md)
stream({ decision: loadSoon, notice: loadSoon, session_started: loadSoon, alert: loadSoon, handover: (d) => waiting.add(d),
  call: (d) => { waiting.refresh(); if (d && d.state === 'key') loadSoon(); } });
setInterval(load, 15000);
setInterval(() => { tickClock(); renderPresets(); }, 30000);
