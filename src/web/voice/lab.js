// Language lab: the demo of Hemy's voice pipeline (docs/voice/VOICE.md 6.3). Voice role.
// Plain ES module, Chrome/WebView 106-safe, no dependencies. API text is set with textContent only.
//
// Flow of a turn: tap (or hold) the microphone -> voice.js records one turn and posts it to /api/voice/listen ->
// the result shows the language Hemy heard (its own name, certainty, speech length, the gates, the runners-up),
// the decision (switched / kept / asked / locked) and the transcript -> /api/voice/reply gets Hemy's answer in the
// reply language (Apertus through the porter) -> /api/voice/tts speaks it. The bar at the top shows the language
// Hemy answers in (the sticky state) and changes it with one tap.
import { createVoice } from '/static/shared/voice.js';
import { mountCharacter } from '/static/shared/character.js';
import { replayBadge } from '/static/shared/api.js';
import { LANGS, NAMES, TRY, t, autonym } from './lab-strings.js';

const P = new URLSearchParams(location.search);
const DEBUG = P.has('debug');
// ?base= must be a same-origin path ('/api/voice', '/api/voice-off'): one leading slash, never '//host' or a scheme,
// so a crafted link cannot send a guest's audio to another host (adversarial review, 5 Dec 01:30).
const SAFE_BASE = /^\/(?!\/)[A-Za-z0-9_\/-]*$/;
const BASE = SAFE_BASE.test(P.get('base') || '') ? P.get('base') : '/api/voice';
const REDUCED = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const ASK_MS = 8000;          // VOICE.md 4.4: after 8 s without a tap, buttons[0]
const HOLD_MS = 350;          // pressed longer than this: push-to-talk
const BARS = 48;              // the corona around the ring
const GREETINGS = ['Grüezi', 'Hello', 'Bonjour', 'Buongiorno', 'Hola', 'Merhaba', 'Olá', 'Hallo'];
const $ = (id) => document.getElementById(id);
const night = P.get('time') === 'night';
if (night) document.documentElement.dataset.time = 'night';

// ------------------------------------------------------------------------------------------------ the unit (DECISION 5)
function setUnit() {
  const r = document.documentElement.style;
  r.setProperty('--u', Math.min(innerWidth / 100, innerHeight * 1.6 / 100).toFixed(2) + 'px');
  r.setProperty('--h', innerHeight + 'px');
}
setUnit();
const unitPx = () => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')) || 12.8;

// ------------------------------------------------------------------------------------------------ state
const st = {
  lang: null,          // the language Hemy answers in (sticky), null until chosen
  source: null,        // null | 'voice' | 'tap' | 'explicit' | 'auto'
  ui: LANGS.indexOf(P.get('lang')) >= 0 ? P.get('lang') : 'en',   // screen language before a choice
  page: 'idle',        // the page's own phase: idle | answering | ask
  last: null,          // the last /listen result
  text: '',            // the last transcript, in memory only, to answer again in a tapped language
  reply: null,         // {text, lang, source, ms}
  history: [],
  rule: { min_speech_act_s: 2.0, p_act: 0.7, p_strong: 0.9, slavic_min_s: 3.0 },
  engine: null,
  offline: false,
  unsupported: false,
  ask: null,           // {buttons, timer, anim}
  seq: 0,              // bumps on every new turn or choice: late answers of an older one are dropped
  pressed: false, ptt: false, holdTimer: 0, stopOnUp: false,
  flash: null,         // {status, hint} shown until the next phase change
  levels: new Array(BARS / 2 + 1).fill(0),
  greet: 0,
  speakNote: '',
};
const L = () => st.lang || st.ui;
const T = (key, slots, lang) => t(key, lang || L(), slots);

const voice = createVoice({
  base: BASE,
  uiLang: () => st.lang || st.ui,
  uiSource: () => (st.source === 'tap' ? 'tap' : st.source === 'auto' ? 'auto' : 'default'),
  maxMs: 10000,
  silenceMs: 800,
});
window.__lab = { st, voice };   // for the Playwright checks (tests only read it)

let hemy = null;
function hemySet(s) { if (hemy) hemy.setState(s); }
function hemyPlay(s) { if (hemy) return hemy.play(s); return Promise.resolve(); }

