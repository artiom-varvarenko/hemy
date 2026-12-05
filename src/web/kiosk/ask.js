// Hemy kiosk: Ask Hemy as a conversation (run of 5 Dec 2026: R1 language, R2 conversation, R5 closing words, R8 speech,
// R11 microphone, R12 every size, R13 a day for requests, R15 no state hidden behind an animation).
// Plain ES module, ES2020, Chrome 106, no build step, no dependency beyond the page's own strings.
//
// ---------------------------------------------------------------------------------------------------- the contract
//   import { mountAsk } from './ask.js';
//   const view = mountAsk(host, ctx);   // -> { close() }
//
// host: an EMPTY <section class="screen" data-screen="ask"> (kiosk.js screen('ask')). The view fills it with the red
//   field (the hotel mark and Hemy's slot: .hemy-slot.slot-hero, data-place "hero", so placeHemy() finds it) and the
//   work column, synchronously, so SCREENS.ask can return the section at once. The page links ask.css after kiosk.css.
//
// ctx (every member is read when it is needed, never cached; [opt] = may be missing):
//   lang()               'en' | 'de' | 'fr' | 'it': the screen language now. The view's fixed texts use it; it goes to the
//                        server as `lang` (the server answers in the language of the question and says so in `lang`).
//   api.ask(body)        POST /api/assistant/ask through kiosk.js api() (its retries and its visit guard); resolves with
//                        the JSON, rejects on an error. The view races it against 12.5 s itself.
//   api.request(body)    POST /api/assistant/request, the same way.
//   api.call(body)       [opt] POST /api/assistant/call { lang } (addendum B3): "Call the night manager". Its button
//                        exists only when this is given AND the catalog says call: true.
//   voice                null when the page offers no microphone and no speech (voice.js not loaded). Otherwise:
//     .create(opts)      a NEW voice.js object: createVoice(opts) of the module the page loaded (the mock's fake under
//                        ?mock=1). The view owns it: it starts, stops, speaks and ends it (end() on close()).
//     .status()          'ok' | 'denied' | 'nomic' | 'off':  ok = offer the microphone (HEMY_VOICE_ANSWERS on, voice.js
//                        supported, not refused in this visit; the voice service's health is NOT needed: a failed turn
//                        shows a line and the microphone stays, R11); denied = refused in this visit (vx.denied);
//                        nomic = the browser has no microphone or is not a secure page (!vx.supported); off = spoken
//                        questions are switched off (no microphone and no line; speech may still be used).
//     .report(kind)      [opt] the view learnt 'denied' or 'nomic' from the browser: the page keeps it for the visit.
//     .source()          [opt] 'tap' | 'default': ui_source for the voice service (st.langTap ? 'tap' : 'default').
//     .heardLang(res)    [opt] voice.js heardLang(): the /listen answer -> heard_lang (two letters or null). Missing:
//                        the view applies the same rule itself. Turns are started with decode: 'heard'.
//   speakOn()            [opt] true when Hemy's answers are spoken now (/api/health speak === "on", the voice service's
//                        tts_ok, and the page's speaker setting st.speak is on: kiosk.js speechReady()). Missing = never.
//   speak(text, lang)    [opt] the page's own speech (kiosk.js sp.obj.speak: never awaited by the view; it should resolve
//                        false rather than throw). Given: the view speaks through it (the page unlocks audio on its own
//                        taps). Missing: the view speaks through its own voice object from voice.create().
//   stopSpeaking()       [opt] with speak(): kiosk.js stopSpeech(). Called on every new input, before the microphone
//                        opens, when the request form opens and on close().
//   speakToggle          [opt] { allowed(), set(on) }: when given and allowed() (health speak === "on"), the view shows
//                        its own speaker button in its header; set(on) stores the guest's choice where speakOn() reads it.
//   hemy(what)           [opt] the character: 'listen' | 'think' | 'say' (the text appeared: talk ~0.9 s, then listen) |
//                        'reassure' | 'happy' | 'goodbye' | 'speaking' / 'quiet' (Hemy's audio starts / ends) |
//                        'hide' / 'show' (a phone keyboard took the room of the field: hemy.setVisible(false/true)).
//   activity()           [opt] the guest is still here (kiosk lastAct = Date.now()).
//   home()               leave the view: the home screen (lobby) or goAttract(false) (context checkin), as "Done" did.
//   startLostKey()       the server said start = "lost_key": kiosk.js startFromAsk().
//   catalog()            [opt] GET /api/catalog's JSON (or a Promise of it): request_day, room_digits_max, request_kinds.
//   context()            [opt] { context: 'lobby' | 'checkin', room: '204' | null, proof(kind) -> { cid, via } }
//                        (kiosk.js st.ask and proof(a, kind): the check-in id goes with the first 'ask' and the first
//                        'request' only). Missing = lobby, no room, no proof.
//   first                [opt] a question already asked on the home screen: a string, or { text, via: 'text' | 'voice',
//                        heardLang }. It is sent as soon as the view is mounted.
//   hotelNow()           [opt] the hotel's wall clock in ms, encoded as UTC (kiosk.js nowWall()). Missing = this device.
//   night()              [opt] true at night (kiosk.js isNightNow()): the failure line names the night manager.
//   nightNumber          [opt] '+41 61 555 01 23'.
//   tap()                [opt] a button was tapped (sound.tap(), hemy.play('nod')).
//   askTimeoutMs, endMs  [opt] tests only: 12500 and 2500 by default.
//
// The host calls view.close() when the screen changes for any reason (show() of another screen, idle, goAttract,
// the lost-key jump). close() stops listening and speaking, ends the voice session (POST /api/voice/end), drops every
// timer and forgets the conversation. Nothing is ever put into storage; the conversation lives in this closure only.
//
// What goes to the server (docs: the run's contract):
//   /api/assistant/ask      { text, lang (screen), room, context, cid, history: [{q, a}] (last 4, oldest first,
//                             300 characters each), via: 'text' | 'voice', heard_lang (spoken only) }
//   /api/assistant/request  { room, kind, detail, lang, cid, via: 'checkin' | 'lobby', day: 'YYYY-MM-DD' (only when
//                             the catalog says request_day: true) }
import { t as baseT, shortDate, ALL_LANGS } from './strings.js';
import { at } from './ask-strings.js';

