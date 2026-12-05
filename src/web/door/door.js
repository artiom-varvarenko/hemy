// /door/{room}: turns green when Hemy issues a key for this room (SSE key_issued, and a poll every 2 s), resets
// after 60 s. Opened before the key exists: it just waits. The key stays valid on the server; only this picture
// resets. This page has no staff token: the server sends it the room and open/locked only, the end time only for
// a night key (07:00), never the outcome or the departure day (docs/HARDENING.md).
import { api, stream, replayBadge } from '/static/shared/api.js';
import { $, params, whenText, mockDefaults, reducedMotion } from '/static/shared/ops.js';

const m = /\/door\/([A-Za-z0-9]+)\/?$/.exec(location.pathname);
const ROOM = (m ? m[1] : (params.get('room') || '')).trim();
mockDefaults({ scene: 'door', room: ROOM || '104' });

const door = $('#door');
const stateEl = $('#state');
const detail = $('#detail');
const SHOW_MS = 60000;
let lastKey = '';
let until = 0;
let tick = null;
let now = '';
let tapped = false;
addEventListener('pointerdown', () => { tapped = true; }, { once: true });

$('#room').textContent = ROOM ? 'Room ' + ROOM : 'No room';
document.title = (ROOM ? 'Room ' + ROOM : 'Door') + ' · Hotel Apertus Basel';
if (!ROOM) detail.textContent = 'Open this page as /door/214';

function swapState(text) {
  if (stateEl.textContent === text) return;
  stateEl.textContent = text;
  if (!reducedMotion()) { stateEl.classList.remove('is-swap'); void stateEl.offsetWidth; stateEl.classList.add('is-swap'); }
}
function lock() {
  clearInterval(tick); tick = null;
  door.dataset.state = 'locked';
  swapState('Locked');
  detail.textContent = 'Waiting for Hemy';
}
function open(validUntil, outcome) {
  door.dataset.state = 'open';
  swapState('Open');
  const until_ = validUntil ? 'Key valid until ' + whenText(validUntil, now) : 'Key valid until check-out';
  detail.textContent = until_;
  until = Date.now() + SHOW_MS;
  clearInterval(tick);
  tick = setInterval(() => {
    const left = Math.ceil((until - Date.now()) / 1000);
    if (left <= 0) { lock(); return; }
    detail.textContent = until_ + (left <= 15 ? '  ·  locks in ' + left + ' s' : '');
  }, 1000);
  chime(outcome);
  if (tapped && navigator.vibrate) { try { navigator.vibrate([60, 40, 90]); } catch (e) { /* no vibration */ } }
}

// a short two-tone chime like a real lock (Web Audio, generated here; off until tapped, browsers need a tap first)
let audio = null;
const soundBtn = $('#sound');
soundBtn.addEventListener('click', () => {
  const on = soundBtn.getAttribute('aria-pressed') !== 'true';
  soundBtn.setAttribute('aria-pressed', String(on));
  soundBtn.textContent = on ? 'Sound on' : 'Sound off';
  if (on && !audio) { try { audio = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { audio = null; } }
  if (audio && audio.state === 'suspended') audio.resume();
  if (on) chime('test');
});
function chime() {
  if (!audio || soundBtn.getAttribute('aria-pressed') !== 'true') return;
  const t0 = audio.currentTime + 0.02;
  [[1318.5, 0, 0.09], [1760, 0.13, 0.16]].forEach(([f, at, len]) => {
    const o = audio.createOscillator(); const g = audio.createGain();
    o.type = 'sine'; o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t0 + at);
    g.gain.exponentialRampToValueAtTime(0.18, t0 + at + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + at + len);
    o.connect(g).connect(audio.destination);
    o.start(t0 + at); o.stop(t0 + at + len + 0.02);
  });
}

function keyId(d) { return String(d.valid_until || 'checkout'); }
async function poll(first) {
  if (!ROOM) return;
  try {
    const d = await api('/api/door/' + encodeURIComponent(ROOM), undefined, { timeoutMs: 6000 });
    door.classList.remove('is-offline');
    if (d.state === 'open') {
      const id = keyId(d);
      if (id !== lastKey) { lastKey = id; open(d.valid_until, d.outcome); }
    } else if (door.dataset.state === 'open' && Date.now() > until) lock();
  } catch (e) { door.classList.add('is-offline'); if (door.dataset.state !== 'open') detail.textContent = 'Reconnecting…'; }
}
async function clock() { try { const c = await api('/api/clock', undefined, { timeoutMs: 6000 }); now = c.now; } catch (e) { /* keep */ } }

stream({
  key_issued: (d) => {
    if (String(d.room) !== ROOM) return;
    lastKey = keyId(d);
    open(d.valid_until, d.outcome);
  },
});
replayBadge();
clock().then(() => poll(true));
setInterval(poll, 2000);
setInterval(clock, 60000);
lock();