// ------------------------------------------------------------------------------------------------ the corona and the ring
const corona = $('corona');
const ring = $('ring');
const bars = [];
for (let i = 0; i < BARS; i++) { const b = document.createElement('i'); corona.appendChild(b); bars.push(b); }
function drawCorona() {
  const u = unitPx();
  const r0 = 8.4 * u;      // the inner end of each bar: just outside the ring
  for (let i = 0; i < BARS; i++) {
    const k = Math.min(i, BARS - i);                    // mirrored: the newest level at the top
    const v = st.levels[k] || 0;
    const s = 0.14 + 0.86 * v;
    bars[i].style.transform = 'rotate(' + (i * 360 / BARS) + 'deg) translateY(' + (-r0).toFixed(1) + 'px) scaleY(' + s.toFixed(3) + ')';
  }
}
function resetLevels() { st.levels.fill(0); drawCorona(); ring.style.transform = ''; }

// ------------------------------------------------------------------------------------------------ phase and status
function phase() {
  const vs = voice.state;
  if (vs === 'listening') return 'listening';
  if (vs === 'opening') return 'opening';
  if (vs === 'sending') return 'sending';
  if (vs === 'speaking') return 'speaking';
  return st.page;
}
function syncPhase() {
  const ph = phase();
  document.body.dataset.phase = ph;
  document.body.dataset.mic = (st.offline || st.unsupported) ? 'off' : 'on';
  let status = '';
  let hint = '';
  if (st.unsupported) { status = T('eInsecure'); hint = T('eInsecureHow'); }
  else if (st.offline) { status = T('eOffline'); }
  else if (ph === 'listening') { status = T('listening'); hint = st.ptt ? T('holdHint') : T('listenHint'); }
  else if (ph === 'opening' || ph === 'sending' || ph === 'answering') { status = T('moment'); }
  else if (ph === 'speaking') { status = T('speaking'); hint = T('speakHint'); }
  else { status = T('tap'); hint = T('tapHint'); }
  if (st.flash && (ph === 'idle' || ph === 'ask')) { status = st.flash.status; hint = st.flash.hint || ''; }
  $('status').textContent = status;
  $('hint').textContent = hint;
  $('mic').setAttribute('aria-label', status);
}
function flash(status, hint) { st.flash = { status, hint }; syncPhase(); }

// ------------------------------------------------------------------------------------------------ fixed strings
function renderStatic() {
  const l = L();
  document.documentElement.lang = l;
  $('labName').textContent = T('title');
  $('privacy').textContent = T('privacy');
  $('newGuest').textContent = T('newGuest');
  $('saidLabel').textContent = T('youSaid');
  $('introRule').textContent = T('introRule', { s: st.rule.min_speech_act_s.toFixed(1), p: Math.round(st.rule.p_act * 100) });
  $('introLangs').textContent = T('introLangs');
  $('tryLabel').textContent = T('trySay');
  $('history').setAttribute('aria-label', T('turns'));
  if (st.last && !document.body.classList.contains('fresh')) relabelHeard(st.last);
  renderHistory();
  fitTry();
  if (st.engine === 'fake') { $('engineBadge').hidden = false; $('engineBadge').textContent = T('testEngine'); }
  renderLangbar();
  syncPhase();
}

// The reply language: four buttons, the chosen one filled, with how it was chosen under its name.
function renderLangbar() {
  const bar = $('langbar');
  bar.textContent = '';
  bar.setAttribute('aria-label', T('answersIn'));
  bar.classList.toggle('attn', !!(st.ask && st.ask.four));
  LANGS.forEach((l) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'lb' + (st.lang === l ? ' on' : '');
    b.dataset.lang = l;
    const nm = document.createElement('span');
    nm.className = 'nm';
    nm.textContent = NAMES[l];
    b.appendChild(nm);
    if (st.lang === l) {
      const src = document.createElement('span');
      src.className = 'src';
      const locked = st.source === 'tap' || st.source === 'explicit';
      if (locked) src.appendChild(icon('p-lock'));
      const tx = document.createElement('span');
      tx.textContent = sourceWord(st.source);
      src.appendChild(tx);
      b.appendChild(src);
      b.setAttribute('aria-pressed', 'true');
    } else b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', () => choose(l, 'tap'));
    bar.appendChild(b);
  });
}
const SRC_WORDS = {
  voice: ['by voice', 'per Stimme', 'à la voix', 'dalla voce'],
  tap: ['your choice', 'Ihre Wahl', 'votre choix', 'Sua scelta'],
  explicit: ['on request', 'auf Wunsch', 'sur demande', 'su richiesta'],
  auto: ['after a pause', 'nach Pause', 'après une pause', 'dopo una pausa'],
};
function sourceWord(src) { const row = SRC_WORDS[src] || SRC_WORDS.voice; return row[LANGS.indexOf(L())] || row[0]; }
function icon(id) {
  const NS = 'http://www.w3.org/2000/svg';
  const s = document.createElementNS(NS, 'svg');
  s.setAttribute('class', 'pg');
  s.setAttribute('aria-hidden', 'true');
  const u = document.createElementNS(NS, 'use');
  u.setAttribute('href', '#' + id);
  s.appendChild(u);
  return s;
}