const LANG4 = ['en', 'de', 'fr', 'it', 'ru', 'nl'];   // the screen languages with their own Ask texts (ru, nl: strings.more.js)
const HISTORY_MAX = 4;
const HISTORY_CHARS = 300;
const TEXT_MAX = 300;
const ASK_TIMEOUT_MS = 12500;
const END_MS = 2500;
const SLOW_MS = 5000;
// the contract: a spoken question may pause and run long (T5); decode 'heard': the transcript in the language spoken
const LISTEN = { silenceMs: 1600, maxMs: 30000, decode: 'heard' };
const REQUEST_KINDS = ['wake_up', 'taxi', 'extra_towels', 'extra_pillow', 'luggage_storage', 'parking', 'iron', 'late_checkout', 'table_booking', 'spa_booking'];
// the kinds with a time (the server refuses wake_up, late_checkout, table and spa without one); null = from the clock
const TIMES = {
  wake_up: ['06:00', '06:30', '07:00', '07:30', '08:00', '08:30'],
  taxi: null,
  late_checkout: ['12:00', '13:00', '14:00', '15:00'],
  table_booking: ['18:30', '19:00', '19:30', '20:00', '20:30', '21:00'],
  spa_booking: ['09:00', '11:00', '14:00', '16:00', '18:00', '19:30'],
};
const TAXI_LATER = ['06:00', '08:00', '10:00', '12:00', '15:00', '18:00'];
const SVGNS = 'http://www.w3.org/2000/svg';
const REDUCED = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const pad2 = (n) => String(n).padStart(2, '0');

