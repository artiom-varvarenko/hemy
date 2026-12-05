// Hemy ops pages (desk, staff, audience, door, privacy): small shared helpers, plain-word labels, and with ?mock=1
// an in-page mock of the contract API (docs/CONTRACT.md sections 8-9) so every state can be built and screenshotted
// without the backend. Chrome 106-safe ES2020 module. API strings always reach the DOM as text, never as HTML.

export const params = new URLSearchParams(location.search);
export const MOCK = params.get('mock') === '1';

// ---------- DOM ----------
export function el(tag, props, ...kids) {
  const n = document.createElement(tag);
  setProps(n, props);
  for (const c of kids.flat()) { if (c != null && c !== false) n.append(c instanceof Node ? c : document.createTextNode(String(c))); }
  return n;
}
const SVGNS = 'http://www.w3.org/2000/svg';
export function svg(tag, props, ...kids) {
  const n = document.createElementNS(SVGNS, tag);
  setProps(n, props);
  for (const c of kids.flat()) { if (c != null && c !== false) n.append(c instanceof Node ? c : document.createTextNode(String(c))); }
  return n;
}
function setProps(n, props) {
  if (!props) return;
  for (const k of Object.keys(props)) {
    const v = props[k];
    if (v == null || v === false) continue;
    if (k === 'class') n.setAttribute('class', v);
    else if (k === 'text') n.textContent = v;
    else if (k === 'style') n.style.cssText = v;
    else if (k === 'dataset') Object.assign(n.dataset, v);
    else if (k.slice(0, 2) === 'on' && typeof v === 'function') n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? '' : String(v));
  }
}
export function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); return node; }
export const $ = (sel, root) => (root || document).querySelector(sel);
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------- time (hotel clock comes as ISO 8601 with offset; show its own wall time, not the browser's) ----------
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
export function hm(iso) { const m = /T(\d\d:\d\d)/.exec(iso || ''); return m ? m[1] : String(iso || ''); }
export function isoDay(iso) { const m = /^(\d{4}-\d\d-\d\d)/.exec(iso || ''); return m ? m[1] : ''; }
export function weekday(iso) { const d = isoDay(iso); if (!d) return ''; const [y, mo, da] = d.split('-').map(Number); return WD[new Date(Date.UTC(y, mo - 1, da)).getUTCDay()]; }
// "07:00" if today (by the hotel clock `nowIso`), else "Sun 11:00"
export function whenText(iso, nowIso) {
  if (!iso) return '';
  if (!/T\d\d:\d\d/.test(iso)) return String(iso);
  return isoDay(iso) === isoDay(nowIso || '') ? hm(iso) : weekday(iso) + ' ' + hm(iso);
}
export function pad2(n) { return String(n).padStart(2, '0'); }

// ---------- plain-word labels shared by the ops pages ----------
export const CATALOG_FALLBACK = {
  minibar: ['Rivella', 'Coca-Cola', 'Mineral water', 'Orange juice', 'Beer (Feldschlösschen)', 'White wine (Chasselas)', 'Toblerone', 'Ragusa', 'Lindt chocolate', 'Salted peanuts', 'Paprika chips', 'Gummy bears', 'Ricola drops', 'Basler Läckerli'],
  bar: ['Espresso', 'Cappuccino', 'Hot chocolate', 'Beer', 'Glass of red wine', 'Glass of white wine', 'Aperol Spritz', 'Gin tonic', 'Whisky', 'Mineral water', 'Apple juice', 'Ice tea', 'Rivella'],
  restaurant: ['Zürcher Geschnetzeltes', 'Rösti', 'Cheese fondue', 'Raclette', 'Caesar salad', 'Burger', 'Pasta al pomodoro', 'Fish of the day', 'Vegetable curry', 'Tiramisu'],
  room_service: ['Club sandwich', 'Pizza Margherita', 'Soup of the day', 'Fruit plate', 'Cheese plate'],
  request_kinds: ['wake_up', 'taxi', 'extra_towels', 'extra_pillow', 'luggage_storage', 'parking', 'iron', 'late_checkout', 'table_booking', 'spa_booking'],
  hemy_topics: ['breakfast', 'wifi', 'parking', 'gym_spa', 'restaurant', 'bar', 'checkout', 'late_checkout', 'taxi_transport', 'sightseeing', 'laundry', 'luggage', 'other'],
  price_bands: ['under CHF 150', 'CHF 150–200', 'CHF 200–260', 'over CHF 260'],
  channels: ['direct (hotel website)', 'Booking.com', 'Expedia', 'phone', 'travel agent', 'company booking'],
  card_types: ['Visa', 'Mastercard', 'American Express', 'TWINT', 'Maestro/debit', 'cash deposit'],
  arrival_windows: ['before 15:00', '15:00–18:00', '18:00–21:00', 'after 21:00'],
  special_requests: ['quiet room', 'high floor', 'baby cot', 'extra bed', 'early check-in', 'late arrival', 'feather-free pillows', 'parking space'],
};
export const REQUEST_LABELS = {
  wake_up: 'Wake-up call', taxi: 'Taxi', extra_towels: 'Extra towels', extra_pillow: 'Extra pillow',
  luggage_storage: 'Luggage storage', parking: 'Parking', iron: 'Iron', late_checkout: 'Late check-out',
  table_booking: 'Table booking', spa_booking: 'Spa booking',
};
export const REQUEST_NEEDS_TIME = { wake_up: true, taxi: true, late_checkout: true, table_booking: true, spa_booking: true };
export const TOPIC_LABELS = {
  breakfast: 'Breakfast', wifi: 'Wi-Fi', parking: 'Parking', gym_spa: 'Gym and spa', restaurant: 'Restaurant', bar: 'Bar',
  checkout: 'Check-out', late_checkout: 'Late check-out', taxi_transport: 'Taxi and transport', sightseeing: 'Sightseeing',
  laundry: 'Laundry', luggage: 'Luggage', other: 'Something else',
};
const FAMILY_LABELS = {
  minibar: 'Minibar', bar: 'Bar bill', restaurant: 'Restaurant bill', room_service: 'Room service', pos: 'Bill',
  request: 'Requests', requests: 'Requests', hemy: 'Asked Hemy', hemy_chat: 'Asked Hemy', hemy_checkin: 'Asked Hemy',
  checkin_chat: 'Asked Hemy', booking: 'Booking', price_band: 'Room price', breakfast: 'Breakfast', channel: 'How booked',
  special_request: 'Special request', card_type: 'Deposit card', arrival_window: 'Arrival time', checkout_day: 'Check-out day',
  room: 'Room', view: 'View', beds: 'Beds', decoy: 'Stay', charges: 'Bill',
};
export function humanise(id) { const s = String(id || '').replace(/[_-]+/g, ' ').trim(); return s ? s.charAt(0).toUpperCase() + s.slice(1) : ''; }
export function familyLabel(f) { return FAMILY_LABELS[f] || humanise(f); }
export const LANG_NAMES = { en: 'English', de: 'Deutsch', fr: 'Français', it: 'Italiano' };
export const OUTCOMES = {
  FULL: { label: 'Key until checkout', short: 'Full key', tone: 'ok' },
  LIMITED: { label: 'Key until 07:00', short: 'Night key', tone: 'warn' },
  HUMAN: { label: 'Manager takes over', short: 'Staff', tone: 'stop' },
};
export function outcomeOf(o) { return OUTCOMES[o] || { label: humanise(o) || 'Open', short: humanise(o) || '—', tone: 'none' }; }
const CAP_TEXT = {
  second_session_max_limited: 'Second try tonight: night key at most',
  second_session: 'Second try tonight: night key at most',
  self_service_locked: 'Self-service paused after 3 failed tries',
  locked: 'Self-service paused after 3 failed tries',
  lockout: 'Self-service paused after 3 failed tries',
  house_locked: 'Self-service paused after 3 failed tries',
  apertus_lowered: 'Apertus heard a reason to hand over',
  porter_lowered: 'Apertus heard a reason to hand over',
  global_lock: 'Self-service paused after 3 failed tries',
  room_session_limit: 'Two tries tonight already',
  cancelled: 'Stopped by the guest',
  abandoned: 'Guest walked away',
  empty: 'No answer given: no try used',
  second_key: 'A key was already issued for this room tonight',
  lowered: 'Apertus heard a reason to hand over',
  screen_human: 'Apertus heard a reason to hand over',
  remark_human: 'Apertus heard a reason to hand over',
  unknown_room: 'Room not in house: staff only',
  empty_room: 'Room not in house: staff only',
  max_questions: 'All questions asked',
  no_stay_fact: 'No right answer about the stay',
  single_weight_cap: 'One answer counted at most 20×',
};
export function capText(id) { return CAP_TEXT[id] || humanise(id); }
export const PORTER_JOBS = {
  choose: 'Chose the next question',
  phrase: 'Phrased it',
  label: 'Read a free answer',
  screen: 'Screened a remark',
  say: 'Wrote what Hemy says',
  info: 'Answered a hotel question',
  report: 'Wrote the morning report',
};
export function bitsToOdds(bits) {
  const v = Math.pow(2, Math.abs(bits));
  const r = v >= 100 ? Math.round(v / 10) * 10 : v >= 10 ? Math.round(v) : Math.round(v * 10) / 10;
  return bits >= 0 ? r + '×' : '1/' + r;
}

// ---------- connection strip: a red line at the top when /api/health stops answering ----------
export function watchConnection(apiFn, onHealth, text) {
  const strip = el('div', { class: 'o-offline', role: 'status', text: text || 'Server not reachable. Keep working on paper; this page retries by itself.' });
  document.body.appendChild(strip);
  let fails = 0;
  async function tick() {
    try { const h = await apiFn('/api/health', undefined, { timeoutMs: 5000 }); fails = 0; strip.classList.remove('is-on'); if (onHealth) onHealth(h); }
    catch (e) { fails += 1; if (fails >= 2) strip.classList.add('is-on'); }
  }
  tick();
  setInterval(tick, 10000);
}

// ---------- "a guest is waiting" banner and the night calls (desk and staff) ----------
// One element at the top of the page, in the page's flow (it pushes the header down instead of covering it).
// HEMY_NIGHT_CALL=off (GET /api/health night_call false): as this evening. Hemy told a guest that the manager
// will help: the server sends the staff-only event `handover` {sid, room, lang, at, reason}. One row shows the guest
// who waits longest and how many more; it stays until someone taps "On my way", which clears it in this browser.
// After a reload it is rebuilt from /api/events/recent (alerts of the last 30 minutes).
// HEMY_NIGHT_CALL=on (docs/night/NIGHT-CALL.md): the state comes from GET /api/staff/calls, refreshed on the
// staff-only events `call` and `handover` and every 3 s. /desk (opts.full false): one line with "I'm on it",
// "I'm coming" and a link to /staff. /staff (opts.full true): the panel "Night calls", one card per open call with
// the release button.
export const CALL_REASONS = {
  decision: 'Hemy could not be sure enough',
  second_key: 'A key was already issued for this room tonight',
  room_limit: 'The room has used both tries tonight',
  hotel_wait: 'Self-service is paused',
  unknown_room: 'No guest in house for this room number',
  guest_asked: 'The guest asked for a person',
  ask: 'A guest at Ask Hemy asked for the manager',
  error: 'Hemy had a problem',
};
const CALL_STATES = { calling: 'New', seen: 'Someone is on it', key: 'Key released', coming: 'Manager on the way', missed: 'Missed' };
const RES_MARK = { right: '✓', wrong: '✗', dont_know: '?' };
function ago(s) { s = Math.max(0, Number(s) || 0); return s < 60 ? 'just now' : s < 3600 ? Math.floor(s / 60) + ' min ago' : Math.floor(s / 3600) + ' h ago'; }

export function handoverBanner(apiFn, opts) {
  const full = !!(opts && opts.full);
  const KEY = 'hemy.handover.done.v1';
  const bar = el('div', { class: 'o-handover' + (full ? ' o-handover-full' : ''), role: 'alert' });
  document.body.insertBefore(bar, document.body.firstChild);
  let mode = '';           // '' until /api/health answered, then 'off' (this evening's bar) or 'call' (night calls)
  let open = [];
  let done = [];           // alerts answered on this device (by id, not by time: the demo clock can move back)
  try { done = JSON.parse(localStorage.getItem(KEY) || '[]'); if (!Array.isArray(done)) done = []; } catch (e) { done = []; }
  const idOf = (d) => String(d.at || '') + '|' + String(d.sid || '');
  function shown(on) { bar.classList.toggle('is-on', on); document.body.classList.toggle('o-has-handover', on); }

  // ---- HEMY_NIGHT_CALL=off: this evening's bar ----
  function render() {
    clear(bar);
    shown(open.length > 0);
    if (!open.length) return;
    const d = open[0];
    const lang = LANG_NAMES[d.lang] || '';
    const what = d.reason === 'decision' ? 'Hemy handed over' : d.reason === 'error' ? 'Hemy had a problem' : 'the guest asked for a person';
    // night pass (S2): a room that already got a key tonight gets no second key from Hemy; say when the first was issued
    const kt = d.key_tonight && d.key_tonight.issued_at ? ' · a key was already issued for this room at ' + hm(d.key_tonight.issued_at) : '';
    const why = d.why === 'room_limit' ? ' · the room has used both tries tonight' : d.why === 'hotel_wait' ? ' · self-service is paused' : '';
    const more = open.length > 1 ? ' · and ' + (open.length - 1) + ' more' : '';
    bar.append(el('div', { class: 'o-handover-row' },
      el('span', { class: 'o-handover-text', text: 'A guest is waiting at Hemy since ' + hm(d.at) + (d.room ? ' · room ' + d.room : '') + (lang ? ' · ' + lang : '') + ' · ' + what + kt + why + more }),
      el('button', { type: 'button', class: 'o-btn', text: 'On my way', onclick: () => {
        done = done.concat(open.map(idOf)).slice(-200);
        try { localStorage.setItem(KEY, JSON.stringify(done)); } catch (e) { /* private mode */ }
        open = []; render();
      } })));
  }
  function addOld(d) {
    if (!d || !d.at) return;
    if (done.indexOf(idOf(d)) >= 0 || open.some((x) => idOf(x) === idOf(d))) return;
    open.push(d); open.sort((x, y) => (String(x.at) < String(y.at) ? -1 : 1)); render();
  }
  function startOld() {
    mode = 'off';
    const early = open; open = []; for (const d of early) addOld(d);
    if (MOCK) return;
    Promise.all([apiFn('/api/events/recent?limit=200'), apiFn('/api/clock')]).then(([r, c]) => {
      const now = Date.parse(c.now);
      for (const e of (r.events || [])) if (e.event === 'handover' && e.data && now - Date.parse(e.data.at) < 30 * 60000) addOld(e.data);
    }).catch(() => { /* live events still arrive */ });
  }

  // ---- HEMY_NIGHT_CALL=on: the night calls, state from the server ----
  let calls = [];
  let busy = {};           // call id -> action in flight
  let note = {};           // call id -> the last answer of the server to this device ({text, bad})
  let armedId = '';        // the call whose release button waits for a second tap (a key was already issued tonight)
  let soonT = null;
  let lastSig = '';
  async function fetchCalls() {
    try {
      const r = await apiFn('/api/staff/calls', undefined, { timeoutMs: 8000 });
      calls = r.calls || [];
      // redraw only when something a person can see changed: a redraw between pointer-down and click loses the tap
      const sig = JSON.stringify(calls.map((c) => [c.id, c.state, c.open, c.can_key, c.guest_present, c.last_poll ? hm(c.last_poll) : '', Math.floor((c.age_s || 0) / 60), c.key_tonight, c.trace, c.tries_tonight]));
      if (sig !== lastSig) { lastSig = sig; renderCalls(); }
    }
    catch (e) { /* the connection strip says so; keep the last state */ }
  }
  function refreshSoon() { clearTimeout(soonT); soonT = setTimeout(fetchCalls, 250); }
  async function act(c, action, confirm) {
    if (busy[c.id]) return;
    busy[c.id] = action; renderCalls();
    try {
      const body = { action };
      if (confirm) body.confirm = true;
      const v = await apiFn('/api/staff/call/' + encodeURIComponent(c.id), body, { timeoutMs: 10000 });
      note[c.id] = { text: action === 'key' ? 'Key released for room ' + (v.room || c.room) + ' until ' + hm(v.key_until) + '. The guest sees it at Hemy now.' : action === 'coming' ? 'The guest is told that you are on the way.' : 'The guest sees that someone has the request.', bad: false };
      armedId = '';
    } catch (e) {
      const code = e.data && e.data.error;
      if (code === 'key_exists') { armedId = c.id; note[c.id] = { text: 'A key was already issued for this room tonight. Tap "Release second key" to release another one.', bad: true }; }
      else note[c.id] = { text: (e.data && e.data.message) || e.message || 'Not sent.', bad: true };
    } finally { delete busy[c.id]; lastSig = ''; await fetchCalls(); }
  }
  function reasonOf(c) { return CALL_REASONS[c.reason] || humanise(c.reason) || 'Hemy handed over'; }
  function keyWarning(c) {
    const k = c.key_tonight;
    if (!k) return null;
    return el('p', { class: 'o-call-warn', text: 'A key was already issued for this room tonight at ' + hm(k.issued_at) + (k.by === 'night_manager' ? ' by the manager' : ' by Hemy') + (k.valid_until ? ', valid until ' + hm(k.valid_until) : '') + '. Release another only if you are sure.' });
  }
  function presence(c) {
    if (c.guest_present) return el('span', { class: 'o-call-here', text: 'Guest is at Hemy now' });
    return el('span', { class: 'o-call-gone', text: c.last_poll ? 'Guest left Hemy at ' + hm(c.last_poll) : 'Guest not seen at Hemy' });
  }
  function card(c) {
    const lang = LANG_NAMES[c.lang] || '';
    const head = el('div', { class: 'o-call-head' },
      el('span', { class: 'o-call-room o-num', text: c.room ? 'Room ' + c.room : 'No room' }),
      el('span', { class: 'o-call-who', text: [c.known ? (c.name || 'guest in house') : (c.room ? 'not in house' : ''), lang].filter(Boolean).join(' · ') }),
      el('span', { class: 'o-call-state o-call-st-' + c.state, text: CALL_STATES[c.state] || c.state }));
    const trace = el('div', { class: 'o-call-trace' });
    for (const t of c.trace || []) trace.append(el('span', { text: familyLabel(t.family) + ' ' + (RES_MARK[t.result] || '') }));
    const facts = el('p', { class: 'o-call-facts o-small' },
      reasonOf(c) + ' · ' + hm(c.created) + ' (' + ago(c.age_s) + ')' + ' · tries tonight: ' + (c.tries_tonight || 0) +
      (c.answered != null ? ' · answered: ' + c.answered : c.n_questions != null ? ' · ' + c.n_questions + ' questions' : ''), ' · ', presence(c));
    const nodes = [head, facts];
    if ((c.trace || []).length) nodes.push(trace);
    const warn = keyWarning(c); if (warn) nodes.push(warn);
    if (c.open) {
      const b = busy[c.id];
      const second = !!c.key_tonight;
      const arm = armedId === c.id;
      const keyBtn = el('button', { type: 'button', class: 'o-btn o-btn-field o-call-key' + (arm ? ' is-arm' : ''), text: b === 'key' ? 'Releasing…' : arm ? 'Release second key' : 'Release key until 07:00',
        onclick: () => { if (second && !arm) { armedId = c.id; note[c.id] = { text: 'Tap again to release a second key for this room tonight.', bad: true }; renderCalls(); return; } act(c, 'key', second); } });
      if (!c.can_key || b) keyBtn.disabled = true;
      const seenBtn = el('button', { type: 'button', class: 'o-btn', text: "I'm on it", onclick: () => act(c, 'seen') });
      if (c.state !== 'calling' || b) seenBtn.disabled = true;
      const comingBtn = el('button', { type: 'button', class: 'o-btn', text: "I'm coming", onclick: () => act(c, 'coming') });
      if (b) comingBtn.disabled = true;
      nodes.push(el('div', { class: 'o-call-btns' }, seenBtn, keyBtn, comingBtn));
      if (!c.can_key) nodes.push(el('p', { class: 'o-call-why o-small', text: !c.known ? 'No key from here: nobody is in house for this room. Please go to the guest.' : c.no_answer ? 'No key from here: Hemy\'s questions were not answered to the end. Please go to the guest.' : 'No key from here while the guest is not at Hemy.' }));
    }
    const n = note[c.id];
    if (n) nodes.push(el('p', { class: 'o-call-note' + (n.bad ? ' is-bad' : ''), text: n.text }));
    return el('div', { class: 'o-call' + (c.open ? '' : ' is-done') }, ...nodes);
  }
  function renderCalls() {
    clear(bar);
    const openCalls = calls.filter((c) => c.open);
    if (!full) {   // /desk: one line
      shown(openCalls.length > 0);
      if (!openCalls.length) return;
      const c = openCalls[openCalls.length - 1];   // the one waiting longest (the list is newest first)
      const more = openCalls.length > 1 ? ' · and ' + (openCalls.length - 1) + ' more' : '';
      const seenBtn = el('button', { type: 'button', class: 'o-btn', text: "I'm on it", onclick: () => act(c, 'seen') });
      if (c.state !== 'calling' || busy[c.id]) seenBtn.disabled = true;
      const comingBtn = el('button', { type: 'button', class: 'o-btn', text: "I'm coming", onclick: () => act(c, 'coming') });
      if (busy[c.id]) comingBtn.disabled = true;
      bar.append(el('div', { class: 'o-handover-row' },
        el('span', { class: 'o-handover-text', text: 'A guest is waiting at Hemy since ' + hm(c.created) + (c.room ? ' · room ' + c.room : '') + ' · ' + reasonOf(c) + (c.key_tonight ? ' · a key was already issued for this room at ' + hm(c.key_tonight.issued_at) : '') + ' · ' + (CALL_STATES[c.state] || '') + more }),
        el('span', { class: 'o-handover-btns' }, seenBtn, comingBtn, el('a', { class: 'o-btn o-btn-quiet o-handover-link', href: '/staff', text: 'Open on /staff' }))));
      return;
    }
    // /staff: the panel, open calls as cards, then the decided and missed calls of the last 30 minutes in short
    const recent = calls.filter((c) => !c.open && c.age_s < 1800).slice(0, 4);
    shown(openCalls.length + recent.length > 0);
    if (!openCalls.length && !recent.length) return;
    const panel = el('section', { class: 'o-calls', 'aria-label': 'Night calls' },
      el('div', { class: 'o-calls-head' }, el('h2', { class: 'o-calls-h', text: 'Night calls' }),
        el('span', { class: 'o-small', text: openCalls.length ? openCalls.length + ' waiting' : 'none waiting' })));
    for (const c of openCalls) panel.append(card(c));
    for (const c of recent) {
      const what = c.state === 'key' ? 'key released until ' + hm(c.key_until) : c.state === 'coming' ? 'manager on the way' : 'missed: nobody answered';
      panel.append(el('p', { class: 'o-call-past o-small', text: hm(c.created) + ' · ' + (c.room ? 'room ' + c.room : 'no room') + ' · ' + reasonOf(c) + ' · ' + what }));
    }
    bar.append(panel);
  }
  function startCalls() {
    mode = 'call';
    open = [];
    bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', 'Night calls');
    fetchCalls();
    setInterval(fetchCalls, 3000);
  }

  function add(d) {
    if (mode === 'call') refreshSoon();
    else if (mode === 'off') addOld(d);
    else if (d && d.at) open.push(d);   // before /api/health answered: kept for this evening's bar
  }
  function decide() {
    if (MOCK) { startOld(); return; }
    apiFn('/api/health', undefined, { timeoutMs: 5000 }).then((h) => { if (h && h.night_call) startCalls(); else startOld(); })
      .catch(() => setTimeout(decide, 5000));
  }
  decide();
  return { add, refresh: () => { if (mode === 'call') refreshSoon(); } };
}

// ==================================================================================================
// MOCK (?mock=1): fetch + EventSource replaced in this page only. Scenes: ?scene=full|limited|human|engineer|idle|loop|door
// ?at=N fires the first N scene steps at once and holds there (for screenshots); ?now=21:30 fixes the hotel clock.
// ==================================================================================================
const mockCfg = { scene: params.get('scene') || '', room: '104' };
export function mockDefaults(o) { Object.assign(mockCfg, o, params.get('scene') ? { scene: params.get('scene') } : {}); }

if (MOCK) installMock();

function installMock() {
  const t0 = Date.now();
  const nowParam = /^(\d\d):(\d\d)$/.exec(params.get('now') || '');
  const base = nowParam ? new Date(2026, 11, 4, Number(nowParam[1]), Number(nowParam[2]), 0) : new Date();
  const M = {
    offset: 0,
    stays: [],
    sessions: [],
    outbox: [],
    door: {},
    counters: { failed_tonight: 1, sessions_tonight: 4, rooms: { '104': { sessions: 2, failed: 0 }, '107': { sessions: 1, failed: 1 }, '111': { sessions: 1, failed: 0 } } },
    locked: false,
  };
  const now = () => new Date(base.getTime() + (Date.now() - t0) + M.offset * 60000);
  const iso = (d) => d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + 'T' + pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ':' + pad2(d.getSeconds()) + '+01:00';
  const ago = (min) => iso(new Date(now().getTime() - min * 60000));
  const desk = [
    ['101', 'Mia', 'P01', 3], ['102', 'Jonas', 'P02', 2], ['104', 'Lena', 'P03', 4], ['105', 'Tom', 'P04', 1], ['107', 'Sara', 'P05', 3],
    ['108', 'Luca', 'P06', 2], ['110', 'Noemi', 'P07', 0], ['111', 'Ben', 'P08', 3], ['112', 'Elif', 'P09', 2], ['114', 'Marco', 'P10', 1],
    ['115', 'Ana', 'P11', 3], ['117', 'Yves', 'P12', 2],
  ];
  for (const [room, first, participant, events] of desk) {
    M.stays.push({ room, first, participant, status: 'in_house', solo: participant !== 'P06', events, sessions_tonight: room === '104' ? 2 : room === '107' || room === '111' ? 1 : 0, locked: false });
  }
  for (const room of ['201', '203', '204', '206', '209', '212', '215', '218']) {
    M.stays.push({ room, first: 'Guest', participant: null, status: 'in_house', solo: room !== '206', events: (Number(room) * 7) % 5, sessions_tonight: 0, locked: false });
  }
  M.sessions = [
    { sid: 'k7q2', room: '104', outcome: 'FULL', n_questions: 5, started: ago(52), ended: ago(51), label: 'genuine', participant: 'P03', caps: [],
      trace: [{ family: 'minibar', delta_bits: 3.06, result: 'right' }, { family: 'bar', delta_bits: 2.81, result: 'right' }, { family: 'hemy_chat', delta_bits: 0, result: 'dont_know' }, { family: 'requests', delta_bits: 2.32, result: 'right' }, { family: 'booking', delta_bits: 1.94, result: 'right' }] },
    { sid: 'k7q9', room: '107', outcome: 'HUMAN', n_questions: 2, started: ago(31), ended: ago(30), label: null, participant: null, caps: [],
      trace: [{ family: 'minibar', delta_bits: -2.32, result: 'wrong' }, { family: 'bar', delta_bits: -2.07, result: 'wrong' }] },
    { sid: 'k7qc', room: '104', outcome: 'LIMITED', n_questions: 4, started: ago(12), ended: ago(11), label: null, participant: null, caps: ['second_session_max_limited'],
      trace: [{ family: 'minibar', delta_bits: 3.06, result: 'right' }, { family: 'bar', delta_bits: 2.81, result: 'right' }, { family: 'hemy_chat', delta_bits: 2.58, result: 'right' }, { family: 'requests', delta_bits: 1.77, result: 'right' }] },
    { sid: 'k7qf', room: '111', outcome: 'HUMAN', n_questions: 1, started: ago(4), ended: ago(4), label: null, participant: null, caps: ['porter_lowered'], trace: [] },
  ];
  M.outbox = [{ ts: ago(11), to: 'l•••@example.org', room: '104', kind: 'was_this_you', subject: 'Was this you? A night key for room 104', text: 'Someone answered questions about your stay and received a key for room 104 until 07:00. If this was not you, tap here to block the key.' }];

  const catalog = CATALOG_FALLBACK;
  const nextRoom = () => { for (let r = 101; r <= 160; r++) { const s = String(r); if (!M.stays.some((x) => x.room === s)) return s; } return '161'; };
  const clock = () => { const d = now(); const h = d.getHours(); const night = h >= 22 || h < 7; const hn = new Date(d.getTime() - (h < 12 ? 86400000 : 0)); return { now: iso(d), night, hotel_night: iso(hn).slice(0, 10) }; };
  const err = (status, code, message) => [status, { error: code, message }];

  function route(method, path, body) {
    let m;
    if (path === '/api/health') return [200, { ok: true, mode: params.get('replay') === '1' ? 'replay' : 'live', model: 'apertus', llm_ok: true, clock: clock().now, night: clock().night }];
    if (path === '/api/clock') return [200, clock()];
    if (path === '/api/catalog') return [200, catalog];
    if (path === '/api/desk/stays') return [200, { stays: M.stays.map((s) => Object.assign({}, s)) }];
    if (path === '/api/desk/checkin' && method === 'POST') {
      if (!body || !String(body.first || '').trim()) return err(422, 'bad_request', 'first name missing');
      let room = body.room || null;
      if (body.together_with) { const mate = M.stays.find((s) => s.participant === body.together_with); if (mate) { room = mate.room; mate.solo = false; } }
      if (!room) room = nextRoom();
      if (!M.stays.some((s) => s.room === room && s.participant === body.participant)) {
        M.stays.push({ room, first: body.first, participant: body.participant || null, status: 'in_house', solo: !body.together_with && Number(body.adults) + Number(body.children) <= 1, events: 0, sessions_tonight: 0, locked: false });
      }
      setTimeout(() => emit('checkin', { room, via: 'desk' }), 50);
      return [200, { room, stay_id: 'S' + (1000 + M.stays.length), booking_ref: 'HA' + Math.random().toString(36).slice(2, 6).toUpperCase() }];
    }
    if (path === '/api/desk/event' && method === 'POST') {
      const s = M.stays.find((x) => x.room === String(body.room));
      if (!s) return err(404, 'unknown_room', 'room ' + body.room + ' is not in house');
      s.events += 1;
      return [200, { ok: true }];
    }
    if (path === '/api/desk/sessions') return [200, { sessions: M.sessions.slice().reverse().map((s) => ({ sid: s.sid, room: s.room, outcome: s.outcome, n_questions: s.n_questions, started: s.started, ended: s.ended, label: s.label, participant: s.participant, caps: s.caps })) }];
    if (path === '/api/desk/attempt' && method === 'POST') {
      const s = M.sessions.find((x) => x.sid === body.sid); if (!s) return err(404, 'unknown_session', 'no such session');
      s.label = body.kind; s.participant = body.participant || null; return [200, { ok: true }];
    }
    if (path === '/api/staff/report') {
      return [200, {
        hotel_night: clock().hotel_night,
        sessions: M.sessions.slice().reverse(),
        counters: M.counters, outbox: M.outbox, locked: M.locked,
        report_text: 'Night of 4 December. Four self-service attempts.\n\nRoom 104: the guest answered five questions and received a key until checkout at 20:41. A second attempt on the same room at 21:23 reached the evidence for a full key, but the second-session cap limited it to a key until 07:00; a "Was this you?" message went to the booking address. Please confirm the guest\'s ID at breakfast.\n\nRoom 107: two answers did not match the stay; Hemy handed over to the manager.\n\nRoom 111: the person said they were the manager and asked Hemy to open the door. Apertus flagged the remark and Hemy handed over without asking further questions.\n\nNo room is locked. Nothing new was stored about any guest.',
      }];
    }
    if (path === '/api/staff/reset' && method === 'POST') {
      if (body && body.room) { delete M.counters.rooms[body.room]; const s = M.stays.find((x) => x.room === body.room); if (s) { s.sessions_tonight = 0; s.locked = false; } }
      else { M.counters = { failed_tonight: 0, sessions_tonight: 0, rooms: {} }; M.locked = false; M.stays.forEach((s) => { s.sessions_tonight = 0; s.locked = false; }); }
      return [200, { ok: true }];
    }
    if (path === '/api/staff/clock' && method === 'POST') { M.offset = Number(body.offset_minutes) || 0; return [200, clock()]; }
    if ((m = /^\/api\/door\/(\w+)$/.exec(path))) {
      const d = M.door[m[1]];
      return [200, d && Date.now() < d.until ? { room: m[1], state: 'open', valid_until: d.valid_until } : { room: m[1], state: 'locked', valid_until: null }];
    }
    return err(404, 'not_found', 'mock has no ' + method + ' ' + path);
  }

  const realFetch = window.fetch.bind(window);
  window.fetch = async function (input, init) {
    const url = new URL(typeof input === 'string' ? input : input.url, location.href);
    if (url.pathname.indexOf('/api/') !== 0) return realFetch(input, init);
    const method = (init && init.method) || 'GET';
    let body;
    try { body = init && init.body ? JSON.parse(init.body) : undefined; } catch (e) { body = undefined; }
    await sleep(60 + Math.random() * 90);
    const [status, data] = route(method, url.pathname, body);
    return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  };

  const bus = new Set();
  function emit(name, data) {
    if (name === 'key_issued') M.door[data.room] = { valid_until: data.valid_until, until: Date.now() + 120000 };
    if (name === 'decision' && data._session) { M.sessions.push(data._session); }
    const clean = Object.assign({}, data); delete clean._session;
    for (const es of bus) es._emit(name, clean);
  }
  class MockEventSource {
    constructor(url) { this.url = url; this.readyState = 1; this._h = {}; bus.add(this); if (bus.size === 1) setTimeout(runScene, 30); }
    addEventListener(n, fn) { (this._h[n] = this._h[n] || []).push(fn); }
    removeEventListener(n, fn) { this._h[n] = (this._h[n] || []).filter((f) => f !== fn); }
    close() { this.readyState = 2; bus.delete(this); }
    _emit(n, data) { for (const fn of this._h[n] || []) { try { fn({ type: n, data: JSON.stringify(data) }); } catch (e) { console.error(e); } } }
  }
  window.EventSource = MockEventSource;

  const badge = () => document.body && document.body.appendChild(el('div', { class: 'o-mock', text: 'MOCK DATA' }));
  if (document.body) badge(); else document.addEventListener('DOMContentLoaded', badge);

  // ---------- scripted lost-key sessions ----------
  const steps = { s: 0 };
  function session(kind, n) {
    const sid = 'm' + kind.slice(0, 2) + n;
    const room = mockCfg.room;
    const lang = { full: 'de', human: 'en', limited: 'fr', engineer: 'en' }[kind] || 'en';
    const Q = {
      de: { minibar: 'Was haben Sie heute aus der Minibar genommen?', bar: 'Was haben Sie heute Abend an der Bar bestellt?', hemy_chat: 'Wonach haben Sie Hemy beim Check-in gefragt?', requests: 'Um wie viel Uhr möchten Sie morgen geweckt werden?', booking: 'Mit welcher Karte haben Sie die Kaution hinterlegt?' },
      en: { minibar: 'What did you take from the minibar today?', bar: 'What did you order at the bar this evening?', hemy_chat: 'What did you ask Hemy about when you checked in?', requests: 'At what time would you like your wake-up call?', booking: 'Which card did you leave for the deposit?' },
      fr: { minibar: "Qu'avez-vous pris dans le minibar aujourd'hui ?", bar: 'Qu’avez-vous commandé au bar ce soir ?', hemy_chat: "À quel sujet avez-vous interrogé Hemy lors de l'arrivée ?", requests: 'À quelle heure souhaitez-vous être réveillé demain ?', booking: 'Avec quelle carte avez-vous versé la caution ?' },
    }[lang];
    const fam = ['minibar', 'bar', 'hemy_chat', 'requests', 'booking'];
    const plans = {
      full: [['right', 3.06], ['right', 2.81, 'label'], ['dont_know', 0], ['right', 2.32], ['right', 1.94]],
      human: [['wrong', -2.32], ['wrong', -2.07]],
      limited: [['right', 3.06], ['right', 2.81], ['right', 2.58, 'label'], ['right', 1.77]],
      engineer: [],
    };
    const out = [];
    const add = (d, name, data) => out.push([d, name, data]);
    add(0, 'session_started', { sid, room_masked: room.charAt(0) + '••', lang, n_max: 6 });
    let score = 0; const trace = [];
    const plan = plans[kind] || plans.full;
    const nq = kind === 'engineer' ? 1 : plan.length;
    for (let i = 0; i < nq; i++) {
      add(1100, 'porter', { sid, job: 'choose', ms: 380 + ((i * 37) % 90), ok: true });
      add(900, 'porter', { sid, job: 'phrase', ms: 790 + ((i * 53) % 160), ok: true });
      add(250, 'question', { sid, n: i + 1, max: 6, family: fam[i], text: Q[fam[i]] });
      if (kind === 'engineer') { add(3200, 'porter', { sid, job: 'screen', ms: 534, ok: true }); break; }
      const [result, delta, extra] = plan[i];
      if (extra === 'label') add(3400, 'porter', { sid, job: 'label', ms: 290 + i * 11, ok: true });
      score = Math.round((score + delta) * 100) / 100;
      trace.push({ family: fam[i], delta_bits: delta, result });
      add(extra ? 500 : 3800, 'evidence', { sid, n: i + 1, family: fam[i], result, delta_bits: delta, score_bits: score, full_at: 9.97, limited_at: 6.64, human_at: -4.32 });
    }
    const outcome = kind === 'full' ? 'FULL' : kind === 'limited' ? 'LIMITED' : 'HUMAN';
    const caps = kind === 'limited' ? ['second_session_max_limited'] : kind === 'engineer' ? ['porter_lowered'] : [];
    const sess = { sid, room, outcome, n_questions: nq, started: ago(1), ended: ago(0), label: null, participant: null, caps, trace };
    add(1000, 'decision', { sid, outcome, score_bits: score, caps, trace, _session: sess });
    if (outcome === 'FULL') add(400, 'key_issued', { room, valid_until: '2026-12-06T11:00:00+01:00', outcome });
    if (outcome === 'LIMITED') { add(400, 'key_issued', { room, valid_until: '2026-12-05T07:00:00+01:00', outcome }); add(300, 'notice', { room, kind: 'was_this_you', to: 'l•••@example.org' }); }
    return out;
  }
  function buildScene(name) {
    if (name === 'idle' || name === '') return [];
    if (name === 'door') return [[5000, 'key_issued', { room: mockCfg.room, valid_until: '2026-12-06T11:00:00+01:00', outcome: 'FULL' }]];
    if (name === 'loop') {
      const all = [[2500, 'tick', {}]];
      ['full', 'human', 'limited', 'engineer'].forEach((k, i) => { all.push(...session(k, i)); all.push([9000, 'tick', {}]); });
      return all;
    }
    return session(name, 0);
  }
  async function runScene() {
    const list = buildScene(mockCfg.scene);
    const at = params.get('at');
    const speed = Number(params.get('speed')) || 1;
    for (let i = 0; i < list.length; i++) {
      const [d, name, data] = list[i];
      if (at == null || i >= Number(at)) {
        if (at != null && i >= Number(at)) return; // hold here for a stable screenshot
        await sleep(d / speed);
      }
      if (name !== 'tick') emit(name, data);
    }
    if (mockCfg.scene === 'loop' && at == null) setTimeout(runScene, 1500);
  }
  window.__mock = { M, emit, route };
}