// ------------------------------------------------------------------------------------------------ the fresh page
(function buildTry() {
  const ul = $('tryList');
  TRY.forEach((x) => {
    const li = document.createElement('li');
    li.lang = x.lang;
    li.textContent = x.text;
    ul.appendChild(li);
  });
})();
function fitTry() {
  if (!document.body.classList.contains('fresh')) return;
  const items = Array.prototype.slice.call($('tryList').children);
  items.forEach((li) => { li.hidden = false; });
  const bottom = $('try').getBoundingClientRect().bottom;
  const over = items.filter((li) => li.getBoundingClientRect().bottom > bottom + 1);
  over.forEach((li) => { li.hidden = true; });
}
function renderFresh() {
  document.body.classList.add('fresh');
  $('heardLabel').textContent = T('intro');
  $('autonym').textContent = GREETINGS[st.greet % GREETINGS.length];
  fitAutonym();
  $('decision').textContent = '';
  $('swiss').hidden = true;
  $('saidText').textContent = '';
  setAnswer('', '');
  renderHistory();
  fitTry();
}
setInterval(() => {
  if (!document.body.classList.contains('fresh') || document.hidden) return;
  st.greet += 1;
  const el = $('autonym');
  el.textContent = GREETINGS[st.greet % GREETINGS.length];
  fitAutonym();
  if (!REDUCED) el.animate([{ transform: 'translateY(' + unitPx() + 'px)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 320, easing: 'cubic-bezier(.16,1,.3,1)' });
}, 3200);

// the language name fills its column at most: shrink it until it fits
function fitAutonym() {
  const el = $('autonym');
  el.style.fontSize = '';
  const max = el.parentElement.clientWidth;
  let size = parseFloat(getComputedStyle(el).fontSize);
  let guard = 0;
  while (el.scrollWidth > max + 1 && size > 20 && guard++ < 40) {
    size *= 0.92;
    el.style.fontSize = size.toFixed(1) + 'px';
  }
}

// ------------------------------------------------------------------------------------------------ a result
const pctOf = (p) => (p == null ? '–' : (p >= 0.995 ? '99' : p < 0.01 && p > 0 ? '<1' : String(Math.round(p * 100))));
const secsOf = (ms) => (ms == null ? '–' : (ms / 1000).toFixed(1));

// [the decision in one word, why]; the offer itself is the button under the decision line
function decisionWords(res) {
  const r = res.reason;
  if (r === 'no_speech') return [T('rNoSpeech'), ''];
  if (r === 'not_understood') return [T('rNotUnderstood'), ''];
  if (res.decision === 'switch') return r === 'explicit' ? [T('dExplicit'), NAMES[res.reply_lang] || ''] : [T('dSwitch'), ''];
  if (res.decision === 'stay') {
    if (r === 'locked') return [T('dLocked'), ''];
    // a short turn (under the minimum speech) only offers the chip (VOICE.md 4.4, 5 Dec); a longer one waits for a
    // second turn, which happens only while P_ACT < P_STRONG
    if (res.offer) return [T('dStay'), T(res.speech_ms != null && res.speech_ms < 1000 * Number(st.rule.min_speech_act_s || 2) ? 'rShortOffer' : 'rPending')];
    return [T('dStay'), r === 'unsure' ? T('rUnsure') : ''];
  }
  const why = { short: 'rShort', unsure: 'rUnsure', slavic_pair: 'rSlavic', unsupported: 'rUnsupported' }[r];
  return [T('dAsk'), why ? T(why, { s: Number(st.rule.slavic_min_s || 3).toFixed(1) }) : ''];
}

function renderHeard(res) {
  document.body.classList.remove('fresh');
  const heard = $('heard');
  const none = !res.lang;
  $('autonym').textContent = none ? (res.reason === 'no_speech' ? T('silence') : '–') : autonym(res.lang, res.lang_name);
  $('autonym').classList.toggle('none', none);
  $('bTop').hidden = none;
  fitAutonym();
  relabelHeard(res);
  // the top label against the certainty gate, the runners-up, and the speech length against the speech gate
  const pAct = st.rule.p_act;
  const sAct = st.rule.min_speech_act_s;
  const sMax = Math.max(5, sAct * 2.5);
  barRow($('bTop'), none ? '–' : autonym(res.lang, res.lang_name), none ? '–' : pctOf(res.confidence) + ' %',
    none ? 0 : res.confidence || 0, pAct, !none && (res.confidence || 0) < pAct);
  const alts = $('alts');
  alts.textContent = '';
  (res.alternatives || []).slice(0, 3).forEach((a) => {
    const row = document.createElement('div');
    row.className = 'brow alt';
    const nm = document.createElement('span');
    nm.className = 'b-name';
    nm.dir = 'auto';
    const tr = document.createElement('div');
    tr.className = 'track';
    const fl = document.createElement('i');
    fl.className = 'fill';
    tr.appendChild(fl);
    const vl = document.createElement('span');
    vl.className = 'b-val n';
    row.appendChild(nm); row.appendChild(tr); row.appendChild(vl);
    alts.appendChild(row);
    barRow(row, autonym(a.lang), pctOf(a.p) + ' %', Math.max(0.004, a.p || 0), null, false);
  });
  const s = (res.speech_ms || 0) / 1000;
  barRow($('bSpeech'), T('speech'), secsOf(res.speech_ms) + ' s', Math.min(1, s / sMax), sAct / sMax, s < sAct);
  if (!REDUCED) heard.classList.remove('rise'), void heard.offsetWidth, heard.classList.add('rise');
}
// the words of the result in the screen language: the label, the decision line, the speech row, the legend
function relabelHeard(res) {
  $('heardLabel').textContent = T('heard');
  const dl = $('decision');
  dl.textContent = '';
  const parts = [];
  if (res.lang) parts.push(pctOf(res.confidence) + ' %');
  parts.push(secsOf(res.speech_ms) + ' s');
  const [word, why] = decisionWords(res);
  dl.appendChild(document.createTextNode(parts.join(' · ') + ' · '));
  const b = document.createElement('b');
  b.textContent = word;
  dl.appendChild(b);
  if (why) dl.appendChild(document.createTextNode(': ' + why));
  const sw = $('swiss');
  sw.hidden = res.dialect !== 'gsw';
  sw.textContent = t('swiss', 'de');
  $('bSpeech').querySelector('.b-name').textContent = T('speech');
  $('legend').querySelector('span').textContent = T('gates', { p: Math.round(st.rule.p_act * 100), s: st.rule.min_speech_act_s.toFixed(1) });
}
function barRow(row, name, value, frac, gate, below) {
  row.querySelector('.b-name').textContent = name;
  row.querySelector('.b-val').textContent = value;
  const tick = row.querySelector('.tick');
  if (tick) tick.style.left = ((gate || 0) * 100).toFixed(1) + '%';
  row.classList.toggle('below', !!below);
  const fill = row.querySelector('.fill');
  fill.style.transform = 'scaleX(0)';
  const to = 'scaleX(' + Math.max(0, Math.min(1, frac)).toFixed(3) + ')';
  if (REDUCED) fill.style.transform = to;
  else requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.transform = to; }));
}

