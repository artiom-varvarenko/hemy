// /staff: "Stage settings". Which model answers (the laptop's Apertus 8B, or the event's API with the 8B or 70B and
// the laptop as fallback) and which voice speaks (local Piper voices or ElevenLabs). GET/POST /api/staff/demo; a tap
// switches the running server at once and the choice survives a restart. The lines under each row say what is true
// now: who answered the last call, which engine spoke the last line, and what leaves the building.
import { api } from '/static/shared/api.js';
import { el, clear, $ } from '/static/shared/ops.js';

const OUT = {
  'api-8b': 'Guests’ words go to the event’s API.',
  'api-70b': 'Guests’ words go to the event’s API.',
  elevenlabs: 'The lines Hemy speaks go to a cloud voice service.',
};
const ENGINE = { piper: 'the local voices', elevenlabs: 'the cloud voice' };
// 5 Dec 13:45 (the captain: no vendor name on any screen): the server's label and reasons name the vendor; the
// page shows "Cloud voice" and still says what leaves the building
const LABEL = { elevenlabs: 'Cloud voice' };
const plain = (s) => String(s || '').replace(/ElevenLabs/g, 'the cloud voice').replace(/^the cloud voice/, 'The cloud voice');
const JOB = {
  label: 'reading an answer', screen: 'checking an answer', choose: 'choosing a question', phrase: 'wording a question',
  say: 'a spoken line', info: 'Ask Hemy', report: 'the morning report', intent: 'reading the request', chat: 'a reply',
};
let S = null;
const flash = { llm: null, voice: null };   // { text, bad, until } after a tap

function ago(s) {
  s = Math.max(0, Number(s) || 0);
  return s < 5 ? 'just now' : s < 90 ? s + ' s ago' : s < 5400 ? Math.round(s / 60) + ' min ago' : Math.round(s / 3600) + ' h ago';
}
function ms(v) { v = Number(v) || 0; return v < 1000 ? v + ' ms' : (v / 1000).toFixed(1) + ' s'; }
function modelName(m) {
  const t = String(m || '');
  if (/70b/i.test(t)) return 'Apertus 70B';
  if (/8b/i.test(t) || /^apertus$/i.test(t)) return 'Apertus 8B';
  return t || 'the model';
}
function who(last) { return (last.llm === 'api' ? 'Event API · ' : 'Laptop · ') + modelName(last.model); }
function langs(list) { return (list || []).length ? list.map((x) => String(x).toUpperCase()).join(' ') : 'none'; }
function labelOf(kind, id) {
  const c = S && (S[kind].choices || []).find((x) => x.id === id);
  return c ? (LABEL[c.id] || c.label) : id;
}

function llmStatus() {
  const d = S.llm;
  const last = d.last;
  const ans = d.answering || {};
  const parts = [];
  if (!last) parts.push('No model call since the server started.');
  else if (last.llm === 'none') parts.push('Last call (' + (JOB[last.job] || last.job) + ', ' + ago(last.age_s) + '): no model answered; Hemy used its fixed rules.');
  else parts.push('Last call: ' + who(last) + ' answered in ' + ms(last.ms) + ' (' + (JOB[last.job] || last.job) + ', ' + ago(last.age_s) + ').');
  if (last && last.fallback && last.llm === 'local') parts.push('Fallback in use: the event’s API did not answer, the laptop did.');
  if (ans.api && ans.api.breaker_open) parts.push('The event’s API is paused for up to 30 s after an error; the laptop answers meanwhile.');
  if (ans.local && ans.local.breaker_open) parts.push('The laptop’s model is paused for up to 30 s after a timeout.');
  return parts.join(' ');
}
function voiceStatus() {
  const v = S.voice;
  const parts = [];
  if (!v.speaking) parts.push('This server’s robot screen does not speak (HEMY_SPEAK is off).');
  if (v.reachable === false) parts.push('The voice service is not reachable: Hemy cannot speak or listen now.');
  parts.push(v.last_engine ? 'Last line spoken by ' + ENGINE[v.last_engine] + ', ' + ago(v.last_age_s) + '.' : 'No line spoken since the server started.');
  if (v.fallback) parts.push('The cloud voice did not answer, so the local voice spoke instead.');
  const el11 = (v.choices || []).find((x) => x.id === 'elevenlabs');
  parts.push('Local voices speak ' + langs(v.langs && v.langs.local) + '. The cloud voice ' + (el11 && el11.available ? 'speaks ' + langs(v.langs && v.langs.elevenlabs) + '.' : 'is not ready.'));
  return parts.join(' ');
}

function renderRow(kind) {
  const box = clear($('#stage-' + kind));
  const d = S[kind];
  for (const c of d.choices || []) {
    const on = c.id === d.choice;
    const sub = !c.available ? (plain(c.why_not) || 'Not available.') : (OUT[c.id] || (on ? 'Chosen' : ''));
    const b = el('button', {
      class: 'o-btn s-stage-btn' + (c.available ? '' : ' is-off'), type: 'button',
      'aria-pressed': on ? 'true' : 'false', 'aria-disabled': c.available ? null : 'true',
      onclick: () => choose(kind, c),
    }, el('span', { class: 's-stage-name', text: (on ? '✓ ' : '') + (LABEL[c.id] || c.label) }), sub ? el('span', { class: 's-stage-sub', text: sub }) : null);
    box.append(b);
  }
  const st = $('#stage-' + kind + '-status');
  const f = flash[kind];
  clear(st).classList.toggle('is-err', !!(f && f.bad && f.until > Date.now()));
  if (f && f.until > Date.now()) st.append(el('strong', { text: f.text + ' ' }));
  st.append(kind === 'llm' ? llmStatus() : voiceStatus());
}
function render() {
  renderRow('llm'); renderRow('voice');
  $('#stage-note').textContent = 'Kept after a restart · staff only';
}

let busy = false;
async function choose(kind, c) {
  if (busy) return;
  if (!c.available) { flash[kind] = { text: 'Not available: ' + (plain(c.why_not) || 'no reason given') + '.', bad: true, until: Date.now() + 8000 }; render(); return; }
  if (S && S[kind].choice === c.id) { flash[kind] = { text: (LABEL[c.id] || c.label) + ' is already on.', bad: false, until: Date.now() + 4000 }; render(); return; }
  busy = true;
  const st = $('#stage-' + kind + '-status');
  clear(st).append(el('strong', { text: 'Switching to ' + (LABEL[c.id] || c.label) + '…' }));
  try {
    const body = {}; body[kind] = c.id;
    S = await api('/api/staff/demo', body, { timeoutMs: 8000 });
    const now = S[kind].choice === c.id;
    flash[kind] = now ? { text: '✓ Switched to ' + labelOf(kind, c.id) + '.', bad: false, until: Date.now() + 8000 }
      : { text: 'Not switched: the server kept ' + labelOf(kind, S[kind].choice) + '.', bad: true, until: Date.now() + 10000 };
  } catch (e) {
    flash[kind] = { text: 'Not switched: ' + (e.message || 'the server did not answer') + '.', bad: true, until: Date.now() + 10000 };
  } finally { busy = false; }
  if (S) render(); else clear(st).append(el('strong', { text: flash[kind].text }));
}

async function load() {
  if (busy || document.hidden) return;
  try { S = await api('/api/staff/demo', undefined, { timeoutMs: 6000 }); render(); }
  catch (e) { if (!S) $('#stage-note').textContent = 'Not available: ' + (e.message || 'server not reachable'); }
}
load();
setInterval(load, 4000);
document.addEventListener('visibilitychange', load);