// ------------------------------------------------------------------------------------------------ small DOM helpers
function h(tag, props) {
  const el = document.createElement(tag);
  if (props) {
    for (const k of Object.keys(props)) {
      const v = props[k];
      if (v === undefined || v === null || v === false) continue;
      if (k === 'class') el.className = v;
      else if (k === 'text') el.textContent = v;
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
// numerals in Archivo (as kiosk.js numify); no single word alone on the last line
function numify(text) {
  const frag = document.createDocumentFragment();
  String(text).split(/(\d[\d:.,–\-]*\d|\d)/).forEach((part, i) => {
    if (!part) return;
    frag.appendChild(i % 2 ? h('span', { class: 'n', text: part }) : document.createTextNode(part));
  });
  return frag;
}
const nbspLast = (s) => String(s || '').trim().replace(/ (\S+)$/, ' $1');
function svg(cls, paths) {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('class', cls); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
  paths.forEach((d) => { const p = document.createElementNS(SVGNS, 'path'); p.setAttribute('d', d); s.appendChild(p); });
  return s;
}
const micIcon = () => svg('mic-ico', ['M12 3a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z', 'M6 11a6 6 0 0 0 12 0', 'M12 17v4', 'M9 21h6']);
const sendIcon = () => svg('ask-ico', ['M4 12h14', 'M12 5l7 7-7 7']);
const speakerIcon = (on) => svg('ask-ico', on
  ? ['M4 9h4l5-4v14l-5-4H4z', 'M16.5 8.5a5 5 0 0 1 0 7', 'M19 6a8.5 8.5 0 0 1 0 12']
  : ['M4 9h4l5-4v14l-5-4H4z', 'M17 9l5 6', 'M22 9l-5 6']);
const twoLetter = (x) => { const s = String(x || '').toLowerCase().slice(0, 2); return /^[a-z]{2}$/.test(s) ? s : null; };
const strictTwo = (x) => (typeof x === 'string' && /^[a-z]{2}$/.test(x) ? x : null);

// ================================================================================================ the view
export function mountAsk(host, ctx) {
  ctx = ctx || {};
  const call = (fn, ...args) => { try { return typeof fn === 'function' ? fn(...args) : undefined; } catch (e) { console.error('ask ctx', e); return undefined; } };
  // 5 Dec: also the extra screen languages (strings.extra.js); the server and the voice service send those to English themselves
  const lang = () => { const l = call(ctx.lang); return LANG4.indexOf(l) >= 0 || ALL_LANGS.indexOf(l) >= 0 ? l : 'en'; };
  const L = (key, slots) => at(key, lang(), slots);
  // 5 Dec 13:50 (the captain: after talking in another language the button that alerts the manager, and Hemy's line
  // after it, came in the screen's language): the offer buttons and the manager's lines follow the conversation's
  // language (the answer's `lang`). Russian and Ukrainian are no screen languages: their five lines are here. Any
  // other language: the screen's, as before.
  const CONV_MORE = {
    ru: { offLostKey: 'Ответить на вопросы', offCall: 'Вызвать менеджера',
      callSent: 'Менеджер уже оповещён. Пожалуйста, подождите здесь.',
      callLater: 'Если к вам ещё никто не подошёл, номер менеджера: {num}.',
      callFail: 'Пожалуйста, позвоните менеджеру: {num}.' },
    uk: { offLostKey: 'Відповісти на запитання', offCall: 'Викликати менеджера',
      callSent: 'Менеджера вже сповіщено. Будь ласка, зачекайте тут.',
      callLater: 'Якщо до вас ще ніхто не підійшов, номер менеджера: {num}.',
      callFail: 'Будь ласка, зателефонуйте менеджеру: {num}.' },
  };
  const convLang = (x) => (LANG4.indexOf(x) >= 0 || Object.prototype.hasOwnProperty.call(CONV_MORE, x) ? x : lang());
  const CL = (key, cl, slots) => {
    const row = CONV_MORE[cl];
    if (!row || typeof row[key] !== 'string') return at(key, LANG4.indexOf(cl) >= 0 ? cl : lang(), slots);
    return row[key].replace(/\{(\w+)\}/g, (m, k) => (slots && slots[k] !== undefined && slots[k] !== null ? String(slots[k]) : ''));
  };
  const hemy = (what) => call(ctx.hemy, what);
  const activity = () => call(ctx.activity);
  const tapFx = () => call(ctx.tap);
  const askTimeout = Number(ctx.askTimeoutMs) > 0 ? Number(ctx.askTimeoutMs) : ASK_TIMEOUT_MS;
  const endMs = Number(ctx.endMs) >= 0 && ctx.endMs !== undefined ? Number(ctx.endMs) : END_MS;
  const S = {
    turns: [],          // finished exchanges [{q, a}], oldest first: the conversation (memory only, R2)
    busy: false,        // a question is on its way
    ended: false,       // the guest closed the conversation: the goodbye is on screen
    closed: false,
    seq: 0,             // bumps on every question and on close(): a late answer of an older question is dropped
    timers: [],
    voice: null,        // this view's voice.js object
    voiceOff: [],       // its event handlers' removers
    turnOpen: false,    // a spoken turn is between start() and its result
    blocked: '',        // '' | 'denied' | 'nomic': the microphone cannot be used in this visit (R11)
    cat: null,          // the catalog
    sheet: null,        // the request form, when open
    kb: false,          // a phone keyboard is open
    called: false,      // the night manager was alerted from this view (B3): one alert per view
  };
  const later = (fn, ms) => { const id = setTimeout(() => { if (!S.closed) fn(); }, ms); S.timers.push(id); return id; };
  const ctxInfo = () => {
    const c = call(ctx.context) || {};
    return { context: c.context === 'checkin' ? 'checkin' : 'lobby', room: c.room ? String(c.room) : null, proof: c.proof };
  };
  const proof = (kind) => {
    const c = ctxInfo();
    const p = typeof c.proof === 'function' ? (call(c.proof, kind) || {}) : {};
    return { cid: p.cid || null, via: p.via || (p.cid ? 'checkin' : 'lobby') };
  };
  Promise.resolve(call(ctx.catalog)).then((c) => { if (c && typeof c === 'object') S.cat = c; }, () => {});

  // ---------------------------------------------------------------------------------------------- the frame
  host.classList.add('ask-screen');
  const field = h('div', { class: 'field ask-field' },
    h('div', { class: 'mark' }, h('i'), h('span', null, 'Hotel ', h('b', { text: 'Apertus' }), ' Basel')),
    h('div', { class: 'hemy-slot slot-hero', 'data-place': 'hero', 'data-align': 'left' }));
  const work = h('div', { class: 'work ask-work' });
  const doneBtn = h('button', { class: 'btn ask-done', type: 'button', onclick: () => { if (S.closed) return; tapFx(); leave(); } }, L('done'));
  const tools = h('div', { class: 'ask-tools' });
  const toggle = ctx.speakToggle;
  let speakBtn = null;
  if (toggle && call(toggle.allowed)) {
    speakBtn = h('button', { class: 'btn ask-speaker', type: 'button', 'aria-pressed': 'false' });
    const drawSpeaker = () => {
      const on = !!call(ctx.speakOn);
      speakBtn.textContent = '';
      speakBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
      speakBtn.classList.toggle('on', on);
      speakBtn.append(speakerIcon(on), h('span', { class: 'ask-speaker-t', text: L(on ? 'askSoundOn' : 'askSoundOff') }));
    };
    speakBtn.addEventListener('click', () => {
      if (S.closed) return;
      tapFx();
      const on = !call(ctx.speakOn);
      call(toggle.set, on);
      if (on && typeof ctx.speak !== 'function') { const v = ensureVoice(); if (v) { try { v.unlock(); } catch (e) { /* ignore */ } } } else if (!on) stopSpeaking();
      drawSpeaker();
    });
    drawSpeaker();
    tools.appendChild(speakBtn);
  }
  tools.appendChild(doneBtn);
  const head = h('div', { class: 'ask-head' }, h('h1', { class: 't-l head ask-h', text: L('askH') }), tools);
  // (ask-area, answer, acts, confirmation: the old view's class names, which the page's e2e tests look for)
  const log = h('div', { class: 'ask-log ask-area', role: 'log', 'aria-live': 'polite', 'aria-label': L('askLog') });
  const intro = h('div', { class: 'ask-intro' });
  const sugs = h('div', { class: 'sugs ask-sugs' });
  [['sgBreakfast', 'qBreakfast'], ['sgWifi', 'qWifi'], ['sgTaxi', 'qTaxi'], ['sgLate', 'qLate']].forEach(([lab, q]) =>
    sugs.appendChild(h('button', { class: 'btn ask-sug', type: 'button', onclick: () => { tapFx(); send(L(q), { via: 'text' }); } }, L(lab))));
  intro.appendChild(sugs);
  log.appendChild(intro);
  const status = h('p', { class: 't-s ask-status', 'aria-live': 'polite' });
  const input = h('input', {
    class: 'input ask-input', type: 'text', placeholder: L('askPh'), autocomplete: 'off', autocorrect: 'off', spellcheck: 'false',
    enterkeyhint: 'send', maxlength: String(TEXT_MAX), 'aria-label': L('askPh'),
  });
  const sendBtn = h('button', { class: 'btn primary ask-send', type: 'button', 'aria-label': L('ask') }, sendIcon(), h('span', { class: 'ask-send-t', text: L('ask') }));
  const bar = h('div', { class: 'ask-bar' });

  // the microphone: offered when ctx.voice says 'ok', shown disabled with a line when refused or missing (R11)
  const vstat = () => (ctx.voice ? (call(ctx.voice.status) || 'off') : 'off');
  let mic = null;
  let ring = null;
  const st0 = vstat();
  if (st0 === 'ok' || st0 === 'denied' || st0 === 'nomic') {
    ring = h('span', { class: 'mic-ring' });
    mic = h('button', { class: 'mic compact ask-mic', type: 'button', 'data-state': 'idle', 'aria-label': L('micTap') },
      h('span', { class: 'mic-disc' }, ring, micIcon()), h('span', { class: 'mic-label', text: L('micTap') }));
    mic.addEventListener('click', (ev) => { ev.stopPropagation(); onMic(); });
    bar.appendChild(mic);
    if (st0 !== 'ok') block(st0, false);
  }
  bar.append(input, sendBtn);
  work.append(head, log, status, bar);
  host.append(field, work);

  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); sendTyped(); } });
  input.addEventListener('input', () => { stopSpeaking(); syncBar(); });
  sendBtn.addEventListener('click', () => { tapFx(); sendTyped(); });
  // a tap anywhere in the view may be the gesture the browser needs before Hemy can be heard (voice.unlock())
  const onDown = () => { if (S.closed || typeof ctx.speak === 'function' || !call(ctx.speakOn)) return; const v = ensureVoice(); if (v) { try { v.unlock(); } catch (e) { /* ignore */ } } };
  host.addEventListener('pointerdown', onDown, true);

  // ---------------------------------------------------------------------------------------------- state of the bar
  function syncBar() {
    const off = S.busy || S.ended || S.closed;
    sendBtn.disabled = off || !input.value.trim();
    input.disabled = S.ended || S.closed;
    if (mic) {
      mic.classList.toggle('blocked', !!S.blocked);
      mic.setAttribute('aria-disabled', S.blocked || S.ended ? 'true' : 'false');
    }
    work.classList.toggle('ask-busy', S.busy);
  }
  function say(text) { status.textContent = text || ''; }
  function micUi(state) {
    if (!mic) return;
    mic.dataset.state = state;
    mic.setAttribute('aria-label', L(state === 'listening' ? 'micListening' : 'micTap'));
    if (state !== 'listening' && ring) ring.style.transform = '';
  }

  // ---------------------------------------------------------------------------------------------- the log
  function scrollToNew(el) {
    // newest in view: an answer taller than the log shows its beginning, anything else the end of the log
    if (el && el.offsetHeight > log.clientHeight) log.scrollTop = Math.max(0, el.offsetTop - 8);
    else log.scrollTop = log.scrollHeight;
  }
  function addMine(text, o) {
    o = o || {};
    $$('.ask-fix', log).forEach((x) => x.remove());   // "Not what you said?" stands under the latest heard question only
    const el = h('div', { class: 'ask-msg me' + (o.via === 'voice' ? ' heard' : ''), lang: o.heardLang || null },
      h('span', { class: 'ask-who', text: L('askYou') }),
      o.via === 'voice' ? h('span', { class: 'ask-heard-ico' }, micIcon()) : null,
      h('p', { class: 'ask-text', text }));
    log.appendChild(el);
    if (o.via === 'voice') log.appendChild(h('p', { class: 't-s soft ask-fix', lang: lang(), text: L('askHeardFix') }));
    scrollToNew(el);
    return el;
  }
  function addHemy(text, o) {
    o = o || {};
    const el = h('div', { class: 'ask-msg hemy' + (o.cls ? ' ' + o.cls : ''), lang: o.lang || lang() },
      h('span', { class: 'ask-who', text: L('askHemy') }),
      h('p', { class: 'ask-text answer' + (o.cls === 'confirm' ? ' confirmation' : '') }, numify(nbspLast(text))));
    if (o.extra) add(el, o.extra);
    log.appendChild(el);
    scrollToNew(el);
    return el;
  }
  function addThinking() {
    const txt = h('p', { class: 'ask-text answer soft', text: L('oneMoment') });
    const el = h('div', { class: 'ask-msg hemy thinking', lang: lang() },
      h('span', { class: 'ask-who', text: L('askHemy') }),
      h('span', { class: 'ask-dots', 'aria-hidden': 'true' }, h('i'), h('i'), h('i')), txt);
    log.appendChild(el);
    scrollToNew(el);
    const slow = later(() => { txt.textContent = L('askSlow'); }, SLOW_MS);
    return { el, done() { clearTimeout(slow); el.remove(); } };
  }

  // ---------------------------------------------------------------------------------------------- asking
  function sendTyped() {
    const text = input.value.trim();
    if (!text || S.busy || S.ended || S.closed) return;
    send(text, { via: 'text' });
  }
  async function send(text, o) {
    o = o || {};
    text = String(text || '').replace(/\s+/g, ' ').trim().slice(0, TEXT_MAX);
    if (!text || S.busy || S.ended || S.closed) return;
    stopSpeaking();
    if (S.voice && (S.voice.state === 'listening' || S.voice.state === 'opening')) { S.turnOpen = false; try { S.voice.cancel(); } catch (e) { /* ignore */ } }
    closeSheet();
    if (o.via !== 'voice') say('');
    if (input.value.trim() === text) input.value = '';
    // a fine pointer (a laptop) keeps the caret in the field; a touch screen drops the keyboard so the answer can be read
    if (!(typeof matchMedia === 'function' && matchMedia('(pointer: fine)').matches)) input.blur();
    intro.classList.add('used');
    S.busy = true;
    syncBar();
    activity();
    const my = ++S.seq;
    addMine(text, o);
    const think = addThinking();
    const thinkT = later(() => hemy('think'), 300);
    const c = ctxInfo();
    const body = {
      text, lang: lang(), room: c.room, context: c.context, cid: proof('ask').cid,
      history: S.turns.slice(-HISTORY_MAX).map((x) => ({ q: x.q.slice(0, HISTORY_CHARS), a: x.a.slice(0, HISTORY_CHARS) })),
      via: o.via === 'voice' ? 'voice' : 'text',
    };
    if (o.via === 'voice' && twoLetter(o.heardLang)) body.heard_lang = twoLetter(o.heardLang);
    let res = null;
    try {
      res = await Promise.race([Promise.resolve(call(ctx.api && ctx.api.ask, body)), new Promise((r) => setTimeout(() => r(null), askTimeout))]);
    } catch (e) { res = null; }
    if (my !== S.seq || S.closed) return;   // the view was closed meanwhile: nothing more happens here
    clearTimeout(thinkT);
    think.done();
    S.busy = false;
    activity();
    if (res && res.start === 'lost_key') { S.ended = true; syncBar(); call(ctx.startLostKey); return; }
    const answer = res && typeof res.answer === 'string' ? res.answer.trim() : '';
    if (res && res.end === true) { finish(answer || L('askBye'), twoLetter(res.lang)); return; }
    if (!answer) { failed(text, o); return; }
    const alang = twoLetter(res.lang) || lang();
    S.turns.push({ q: text, a: answer });
    if (S.turns.length > 8) S.turns.splice(0, S.turns.length - 8);
    const acts = (Array.isArray(res.actions) ? res.actions : [])
      .filter((a) => a && typeof a === 'object' && REQUEST_KINDS.indexOf(a.kind) >= 0).slice(0, 3);
    let box = null;
    if (acts.length) {
      box = h('div', { class: 'ask-acts acts' });
      acts.forEach((ac) => box.appendChild(h('button', { class: 'btn ask-act', type: 'button', onclick: () => { tapFx(); openRequest(ac, box); } }, actLabel(ac))));
    }
    const offer = offerBox(res.offer, alang);
    addHemy(answer, { lang: alang, extra: [box, offer] });
    syncBar();
    hemy('say');
    speak(answer, alang);
  }
  // B2/B3 (addendum, 5 Dec): `offer` under an answer. "lost_key": the lost-key flow at the room number, exactly as
  // start = "lost_key"; "call": the night manager is alerted (POST /api/assistant/call), only when the catalog says
  // call: true (otherwise no such button exists and the answer is as before).
  const callOn = () => !!(S.cat && S.cat.call === true) && !!ctx.api && typeof ctx.api.call === 'function';
  function offerBox(offer, olang) {
    const cl = convLang(olang);
    const list = Array.isArray(offer) ? offer : [];
    const box = h('div', { class: 'ask-acts ask-offer' });
    if (list.indexOf('lost_key') >= 0) {
      box.appendChild(h('button', { class: 'btn primary ask-off-lk', type: 'button', onclick: () => {
        if (S.closed || S.busy || S.ended) return;
        tapFx(); S.ended = true; syncBar(); call(ctx.startLostKey);
      } }, CL('offLostKey', cl)));
    }
    if (list.indexOf('call') >= 0 && callOn()) box.appendChild(callButton(cl));
    return box.children.length ? box : null;
  }
  function callButton(clang) {
    const cl = convLang(clang);   // no language given (the failure line): the screen's
    const b = h('button', { class: 'btn ask-call', type: 'button', disabled: S.called, lang: cl }, CL('offCall', cl));
    b.addEventListener('click', async () => {
      if (S.closed || S.called || b.disabled) return;
      S.called = true;   // one alert per tap: every call button of this view stays off while it runs and afterwards
      $$('.ask-call', host).forEach((x) => { x.disabled = true; });
      tapFx(); stopSpeaking(); activity();
      let r = null;
      try { r = await Promise.race([Promise.resolve(call(ctx.api.call, { lang: lang() })), new Promise((res) => setTimeout(() => res(null), askTimeout))]); } catch (e) { r = null; }
      if (S.closed) return;
      activity();
      const num = ((r && typeof r.number === 'string' && r.number) || ctx.nightNumber || '+41 61 555 01 23').replace(/ /g, '\u00a0');   // the number never breaks
      if (r && r.ok === true) {
        addHemy(CL('callSent', cl), { cls: 'call-sent', lang: cl });
        hemy('reassure');
        speak(CL('callSent', cl), cl);
        // the guest waits here: the screen does not go idle meanwhile; after wait_s the number is added
        const ws = Math.max(1, Math.min(900, Number(r.wait_s) > 0 ? Number(r.wait_s) : 120));
        const t0 = Date.now();
        const keep = () => { if (Date.now() - t0 < ws * 1000) { activity(); later(keep, 10000); } };
        later(keep, 10000);
        later(() => { addHemy(CL('callLater', cl, { num }), { cls: 'call-later', lang: cl }); }, ws * 1000);
      } else {
        addHemy(CL('callFail', cl, { num }), { cls: 'fail call-fail', lang: cl });
        hemy('reassure');
      }
    });
    return b;
  }
  function failed(text, o) {
    const night = !!call(ctx.night);
    const line = night ? L('askFailNight', { num: ctx.nightNumber || '+41 61 555 01 23' }) : L('askFailDay');
    const again = h('button', { class: 'btn ask-retry', type: 'button' }, L('askRetry'));
    const el = addHemy(line, { cls: 'fail', extra: h('div', { class: 'ask-acts' }, again, night && callOn() ? callButton() : null) });
    again.addEventListener('click', () => { if (S.busy || S.ended) return; tapFx(); el.remove(); send(text, o); });
    syncBar();
    hemy('reassure');
    speak(line, lang());
  }
  function finish(text, alang) {
    S.ended = true;
    say('');
    addHemy(text, { cls: 'bye', lang: alang || lang() });
    syncBar();
    hemy('goodbye');
    later(leave, endMs);
  }
  function leave() {
    if (S.closed) return;
    const fn = ctx.home;
    close();
    call(fn);
  }

  // "Order a taxi · 06:15 · airport": the action, then the time, then the rest of the detail (as kiosk.js actLabel)
  function splitDetail(d) {
    d = String(d || '').trim();
    const m = /\b(\d{1,2})[:.](\d{2})\b/.exec(d);
    const time = m ? pad2(m[1]) + ':' + m[2] : '';
    const rest = (m ? d.replace(m[0], ' ') : d).replace(/^[\s,;:.·-]+|[\s,;:.·-]+$/g, '').replace(/\s+/g, ' ');
    return { time, rest };
  }
  function actLabel(ac) {
    const p = splitDetail(ac.detail);
    return [baseT('act_' + ac.kind, lang(), { detail: '' }).trim(), p.time, p.rest].filter(Boolean).join(' · ');
  }

  // ---------------------------------------------------------------------------------------------- the microphone
  function block(kind, tell) {
    S.blocked = kind;
    if (tell !== false) call(ctx.voice && ctx.voice.report, kind);
    say(L(kind === 'denied' ? 'askVoiceDenied' : 'askNoMic'));
    syncBar();
  }
  // heard_lang of a /listen answer: voice.js heardLang() when the page gives it, else the same rule here (two letters,
  // or null when the service was not sure: the server then reads the language from the text)
  function heardLangOf(r) {
    const f = ctx.voice && ctx.voice.heardLang;
    if (typeof f === 'function') return strictTwo(call(f, r));
    if (!r || typeof r !== 'object' || !r.transcript) return null;
    if (Object.prototype.hasOwnProperty.call(r, 'transcript_lang')) return strictTwo(r.transcript_lang);
    return Number(r.confidence) >= 0.9 && Number(r.speech_ms) >= 2000 ? strictTwo(r.lang) : null;
  }
  function ensureVoice() {
    if (S.voice || S.closed || !ctx.voice) return S.voice;
    const v = call(ctx.voice.create, {
      base: '/api/voice', uiLang: () => lang(), uiSource: () => call(ctx.voice.source) || 'default',
      maxMs: LISTEN.maxMs, silenceMs: LISTEN.silenceMs,
    });
    if (!v || typeof v.on !== 'function') return null;
    S.voice = v;
    const on = (n, fn) => { const off = v.on(n, fn); if (typeof off === 'function') S.voiceOff.push(off); };
    on('listening', (e) => {
      if (S.closed || !S.turnOpen) return;
      if (e && e.on) { micUi('listening'); say(L('micListening')); hemy('listen'); return; }
      if (e && e.why === 'cancel') { S.turnOpen = false; micUi('idle'); say(''); return; }
      if (v.state === 'sending') { micUi('sending'); say(L('oneMoment')); hemy('think'); return; }
      S.turnOpen = false; micUi('idle'); say(L('askHeardNone')); hemy('listen');   // nothing was captured
    });
    on('level', (e) => { if (!S.turnOpen || REDUCED || !ring) return; ring.style.transform = 'scale(' + (1 + Math.min(1, (e && e.level) || 0) * 0.5).toFixed(3) + ')'; });
    on('result', (r) => {
      if (S.closed || !S.turnOpen) return;
      S.turnOpen = false;
      micUi('idle');
      activity();
      const text = String((r && r.transcript) || '').replace(/\s+/g, ' ').trim().slice(0, TEXT_MAX);
      if (!text) { say(L('askHeardNone')); hemy('listen'); return; }
      say('');
      send(text, { via: 'voice', heardLang: heardLangOf(r) });   // a question never changes the screen language (R1)
    });
    on('error', (e) => {
      const code = (e && e.code) || 'network';
      if (S.closed || !S.turnOpen) return;   // speech (tts) failures are silent: the text is on screen
      S.turnOpen = false;
      micUi('idle');
      hemy('listen');
      if (code === 'no_mic' || code === 'insecure_context' || code === 'no_audio') { block('nomic'); return; }
      if (code === 'permission_denied') { block('denied'); return; }
      if (code === 'too_long') { say(L('askTooLong')); return; }
      if (code === 'bad_audio' || code === 'interrupted') { say(L('askHeardNone')); return; }
      say(L('askVoiceDown'));   // voice_offline, busy, network, wiring codes: the microphone stays (R11)
    });
    on('speaking', (e) => { if (!S.closed) hemy(e && e.on ? 'speaking' : 'quiet'); });
    return v;
  }
  function onMic() {
    if (S.closed || S.ended) return;
    if (S.blocked) { say(L(S.blocked === 'denied' ? 'askVoiceDenied' : 'askNoMic')); return; }
    const v = ensureVoice();
    if (!v) { block('nomic'); return; }
    if (S.turnOpen && (v.state === 'listening' || v.state === 'opening')) { tapFx(); v.stop(); return; }   // a tap ends the turn
    if (S.busy || v.state === 'sending' || S.turnOpen) return;
    tapFx();
    closeSheet();
    stopSpeaking();
    S.turnOpen = true;
    say('');
    activity();
    try {
      const p = v.start({ silenceMs: LISTEN.silenceMs, maxMs: LISTEN.maxMs, decode: LISTEN.decode });   // inside the tap: the permission prompt
      if (p && p.catch) p.catch(() => {});
    } catch (e) { S.turnOpen = false; say(L('askVoiceDown')); }
  }

  // ---------------------------------------------------------------------------------------------- speech (R8)
  function speechText(text, room2) {
    let s = String(text || '');
    [ctxInfo().room, room2].forEach((room) => { if (room) s = s.split(String(room)).join(''); });
    // never a room number: "room 204", "Zimmer 204", "chambre 204", "camera 204" lose the number
    s = s.replace(/\b(room|zimmer|chambre|camera|stanza)(\s*(nr\.?|no\.?|n°|number|nummer|numéro|numero))?\s*\d{2,5}\b/gi, '$1');
    return s.replace(/•+/g, '').replace(/\s+/g, ' ').trim();
  }
  function speak(text, alang, room2) {
    // 5 Dec: spoken in the answer's own language (also ru, uk); the speech route says when it has no voice for it,
    // and speak() then stays silent
    if (S.closed || !call(ctx.speakOn) || !/^[a-z]{2,3}$/.test(String(alang || ''))) return;
    const s = speechText(text, room2);
    if (!s) return;
    if (typeof ctx.speak === 'function') {   // the page's own speech object
      try { const p = ctx.speak(s, alang); if (p && p.catch) p.catch(() => {}); } catch (e) { /* speech never blocks the screen */ }
      return;
    }
    const v = ensureVoice();
    if (!v || typeof v.speak !== 'function') return;
    try { const p = v.speak(s, alang); if (p && p.catch) p.catch(() => {}); } catch (e) { /* speech never blocks the screen */ }
  }
  function stopSpeaking() {
    if (typeof ctx.stopSpeaking === 'function') call(ctx.stopSpeaking);
    if (!S.voice) return;
    try { S.voice.stopSpeaking(); } catch (e) { /* ignore */ }
  }

  // ---------------------------------------------------------------------------------------------- requests (T1, R13)
  function hotelNow() { const n = Number(call(ctx.hotelNow)); if (n > 0) return n; const d = new Date(); return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds()); }
  function dayIso(off) { const d = new Date(hotelNow() + off * 864e5); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
  function nowHM() { const d = new Date(hotelNow()); return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
  function plusMin(hm, min) { const p = hm.split(':'); const x = Math.min(1439, +p[0] * 60 + +p[1] + min); return pad2(Math.floor(x / 60)) + ':' + pad2(x % 60); }
  function dayLabel(off) { return off === 0 ? L('reqToday') : off === 1 ? L('reqTomorrow') : shortDate(dayIso(off), lang()); }
  // the next six half hours from the hotel clock (as kiosk.js taxiTimes); with days, today stops at midnight
  function taxiToday(wrap) {
    const d = new Date(hotelNow());
    let m = Math.ceil((d.getUTCHours() * 60 + d.getUTCMinutes() + 20) / 30) * 30;
    const out = [];
    for (let i = 0; i < 6 && (wrap || m < 1440); i++, m += 30) { const x = m % 1440; out.push(pad2(Math.floor(x / 60)) + ':' + pad2(x % 60)); }
    return out;
  }
  function roomMax() { const n = Number(S.cat && S.cat.room_digits_max); return n >= 1 && n <= 6 ? Math.floor(n) : 3; }
  function closeSheet() {
    if (!S.sheet) return;
    S.sheet.remove();
    S.sheet = null;
    work.classList.remove('ask-sheet-open');
  }
  function openRequest(ac, box) {
    if (S.busy || S.ended || S.closed) return;
    stopSpeaking();
    closeSheet();
    const timed = Object.prototype.hasOwnProperty.call(TIMES, ac.kind);
    const dayOk = timed && !!(S.cat && S.cat.request_day === true);
    const det = splitDetail(ac.detail);
    const room0 = ctxInfo().room;
    const R = { kind: ac.kind, day: 0, time: null, digits: [], step: timed ? 'when' : 'room' };
    if (!timed && room0) { submit(R, room0, ac, det, box); return; }   // nothing to choose: as kiosk.js did with a room
    const sheet = h('div', { class: 'ask-sheet', role: 'dialog', 'aria-label': actLabel(ac) });
    S.sheet = sheet;
    work.classList.add('ask-sheet-open');
    work.appendChild(sheet);
    const title = baseT('act_' + ac.kind, lang(), { detail: '' }).trim();
    const timesFor = (off) => {
      const list = TIMES[ac.kind] ? TIMES[ac.kind].slice() : off === 0 ? taxiToday(!dayOk) : TAXI_LATER.slice();
      if (det.time && list.indexOf(det.time) < 0) { list.push(det.time); list.sort(); }   // the time the guest named
      return list;
    };
    const past = (off, tm) => dayOk && off === 0 && tm <= plusMin(nowHM(), 10);
    if (dayOk) {   // the first day that still has a time
      for (let off = 0; off <= 6; off++) { if (timesFor(off).some((tm) => !past(off, tm))) { R.day = off; break; } }
    }
    const draw = () => {
      sheet.textContent = '';
      sheet.appendChild(h('h2', { class: 't-l head ask-sheet-h', text: title }));
      if (R.step === 'when') {
        sheet.appendChild(h('p', { class: 't-m soft ask-sheet-p', text: L('reqWhenH') }));
        if (dayOk) {
          sheet.appendChild(h('p', { class: 't-s soft ask-lab', text: L('reqDayL') }));
          const days = h('div', { class: 'ask-days' });
          for (let off = 0; off <= 6; off++) {
            const o = off;
            days.appendChild(h('button', {
              class: 'choice ask-day' + (o === R.day ? ' on' : ''), type: 'button', 'aria-pressed': o === R.day ? 'true' : 'false', 'data-day': dayIso(o),
              onclick: () => { tapFx(); R.day = o; draw(); },
            }, dayLabel(o)));
          }
          sheet.appendChild(days);
          sheet.appendChild(h('p', { class: 't-s soft ask-lab', text: L('reqTimeL') }));
        }
        const list = timesFor(R.day);
        const grid = h('div', { class: 'ask-times' });
        let open = 0;
        list.forEach((tm) => {
          const gone = past(R.day, tm);
          if (!gone) open++;
          grid.appendChild(h('button', {
            class: 'key ask-time' + (det.time === tm ? ' hint' : ''), type: 'button', disabled: gone, 'data-time': tm,
            onclick: () => { tapFx(); R.time = tm; if (room0) submit(R, room0, ac, det, box, dayOk); else { R.step = 'room'; draw(); } },
          }, h('span', { class: 'n', text: tm })));
        });
        sheet.appendChild(grid);
        if (!open) sheet.appendChild(h('p', { class: 't-s soft ask-note', text: L('reqNoTimes') }));
        sheet.appendChild(h('div', { class: 'row ask-sheet-row' }, h('button', { class: 'btn', type: 'button', onclick: () => { tapFx(); closeSheet(); } }, L('back'))));
      } else {
        const max = roomMax();
        const min = Math.min(3, max);
        sheet.appendChild(h('p', { class: 't-m soft ask-sheet-p', text: L('reqRoomH') + ' ' + L('reqRoomP') }));
        const dots = h('div', { class: 'ask-dots-row', 'aria-label': baseT('room', lang()) + ' ' + R.digits.length + '/' + max });
        for (let i = 0; i < max; i++) dots.appendChild(h('i', { class: 'ask-dot' + (i < R.digits.length ? ' on' : '') }));
        sheet.appendChild(dots);
        const pad = h('div', { class: 'ask-pad' });
        const go = h('button', { class: 'key word go ask-go', type: 'button', disabled: R.digits.length < min }, L('send'));
        const press = (d) => { if (R.digits.length >= max) return; tapFx(); R.digits.push(d); draw(); };
        for (let d = 1; d <= 9; d++) { const x = String(d); pad.appendChild(h('button', { class: 'key ask-key', type: 'button', disabled: R.digits.length >= max, onclick: () => press(x) }, h('span', { class: 'n', text: x }))); }
        pad.appendChild(h('button', { class: 'key word ask-del', type: 'button', disabled: !R.digits.length, onclick: () => { tapFx(); R.digits.pop(); draw(); } }, L('delete')));
        pad.appendChild(h('button', { class: 'key ask-key', type: 'button', disabled: R.digits.length >= max, onclick: () => press('0') }, h('span', { class: 'n', text: '0' })));
        go.addEventListener('click', () => { if (R.digits.length < min) return; tapFx(); submit(R, R.digits.join(''), ac, det, box, dayOk); });
        pad.appendChild(go);
        sheet.appendChild(pad);
        sheet.appendChild(h('div', { class: 'row ask-sheet-row' }, h('button', { class: 'btn', type: 'button', onclick: () => { tapFx(); if (timed) { R.step = 'when'; R.digits = []; draw(); } else closeSheet(); } }, L('back'))));
      }
      sheet.scrollTop = 0;
    };
    draw();
  }
  async function submit(R, room, ac, det, box, dayOk) {
    if (S.busy || S.closed) return;
    S.busy = true;
    syncBar();
    if (S.sheet) S.sheet.classList.add('ask-sending');
    const p = proof('request');
    const detail = R.time ? [R.time, det.rest].filter(Boolean).join(' ').slice(0, 60) : String(ac.detail || '').slice(0, 60);
    const body = { room, kind: ac.kind, detail, lang: lang(), cid: p.cid, via: p.via };
    if (dayOk && R.time) body.day = dayIso(R.day);
    const my = S.seq;
    const tt = later(() => hemy('think'), 300);
    let r = null;
    let failedReq = false;
    try { r = await Promise.race([Promise.resolve(call(ctx.api && ctx.api.request, body)), new Promise((res) => setTimeout(() => res(null), askTimeout))]); } catch (e) { r = null; }
    if (S.closed || my !== S.seq) return;
    clearTimeout(tt);
    S.busy = false;
    closeSheet();
    activity();
    if (!r) failedReq = true;
    if (box && box.parentNode) box.remove();   // the offer is used: its buttons go (as kiosk.js replaced them)
    if (failedReq) {
      addHemy(baseT('actionFailed', lang()), { cls: 'fail' });
      hemy('reassure');
    } else {
      // the day and time under the reply: always with a day; without one only when the reply does not say the time
      const showWhen = R.time && (dayOk || String(r.confirmation || '').indexOf(R.time) < 0);
      const when = showWhen ? h('p',{ class: 't-s soft ask-when' }, numify(L('reqWhen', { day: dayOk ? dayLabel(R.day) : '', time: R.time }).replace(/^, /, ''))) : null;
      addHemy(String(r.confirmation || 'OK'), { cls: 'confirm', extra: when });
      hemy('happy');
      speak(String(r.confirmation || ''), lang(), room);
    }
    syncBar();
  }

  // ---------------------------------------------------------------------------------------------- a phone keyboard (R12)
  // When the on-screen keyboard takes part of the screen, the view takes the visible part only, so the field, the send
  // button and the newest message stay in view (Chrome 106 on Android shrinks the window; later Chrome and iOS shrink
  // only the visual viewport). kiosk.js freezes --h while a field has focus, so the height comes from here.
  const vv = typeof window !== 'undefined' ? window.visualViewport : null;
  function fitKeyboard() {
    if (S.closed) return;
    const a = document.activeElement;
    const focused = !!(a && host.contains(a) && a.tagName === 'INPUT');
    const vh = vv ? vv.height : innerHeight;
    const full = Math.max(innerHeight, parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--h')) || 0);
    const open = focused && vh < full - 80;
    if (open) {
      host.style.height = Math.round(vh) + 'px';
      host.style.top = Math.round(vv ? vv.offsetTop : 0) + 'px';
    } else { host.style.height = ''; host.style.top = ''; }
    if (open !== S.kb) {
      S.kb = open;
      host.classList.toggle('kb-open', open);
      const small = open && vh < 520;
      host.classList.toggle('kb-small', small);
      hemy(small ? 'hide' : 'show');
    }
    host.classList.toggle('kb-tiny', open && vh < 280);   // a phone on its side: the head goes too, Done returns with the keyboard's close
    if (open) log.scrollTop = log.scrollHeight;
  }
  let kbT = 0;
  const kbSoon = () => { clearTimeout(kbT); fitKeyboard(); kbT = setTimeout(fitKeyboard, 350); };
  input.addEventListener('focus', kbSoon);
  input.addEventListener('blur', () => setTimeout(fitKeyboard, 50));
  if (vv) { vv.addEventListener('resize', fitKeyboard); vv.addEventListener('scroll', fitKeyboard); }
  addEventListener('resize', fitKeyboard);

  // ---------------------------------------------------------------------------------------------- close
  function close() {
    if (S.closed) return;
    S.closed = true;
    S.seq++;
    S.timers.forEach((id) => clearTimeout(id));
    S.timers = [];
    clearTimeout(kbT);
    if (vv) { vv.removeEventListener('resize', fitKeyboard); vv.removeEventListener('scroll', fitKeyboard); }
    removeEventListener('resize', fitKeyboard);
    host.removeEventListener('pointerdown', onDown, true);
    if (S.kb) hemy('show');
    const v = S.voice;
    S.voice = null;
    S.voiceOff.forEach((off) => { try { off(); } catch (e) { /* ignore */ } });
    S.voiceOff = [];
    if (typeof ctx.stopSpeaking === 'function') call(ctx.stopSpeaking);
    if (v) { try { v.stopSpeaking(); } catch (e) { /* ignore */ } try { v.end(); } catch (e) { /* ignore */ } }
    S.turns = [];        // the conversation is forgotten (R2)
    S.turnOpen = false;
    input.value = '';
    $$('.ask-msg, .ask-fix', log).forEach((x) => x.remove());
    S.sheet = null;
  }

  syncBar();
  // a question asked on the home screen goes at once (after the host has put the section on the stage)
  const first = ctx.first;
  if (first) {
    const f = typeof first === 'string' ? { text: first, via: 'text' } : first;
    setTimeout(() => { if (!S.closed && f && f.text) send(f.text, { via: f.via === 'voice' ? 'voice' : 'text', heardLang: f.heardLang || f.heard_lang }); }, 0);
  }
  return { close };
}
function $$(sel, el) { return Array.prototype.slice.call(el.querySelectorAll(sel)); }