function setSaid(text) {
  const el = $('saidText');
  $('said').classList.toggle('empty', !text);
  el.classList.remove('small');
  el.textContent = text ? '«' + text + '»' : '';
  if (text && el.scrollHeight > el.clientHeight + 2) el.classList.add('small');
}

function setAnswer(label, text, line2, lang) {
  const lab = $('answerLabel').querySelector('span');
  lab.textContent = label;
  const el = $('answerText');
  el.textContent = text || '';
  el.lang = lang || '';
  $('answerLine2').textContent = line2 || '';
  fitAnswer();
}
// Hemy's answer takes the room that is left: M, then S, then the whole lines that fit. When even that cuts it, the
// transcript above gives up its third line first.
function fitAnswer() {
  const el = $('answerText');
  const box = $('answer');
  const said = $('saidText');
  const line2 = $('answerLine2');
  el.classList.remove('small');
  el.style.webkitLineClamp = '';
  said.classList.remove('tight');
  if (!el.textContent) return;
  const avail = () => box.getBoundingClientRect().bottom - el.getBoundingClientRect().top - (line2.textContent ? line2.getBoundingClientRect().height + unitPx() * 0.6 : 0);
  const lh = (x) => parseFloat(getComputedStyle(x).lineHeight) || 30;
  const over = () => el.scrollHeight > avail() + 1;
  if (over()) el.classList.add('small');
  if (over() && Math.round(said.clientHeight / lh(said)) >= 3) said.classList.add('tight');
  if (over()) el.style.webkitLineClamp = String(Math.max(1, Math.floor((avail() + 1) / lh(el))));
}

function onResult(res) {
  st.flash = null;
  st.last = res;
  const prev = st.lang;
  if (res.decision === 'switch') {
    st.lang = res.reply_lang;
    st.source = res.reason === 'explicit' ? 'explicit' : 'voice';
  } else if (res.decision === 'stay' && !st.lang && res.reply_lang) {
    st.lang = res.reply_lang;
    st.source = st.source || 'voice';
  }
  addHistory({
    kind: 'turn', lang: res.lang, p: res.confidence, decision: res.decision, reason: res.reason,
    from: prev, to: res.decision === 'ask' ? prev : (st.lang || prev),
  });
  renderStatic();
  renderHeard(res);
  setSaid(res.transcript || '');
  st.text = res.transcript || '';
  $('offerRow').hidden = true;
  clearAsk();
  if (DEBUG) debugLine(res, null);
  const lang = L();
  if (res.reason === 'no_speech' || res.reason === 'not_understood') {
    // VOICE.md 6.2: the fixed line, the mic stays tappable, Hemy looks confused, nothing is spoken. The bar at the
    // top still offers the four languages by tap.
    const line = T(res.reason === 'no_speech' ? 'noSpeech' : 'notUnderstood');
    st.page = 'idle';
    setAnswer(T('hemy'), line, '', lang);
    hemyPlay('confused').then(() => hemySet('listen'));
    syncPhase();
    return;
  }
  if (res.decision === 'ask') { showAsk(res); return; }
  if (res.decision === 'switch') hemyPlay('nod');
  if (res.offer) showOffer(res.offer);
  answer(st.text, lang);
}

function showOffer(l) {
  const row = $('offerRow');
  const b = $('offerBtn');
  b.textContent = t('offer', l);
  b.lang = l;
  b.onclick = () => choose(l, 'tap');
  row.hidden = false;
}

// ------------------------------------------------------------------------------------------------ asking for the language
function showAsk(res) {
  st.page = 'ask';
  const heard = res.heard;
  const four = !!heard || res.reason === 'slavic_pair' || (res.buttons || []).length > 2;
  const btns = (res.buttons || []).filter((l) => LANGS.indexOf(l) >= 0);
  st.ask = { buttons: btns, four, timer: 0, anim: null };
  document.body.classList.toggle('asking', !four);
  renderLangbar();
  const ask = $('ask');
  const q = $('askQ');
  const box = $('askBtns');
  box.textContent = '';
  if (four) {
    // a language Hemy does not speak (or Ukrainian/Russian held back): the line in X, the English line, the four
    ask.hidden = true;
    const line = heard && heard.line ? heard.line : '';
    const english = heard ? t('heardLine', 'en', { name: englishName(heard.lang) || heard.lang_name || autonym(heard.lang) }) : t('fourLangs', 'en');
    setAnswer(T('hemy'), line || english, line ? english : '', heard ? heard.lang : 'en');
    $('answerText').lang = heard ? heard.lang : 'en';
    hemySet('reassure');
    syncPhase();
    say(english, 'en');
    return;
  }
  // two buttons in Whisper's order; the first is taken after 8 s
  const b0 = btns[0] || st.ui;
  const b1 = btns[1] || LANGS.filter((l) => l !== b0)[0];
  setAnswer(T('otherwise', { name: NAMES[b0] }), '', '', b0);
  q.textContent = t('askLang', b0) + '\n' + t('askLang', b1);
  [b0, b1].forEach((l, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'lb';
    b.lang = l;
    const nm = document.createElement('span');
    nm.className = 'nm';
    nm.textContent = NAMES[l];
    b.appendChild(nm);
    if (i === 0) {
      const cd = document.createElement('i');
      cd.className = 'cd';
      b.appendChild(cd);
      if (!REDUCED) st.ask.anim = cd.animate([{ transform: 'scaleX(1)' }, { transform: 'scaleX(0)' }], { duration: ASK_MS, easing: 'linear', fill: 'forwards' });
    }
    b.addEventListener('click', () => choose(l, 'tap'));
    box.appendChild(b);
  });
  ask.hidden = false;
  hemySet('listen');
  if (hemy) hemy.lookAt(-0.3, 0.2);
  const my = st.seq;
  st.ask.timer = setTimeout(() => { if (my === st.seq && st.ask) choose(b0, 'auto'); }, ASK_MS);
  syncPhase();
}
function clearAsk() {
  if (st.ask) {
    clearTimeout(st.ask.timer);
    if (st.ask.anim) { try { st.ask.anim.cancel(); } catch (e) { /* ignore */ } }
  }
  st.ask = null;
  document.body.classList.remove('asking');
  $('ask').hidden = true;
  $('langbar').classList.remove('attn');
}

// A language chosen by tap (locks), or taken after an ask timed out ('auto').
function choose(l, how) {
  if (LANGS.indexOf(l) < 0) return;
  const prev = st.lang;
  clearAsk();
  st.seq += 1;
  st.flash = null;
  st.lang = l;
  st.source = how;
  $('offerRow').hidden = true;
  addHistory({ kind: how, lang: l, from: prev, to: l });
  renderStatic();
  hemyPlay('nod');
  if (voice.state === 'speaking') voice.stopSpeaking();
  if (st.text) answer(st.text, l);
  else {
    st.page = 'idle';
    const line = t('confirm', l);
    setAnswer(T('hemy'), line, '', l);
    say(line, l);
  }
  syncPhase();
}

// ------------------------------------------------------------------------------------------------ Hemy's answer
async function answer(text, lang) {
  const my = ++st.seq;
  st.page = 'answering';
  setAnswer(T('hemy'), '', '', lang);
  hemySet('think');
  syncPhase();
  let r;
  const t0 = performance.now();
  try {
    r = await voice.reply(text, lang, 'lobby');
  } catch (e) {
    r = { reply: t('fallback', lang), lang, source: 'fallback', error: e.code };
  }
  if (my !== st.seq) return;
  const out = String(r.reply || t('fallback', lang));
  const rl = LANGS.indexOf(r.lang) >= 0 ? r.lang : lang;
  st.reply = { text: out, lang: rl, source: r.source, ms: r.ms, wall: Math.round(performance.now() - t0) };
  st.page = 'idle';
  setAnswer(T('hemy'), out, '', rl);
  const a = $('answer');
  if (!REDUCED) a.classList.remove('rise'), void a.offsetWidth, a.classList.add('rise');
  if (DEBUG) debugLine(st.last, st.reply);
  syncPhase();
  say(out, rl);
}

async function say(text, lang) {
  const my = st.seq;
  st.speakNote = '';
  const ok = await voice.speak(text, lang);
  if (my !== st.seq) return;
  if (!ok && st.speakNote) $('answerLine2').textContent = st.speakNote;
  if (phase() === 'idle' || phase() === 'ask') hemySet(st.ask && st.ask.four ? 'reassure' : 'listen');
}

// ------------------------------------------------------------------------------------------------ the turns
function addHistory(h) {
  st.history.push(h);
  if (st.history.length > 12) st.history.shift();
  renderHistory();
}
function renderHistory() {
  const ol = $('history');
  ol.textContent = '';
  st.history.forEach((h, i) => {
    const li = document.createElement('li');
    if (i > 0) {
      const changed = h.to && h.from && h.to !== h.from;
      if (changed) { const a = icon('p-arrow'); a.setAttribute('class', 'pg arr'); li.appendChild(a); }
      else { const d = document.createElement('i'); d.className = 'dot'; li.appendChild(d); }
    }
    const c = document.createElement('div');
    const c1 = document.createElement('span');
    const c2 = document.createElement('span');
    c1.className = 'c1'; c2.className = 'c2';
    let cls = 'chip';
    if (h.kind === 'turn') {
      if (h.reason === 'explicit') c1.textContent = NAMES[h.to] || '–';      // asked for by name: the language asked for
      else if (h.reason === 'no_speech') { c1.textContent = T('silence'); cls += ' none'; }
      else if (!h.lang) { c1.textContent = '–'; cls += ' none'; }
      else c1.textContent = autonym(h.lang) + ' ' + pctOf(h.p) + ' %';
      c1.dir = 'auto';
      const res = { decision: h.decision, reason: h.reason, offer: null, reply_lang: h.to };
      c2.textContent = h.reason === 'no_speech' ? '' : decisionWords(res)[0];
      if (h.decision === 'switch' && h.to !== h.from) cls += ' sw';
      else if (h.decision === 'ask') cls += ' ask';
      if (h.reason === 'no_speech' || h.reason === 'not_understood') cls += ' none';
    } else {
      c1.textContent = NAMES[h.lang];
      c2.textContent = T(h.kind === 'auto' ? 'dAuto' : 'dTap');
      if (h.to !== h.from) cls += ' sw';
    }
    c.className = cls;
    c.appendChild(c1); c.appendChild(c2);
    li.appendChild(c);
    ol.appendChild(li);
  });
  // keep the newest turns that fit; drop the oldest whole chips
  const box = ol.getBoundingClientRect();
  let guard = 0;
  while (ol.firstElementChild && ol.children.length > 1 && ol.firstElementChild.getBoundingClientRect().left < box.left - 1 && guard++ < 20) {
    ol.removeChild(ol.firstElementChild);
    const first = ol.firstElementChild;
    if (first && first.firstElementChild && first.firstElementChild.tagName !== 'DIV') first.removeChild(first.firstElementChild);
  }
}

// The English line names the language in English ('I heard Spanish'), not by its autonym; the autonym stays in the
// line written in that language. Intl.DisplayNames exists from Chrome 81 (temi: Chrome 106).
function englishName(code) {
  try { return code ? new Intl.DisplayNames(['en'], { type: 'language' }).of(code) : ''; } catch (e) { return ''; }
}

function debugLine(res, rep) {
  const el = $('debug');
  el.hidden = false;
  const ms = (res && res.ms) || {};
  const parts = ['engine ' + ((res && res.engine) || st.engine || '?'), 'turn ' + ((res && res.turn) || '-')];
  ['wav', 'vad', 'lid', 'asr', 'checks', 'judge', 'total'].forEach((k) => { if (ms[k]) parts.push(k + ' ' + ms[k]); });
  if (rep) parts.push('reply ' + rep.wall + ' ms (' + (rep.source || '?') + ')');
  el.textContent = parts.join(' · ');
}

// ------------------------------------------------------------------------------------------------ the microphone
const mic = $('mic');
function micDown(ev) {
  if (ev) ev.preventDefault();
  if (st.offline || st.unsupported) { checkHealth(); return; }
  const vs = voice.state;
  if (vs === 'sending' || vs === 'opening') return;
  if (vs === 'listening') { st.stopOnUp = true; return; }   // a second tap ends the turn
  st.flash = null;
  clearAsk();
  st.seq += 1;          // an answer still on its way is no longer wanted
  st.page = 'idle';
  st.pressed = true;
  st.ptt = false;
  clearTimeout(st.holdTimer);
  st.holdTimer = setTimeout(() => {
    if (!st.pressed) return;
    st.ptt = true;
    voice.hold(true);
    syncPhase();
  }, HOLD_MS);
  voice.start();
}
function micUp() {
  if (st.stopOnUp) { st.stopOnUp = false; voice.stop(); return; }
  clearTimeout(st.holdTimer);
  if (!st.pressed) return;
  st.pressed = false;
  if (st.ptt) { st.ptt = false; voice.stop(); }   // push-to-talk: release sends
}
mic.addEventListener('pointerdown', micDown);
mic.addEventListener('pointerup', micUp);
mic.addEventListener('pointercancel', micUp);
mic.addEventListener('contextmenu', (e) => e.preventDefault());
// the space bar is push-to-talk on a laptop; Escape cancels the turn
addEventListener('keydown', (e) => {
  if (e.code === 'Space' && !e.repeat && document.activeElement === document.body) { micDown(e); }
  else if (e.key === 'Escape') { voice.cancel(); }
});
addEventListener('keyup', (e) => { if (e.code === 'Space' && document.activeElement === document.body) { e.preventDefault(); micUp(); } });

voice.on('state', () => syncPhase());
voice.on('level', ({ level }) => {
  st.levels.unshift(level);
  st.levels.length = BARS / 2 + 1;
  ring.style.transform = 'scale(' + (1 + 0.16 * level).toFixed(3) + ')';
  drawCorona();
});
voice.on('listening', ({ on, why }) => {
  if (on) {
    if (st.pressed && st.ptt) voice.hold(true);
    resetLevels();
    hemySet('listen');
    if (hemy) hemy.lookAt(-0.6, 0.8);
  } else {
    st.pressed = false;
    st.ptt = false;
    resetLevels();
    if (hemy) hemy.lookAt(0, 0);
    if (why !== 'cancel') hemySet('think');
    else hemySet('idle');
  }
  syncPhase();
});
voice.on('result', onResult);
voice.on('speaking', ({ on }) => {
  if (!hemy) return;
  hemy.setSpeaking(on);
  if (on) hemy.setState('talk');
});
voice.on('error', (e) => {
  switch (e.code) {
    case 'insecure_context': st.unsupported = true; break;
    case 'permission_denied': flash(T('eDenied')); break;
    case 'no_mic': flash(T('eNoMic')); break;
    case 'busy': flash(T('oneAtATime')); break;
    case 'too_long': flash(T('eTooLong')); break;
    case 'bad_audio': flash(T('notUnderstood')); break;
    case 'voice_offline':
      if (e.detail === 'voice_loading') flash(T('eLoading'));
      else { st.offline = true; checkHealthSoon(); }
      break;
    case 'network': flash(T('eNetwork')); break;
    case 'tts_offline': case 'playback': st.speakNote = T('eVoiceOff'); break;
    default: flash(e.message || e.code);
  }
  if (e.code !== 'tts_offline' && e.code !== 'playback') hemySet('reassure');
  syncPhase();
});

$('newGuest').addEventListener('click', () => {
  voice.end();
  clearAsk();
  st.seq += 1;
  st.lang = null; st.source = null; st.page = 'idle'; st.last = null; st.text = ''; st.reply = null; st.flash = null;
  st.history = [];
  $('offerRow').hidden = true;
  $('debug').hidden = true;
  renderStatic();
  renderFresh();
  hemyPlay('goodbye').then(() => hemySet('idle'));
});

// ------------------------------------------------------------------------------------------------ health
let healthTimer = 0;
async function checkHealth() {
  const h = await voice.health();
  const wasOffline = st.offline;
  st.offline = !h.ok;
  if (h.rule) st.rule = Object.assign({}, st.rule, h.rule);
  if (h.engine) st.engine = h.engine;
  if (wasOffline !== st.offline || document.body.classList.contains('fresh')) renderStatic();
  if (document.body.classList.contains('fresh')) renderFresh();
  syncPhase();
  checkHealthSoon();
  return h;
}
function checkHealthSoon() {
  clearTimeout(healthTimer);
  healthTimer = setTimeout(checkHealth, st.offline ? 5000 : 60000);
}

addEventListener('resize', () => { setUnit(); drawCorona(); fitAutonym(); fitTry(); fitAnswer(); renderHistory(); });

// ------------------------------------------------------------------------------------------------ start
async function boot() {
  st.unsupported = !voice.supported && voice.reason === 'insecure_context';
  if (!voice.supported && voice.reason !== 'insecure_context') st.offline = true;
  try {
    const fonts = document.fonts;
    if (fonts && fonts.load) await Promise.race([Promise.all([fonts.load('1em Archivo'), fonts.load('1em "Instrument Sans"')]), new Promise((r) => setTimeout(r, 2000))]);
  } catch (e) { /* ignore */ }
  renderStatic();
  renderFresh();
  drawCorona();
  try {
    hemy = await mountCharacter($('hemy'), { placement: 'companion', placeholder: P.has('placeholder') });
    hemy.setNight(night);
    hemy.setState('idle');
  } catch (e) { hemy = null; }
  if (voice.supported) await checkHealth();
  replayBadge();
  document.body.dataset.ready = '1';
}
boot();
