// Slide 3 · 01:08 · LIVE · A few taps in her own language, and she has a key.   (open-close builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 3 (P1). Field: the evidence meter, drawn as the black key card stood on end and filling
// from the bottom, with the engine's marks on its edge (H2). Work column: the mode badge and status line, the headline,
// a mirror of Hemy's screen (question number and Apertus's phrasing; never the options, never her answers) and the
// room door with its lock light.
//
// Live (backend):  the meter follows /api/stream (CONTRACT section 9). session_started resets it, question shows the
//                  topic, evidence steps the card (labelled by topic only), porter flashes "Apertus: job · ms", decision
//                  and key_issued open the door. A session already running when the slide opens is rebuilt from the
//                  deck's event buffer; a finished one only if it reached this deck live (C clears the meter).
// No backend:      the recorded session assets/open-close/session-replay.json (a real run with Apertus v1.5 8B on the
//                  laptop GPU, Fri 19:19) plays under a REPLAY badge: Next starts it, Next again shows its end.
// Keys:            P plays the recorded session in any mode (the "same run, recorded" fallback); S seals the meter
//                  (evidence only after the decision, for impostor attempts); C clears it and waits for the next guest.
// Print:           the recorded session at its final state, door open, captioned "Recorded demo session (replay).
//                  Not a measurement." The status line says "local (127.0.0.1)".
// Numbers:         "1 in 100", "1 in 1000" (H2, H7 wording). Everything else on the slide comes from the event stream.
// Final assembly (Fri evening): the headline no longer promises a key: its second line follows the outcome ("Tonight: a
// key until checkout" / "until 07:00" / "the night manager"). The meter card reads "Evidence" and its label says code
// counts it; the marks are labelled design bars. The door turns light when a key is issued and says "Key valid until";
// it stands in for Helbling's card writer (J9). The mirror adds an English line, bands are named by topic (assets/
// qtext.js), "Night manager", as on the robot screen (the hotel's person on call; fix pass, Sat 03:00).

import { QTEXT } from '../assets/qtext.js';

export const key = 'live';
export const title = 'LIVE · A few taps in her own language. Tonight: a key.';
export const corner = '01:08';
export const palette = 'night';
export const seconds = [60, 75];
export const facts = ['H2', 'H7', 'H3', 'F4', 'G1'];
export const css = true;
export const notes = `- "[Teammate] checked in at our desk last night: took a drink from our minibar box and ordered at our bar. Tonight she is Lena. Apertus runs on this laptop."
  - Say "Wi-Fi is off" only if acceptance test 5 passed and Wi-Fi is visibly off. Otherwise say "running locally on this laptop".
- "Watch the key card fill. That's the evidence, and code counts it, not Apertus. Each answer counts by how rare it is among tonight's guests. Past the lower line she gets a key until 7; past the top line, a key until checkout." [The door turns light: key issued.]
- If the session ends at the key until 07:00: "She's in. The key works until 7, and staff check her ID at breakfast."
- If it ends with a hand-over: "That is the third outcome: Hemy sends her to the night manager, by phone, as every lockout goes today. Here is the same guest an hour ago." Press P.
- "Her screen never says right or wrong, and the beamer shows topics, never her answers. This meter is our stage view."
- "The door stands in for Helbling's card writer: peripherals are not available at the hackathon."
- If any step stalls for 10 s: "Here is the same run, recorded." Press P (the recorded session on this slide), or play the backup video.
- Never promise a full key on stage. This is a presenter rule, not a line to say. Why: with the recall we assumed, about 2 in 3 simulated genuine guests get a key (7,832 of 12,350) and 37% a full key; the rest go to the night manager (slide 8).
- The marks are design bars, not measurements: under our guessing model someone who only guesses gets past the top line 1 time in 1000 (H2, H7). Never "proven", never "at most" as a guarantee. Our best simulated guesser got a full key in 25 of 39,720 tries (slide 8). Spoken only: "at most 6 questions" (H2).
- The headline's second line follows the outcome: "Tonight: a key" (until checkout or until 07:00, the door says which) or "Tonight: a human" (the night manager).
- Keys: live, the slide follows the backend by itself. No backend: Next plays the recorded session, Next again shows its end. P = recorded session now, S = sealed (impostor attempts: the meter moves only after the decision), C = clear and wait for the next guest.
- Pre-flight: the presenting browser must be logged in as staff (open /staff?key=TOKEN once), or the live meter never moves once the hardened build is released. The pill reads Live only when /api/health says live; "Apertus not answering: fixed texts" when the model is down. Never hide it.
- With the backend, about 6 s after a live decision this slide asks for the morning report once, so Apertus has written it by slide 10. The porter line here ignores that job.
- The recorded session (Fri 19:19, Apertus v1.5 8B on the laptop GPU) carries one patched question text: the released German template of question 2 read as wrong German; the file names the patch (meta.patched).`;

// ------------------------------------------------------------------------------------------------ constants
const DEF = { full: 9.97, limited: 6.64, human: -4.32 };          // H2, config.py (log2 1000, log2 100, log2 1/20)
const TOPIC = { minibar: 'Minibar', bar: 'Bar', requests: 'Request', request: 'Request', booking: 'Booking', hemy_chat: 'Check-in chat', stay: 'Stay' };
const JOB = { choose: 'choose', phrase: 'phrase', label: 'label', screen: 'screen', say: 'say', report: 'report' };
const REPLAY_URL = 'assets/open-close/session-replay.json';
const REPLAY_SPEED = 1.25;
const CARD_W = 420;
const AREA_TOP = 98;     // the card's meter area (03-live.css .c3-area): top and height in px
const AREA_H = 535;
// The kiosk's own strings (src/web/kiosk/strings.js), loaded at mount; these are the fallbacks if it moves.
const FALLBACK_T = {
  question: ['Question {n}', 'Frage {n}', 'Question {n}', 'Domanda {n}'],
  newKeyUntil: ['New key, valid until', 'Neuer Schlüssel, gültig bis', 'Nouvelle clé, valable jusqu’à', 'Nuova chiave, valida fino alle'],
  tonightUntil: ['Tonight only, until', 'Nur heute Nacht, bis', 'Cette nuit seulement, jusqu’à', 'Solo stanotte, fino alle'],
  humanH: ['The night manager will help you.', 'Die Nachtleitung hilft Ihnen.', 'Le responsable de nuit va vous aider.', 'Il responsabile notturno La aiuterà.'],
  yourDoorV: ['Hold the card to the lock until the light turns green.', 'Halten Sie die Karte ans Schloss, bis das Licht grün wird.',
    'Tenez la carte contre la serrure jusqu’à ce que la lumière soit verte.', 'Tenga la carta contro la serratura finché la luce diventa verde.'],
};
const LIDX = { en: 0, de: 1, fr: 2, it: 3 };
const LNAME = { en: 'English', de: 'Deutsch', fr: 'Français', it: 'Italiano' };

const topicOf = (f) => TOPIC[f] || (f ? String(f).replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()) : 'Question');
const qInfo = (text) => QTEXT[String(text || '').trim()] || null;   // [English text, topic] for a template text
const HEAD1 = 'A few taps in her own';
// the line for the outcome (SCRIPT.md slide 3), shown in the presenter view when the decision arrives
const SAY = {
  FULL: 'Say: "She\'s in, with a key until checkout."',
  LIMITED: 'Say: "She\'s in. The key works until 7, and staff check her ID at breakfast."',
  HUMAN: 'Say: "That is the third outcome: Hemy has alerted the night manager, who can release a key until 7 from a phone. Here is the same guest an hour ago." Then P.',
};
const HEAD2 = { FULL: 'language. Tonight: a key.', LIMITED: 'language. Tonight: a key.', HUMAN: 'language. Tonight: a human.' };
const hhmm = (iso) => { const m = /T(\d\d):(\d\d)/.exec(String(iso || '')); return m ? m[1] + ':' + m[2] : ''; };
const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);

export function onKey(e, ctx) { return !!(ctx && ctx.__c3 && ctx.__c3.onKey(e)); }

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);

  // ---------------------------------------------------------------------------------------------- the meter (field)
  const card = ctx.ui.keycard({ w: CARD_W, class: 'c3-card', brand: 'Evidence' });
  const area = h('div', { class: 'c3-area' });
  const bandsBox = h('div', { class: 'c3-bands' });
  const negBand = h('i', { class: 'c3-neg' });
  const gridFull = h('i', { class: 'c3-gl is-full' });
  const gridLim = h('i', { class: 'c3-gl is-lim' });
  const gridStart = h('i', { class: 'c3-gl is-start' });
  const sheen = h('i', { class: 'c3-sheen' });
  area.append(gridFull, gridLim, negBand, bandsBox, gridStart);
  card.append(area, sheen);

  const markFull = h('div', { class: 'c3-mark is-full', dataset: { facts: 'H2 H7' } },
    h('div', { class: 'c3-mark-n' }, h('span', { class: 'n', text: '1 in 1000' })), h('div', { class: 'c3-mark-t', text: 'key until checkout' }));
  const markLim = h('div', { class: 'c3-mark is-lim', dataset: { facts: 'H2 H7' } },
    h('div', { class: 'c3-mark-n' }, h('span', { class: 'n', text: '1 in 100' })), h('div', { class: 'c3-mark-t', text: 'key until 07:00' }));
  const markStart = h('div', { class: 'c3-mark is-start' }, h('div', { class: 'c3-mark-t', text: 'Start' }));
  const markHuman = h('div', { class: 'c3-mark is-human', dataset: { facts: 'H2' } }, h('div', { class: 'c3-mark-t', text: 'Night manager' }));
  const ticks = ['is-full', 'is-lim', 'is-start', 'is-human'].map((c) => h('i', { class: 'c3-tick ' + c }));
  const meterLabel = h('p', { class: 'c3-meter-k', text: 'Counted by code, not by Apertus' });
  const meter = h('div', { class: 'c3-meter' }, meterLabel, card, ticks, markFull, markLim, markStart, markHuman);
  field.append(meter);

  // ---------------------------------------------------------------------------------------------- the work column
  const badgeSlot = h('div', { class: 'c3-badge' });
  const status = h('p', { class: 'c3-status' });
  const sealedTag = h('span', { class: 'c3-sealed', text: 'Sealed', hidden: true });
  work.append(h('div', { class: 'c3-top' }, badgeSlot, status, sealedTag));
  const head = ctx.ui.headline({ text: HEAD1 + '\n' + ' ' });
  work.append(head);
  // the second line follows the outcome; before a decision it stays empty (its height is kept)
  function drawHead() {
    const h1 = head.querySelector('.hl-h');
    if (!h1) return;
    const t2 = S && S.outcome ? HEAD2[S.outcome] || 'language. Tonight: \u2026' : 'language. Tonight: \u2026';   // never one word alone on the line
    h1.textContent = '';
    h1.append(h('span', { class: 'c3-h1', text: HEAD1 }), h('br'), h('span', { class: 'c3-h2', text: t2 }));
  }

  // Hemy's screen (a mirror built from the events: the question as Apertus phrased it, never the options)
  const hemyHost = h('div', { class: 'c3-hemy' });
  const qNo = h('div', { class: 'c3-qno' });
  const pills = h('div', { class: 'c3-pills' });
  const langTag = h('div', { class: 'c3-lang' });
  const qText = h('p', { class: 'c3-qtext' });
  const qGloss = h('p', { class: 'c3-gloss' });
  const keyBox = h('div', { class: 'c3-keybox', hidden: true });
  const screen = h('div', { class: 'c3-screen', 'aria-label': 'Hemy’s screen' },
    h('div', { class: 'c3-screen-field' }, hemyHost, qNo, pills),
    h('div', { class: 'c3-screen-work' }, langTag, qText, qGloss, keyBox));
  const chip = h('p', { class: 'c3-chip' });
  const caption = h('p', { class: 'c3-caption' });     // only used when the recording is missing
  const stageNote = h('p', { class: 'c3-note', text: 'Her screen never shows right or wrong; this meter is our stage view. The door stands in for Helbling’s card writer (no peripherals at the hackathon).' });
  const screenCol = h('div', { class: 'c3-screencol' }, screen, chip, caption, stageNote);

  // the room door: drawn, not a phone (she needs none)
  const led = svg('circle', { class: 'c3-led', cx: 212, cy: 172, r: 8 });
  const ring = svg('circle', { class: 'c3-ring', cx: 212, cy: 172, r: 8 });
  const doorSvg = svg('svg', { class: 'c3-door-svg', viewBox: '0 0 260 362', 'aria-hidden': 'true' },
    svg('path', { class: 'c3-frame', d: 'M8 362 V8 H252 V362' }),
    svg('rect', { class: 'c3-leaf', x: 24, y: 22, width: 212, height: 340 }),
    svg('rect', { class: 'c3-panel', x: 50, y: 112, width: 120, height: 84 }),
    svg('rect', { class: 'c3-panel', x: 50, y: 222, width: 120, height: 108 }),
    svg('rect', { class: 'c3-plate', x: 78, y: 46, width: 104, height: 42, rx: 6 }),
    svg('text', { class: 'c3-plate-t', x: 130, y: 76, 'text-anchor': 'middle' }, '•••'),
    svg('rect', { class: 'c3-reader', x: 196, y: 154, width: 32, height: 86, rx: 7 }),
    ring, led,
    svg('rect', { class: 'c3-lever', x: 150, y: 266, width: 78, height: 15, rx: 7.5 }),
    svg('circle', { class: 'c3-rose', cx: 216, cy: 273.5, r: 15 }));
  const doorState = h('div', { class: 'c3-door-state' });
  const doorBig = h('div', { class: 'c3-door-big n' });
  const doorSub = h('div', { class: 'c3-door-sub' });
  const door = h('div', { class: 'c3-door' }, doorSvg, doorState, doorBig, doorSub);
  work.append(h('div', { class: 'c3-panes' }, screenCol, door));

  ctx.setSource([{ text: 'design bars of Hemy’s stop rules (config.py), not measurements: under our guessing model, someone who only guesses gets past the top line 1 time in 1000', facts: ['H2', 'H7'] }], { label: 'Marks' });

  // ---------------------------------------------------------------------------------------------- strings
  let T = null;
  const tr = (k, lang, slots) => {
    let s = '';
    try { if (T && typeof T.t === 'function') s = T.t(k, lang, slots); } catch (e) { s = ''; }
    if (!s || s === k) { const row = FALLBACK_T[k]; s = row ? row[LIDX[lang] != null ? LIDX[lang] : 0] : ''; }
    if (slots) Object.keys(slots).forEach((x) => { s = s.split('{' + x + '}').join(String(slots[x])); });
    return s;
  };
  const tReady = import(new URL('../../kiosk/strings.js', import.meta.url).href).then((m) => { T = m; }).catch(() => { T = null; });
  ctx.wait(tReady);

  // ---------------------------------------------------------------------------------------------- Hemy in the mirror
  let hm = null;
  // print and reduced motion get loop states only (a one-shot would be caught half-played)
  const STILL = { happy: 'idle', wake: 'listen', greet: 'listen', celebrate: 'idle' };
  const still = (s) => (print || !ctx.motion ? STILL[s] || s : s);
  let hmWant = still(print ? 'happy' : 'sleep');
  const hemySet = (s) => { hmWant = still(s); if (hm && hm.setState) { try { hm.setState(hmWant); } catch (e) { /* art missing a state */ } } };
  ctx.hemy(hemyHost, { state: hmWant, placement: 'companion' }).then((x) => {
    hm = x;
    if (hm.setNight) hm.setNight(true);
    const rig = hemyHost.querySelector('svg');
    if (rig && (print || !ctx.motion)) rig.classList.add('hm-reduced');
    hemyHost.classList.toggle('is-card', !!(hm.aspect && hm.aspect < 0.8));
    if (hm.state !== hmWant) hemySet(hmWant);
  });

  // ---------------------------------------------------------------------------------------------- state and drawing
  let S = null;
  let replaying = false;      // the recorded session is playing (or has played) on this slide
  let prefetched = '';        // the session whose morning report was already asked for
  let replayCtl = null;
  let sealed = false;
  let held = [];              // evidence held back while sealed
  let chipTimer = null;
  let recorded = null;        // the bundled recording, once loaded

  const span = () => S.full - S.human;
  const pct = (b) => Math.max(0, Math.min(100, ((b - S.human) / span()) * 100));

  function fresh() {
    return { sid: null, lang: 'de', n: 0, max: 6, text: '', score: 0, stack: [], full: DEF.full, limited: DEF.limited, human: DEF.human, outcome: null, until: '', started: false };
  }
  function drawGrid() {
    gridFull.style.bottom = pct(S.full) + '%';
    gridLim.style.bottom = pct(S.limited) + '%';
    gridStart.style.bottom = pct(0) + '%';
    // the marks beside the card follow the same scale as the card's meter area
    const y = (b) => AREA_TOP + AREA_H * (1 - pct(b) / 100);
    [[markFull, ticks[0], S.full], [markLim, ticks[1], S.limited], [markStart, ticks[2], 0], [markHuman, ticks[3], S.human]].forEach(([m, t, b]) => {
      m.style.top = y(b) + 'px';
      t.style.top = y(b) + 'px';
    });
  }
  function drawBands(animateTop) {
    bandsBox.textContent = '';
    S.stack.forEach((b, i) => {
      const lo = pct(Math.max(0, b.from));
      const hi = pct(Math.min(S.full + 0.6, b.to));
      if (hi - lo <= 0.2) return;
      const band = h('div', { class: 'c3-band' });
      band.style.bottom = lo + '%';
      band.style.height = (hi - lo) + '%';
      const lbl = h('span', { class: 'c3-band-t', text: b.topic || topicOf(b.family) });
      band.append(lbl);
      if ((hi - lo) / 100 * AREA_H < 34) lbl.hidden = true;
      bandsBox.append(band);
      if (animateTop && i === S.stack.length - 1 && ctx.motion) {
        ctx.animate(band, [{ transform: 'scaleY(0)' }, { transform: 'none' }], { duration: 560, easing: 'cubic-bezier(.16,1,.3,1)' });
        ctx.animate(lbl, [{ opacity: 0 }, { opacity: 0, offset: 0.45 }, { opacity: 1 }], { duration: 560 });
      }
    });
    if (S.score < 0) {
      negBand.hidden = false;
      negBand.style.bottom = pct(Math.max(S.human, S.score)) + '%';
      negBand.style.height = (pct(0) - pct(Math.max(S.human, S.score))) + '%';
    } else negBand.hidden = true;
    markLim.classList.toggle('is-on', S.score >= S.limited - 1e-9);
    markFull.classList.toggle('is-on', S.score >= S.full - 1e-9);
    markHuman.classList.toggle('is-on', S.score <= S.human + 1e-9);
  }
  function drawPills() {
    pills.textContent = '';
    for (let i = 1; i <= S.max; i++) pills.append(h('i', { class: i <= S.n ? 'is-on' : '' }));
  }
  function drawScreen() {
    langTag.textContent = S.started ? (LNAME[S.lang] || S.lang) : '';
    qNo.textContent = S.n ? tr('question', S.lang, { n: S.n }) : '';
    drawPills();
    qGloss.textContent = !S.outcome && S.text && S.gloss ? S.gloss : '';
    qGloss.hidden = !qGloss.textContent;
    if (S.outcome) {
      // the kiosk's own door line (lk-key screen, kiosk/strings.js yourDoorV): the lock light beside turns green
      const opened = S.outcome === 'FULL' || S.outcome === 'LIMITED';
      qText.hidden = !opened;
      qText.textContent = opened ? tr('yourDoorV', S.lang) : '';
      qText.lang = S.lang;
      qText.classList.remove('is-idle');
      qText.classList.toggle('is-after', opened);
      keyBox.hidden = false;
      keyBox.textContent = '';
      if (S.outcome === 'HUMAN') {
        keyBox.append(h('p', { class: 'c3-key-h', text: tr('humanH', S.lang) }));
      } else {
        const until = S.until || (S.outcome === 'LIMITED' ? '07:00' : '11:00');
        keyBox.append(h('p', { class: 'c3-key-l', text: tr(S.outcome === 'LIMITED' ? 'tonightUntil' : 'newKeyUntil', S.lang) }),
          h('p', { class: 'c3-key-v n', text: until }));
      }
    } else {
      keyBox.hidden = true;
      qText.hidden = false;
      qText.classList.remove('is-after');
      qText.textContent = S.text ? S.text : (S.started ? '' : 'Waiting for the guest');
      qText.lang = S.text ? S.lang : 'en';
      qText.classList.toggle('is-idle', !S.text);
    }
  }
  function drawDoor() {
    const open = S.outcome === 'FULL' || S.outcome === 'LIMITED';
    door.classList.toggle('is-open', open);
    door.classList.toggle('is-human', S.outcome === 'HUMAN');
    if (open) {
      const until = S.until || (S.outcome === 'LIMITED' ? '07:00' : '11:00');
      doorState.textContent = 'Key valid until';
      doorBig.textContent = until;
      doorSub.textContent = S.released ? 'Released by the night manager; ID at breakfast' : S.outcome === 'LIMITED' ? 'Tonight only; ID at breakfast' : 'Until checkout';
    } else if (S.outcome === 'HUMAN') {
      doorState.textContent = 'Locked';
      doorBig.textContent = '';
      // the night call (docs/night/NIGHT-CALL.md): Hemy alerts; it never "calls" by voice
      doorSub.textContent = S.call === 'seen' ? 'The night manager is on it' : S.call === 'coming' ? 'The night manager is coming'
        : S.call ? 'Hemy has alerted the night manager' : 'Handed to the night manager';
    } else {
      doorState.textContent = 'Locked';
      doorBig.textContent = '';
      doorSub.textContent = 'Room •••';
    }
    drawHead();
  }
  function drawStatus() {
    badgeSlot.textContent = '';
    badgeSlot.append(ctx.ui.badge(replaying || print || !ctx.live ? 'replay' : 'auto'));
    const hl = ctx.health || {};
    const rec = print || replaying || !ctx.live;
    let first;
    let second;
    if (rec) {
      first = 'Recorded demo session (replay). Not a measurement.';
      second = (print ? 'Apertus v1.5 8B, local (127.0.0.1)' : 'Apertus v1.5 8B on this laptop') + ' · no camera, no photo';
    } else {
      if (hl.mode === 'replay') first = 'Backend in replay mode: no model';
      else if (hl.llm_ok === false) first = 'Apertus not answering: fixed texts';
      else first = 'Apertus v1.5 8B on this laptop';
      second = (typeof navigator !== 'undefined' && navigator.onLine === false ? 'Network off' : 'Network on') + ' · no camera, no photo';
    }
    status.textContent = '';
    status.append(h('span', { text: first }), h('span', { text: second }));
    sealedTag.hidden = !sealed;
  }
  function drawAll(animateTop) { drawGrid(); drawBands(animateTop); drawScreen(); drawDoor(); drawStatus(); }

  // ---------------------------------------------------------------------------------------------- event handlers
  function applyEvidence(d, live) {
    S.full = num(d.full_at, S.full); S.limited = num(d.limited_at, S.limited); S.human = num(d.human_at, S.human);
    const to = num(d.score_bits, S.score + num(d.delta_bits, 0));
    const from = S.score;
    if (to > from) S.stack.push({ family: d.family, topic: S.topic && S.family === d.family ? S.topic : null, from, to });
    else if (to < from) {
      // a step down eats the bands from the top
      while (S.stack.length && S.stack[S.stack.length - 1].from >= to) S.stack.pop();
      if (S.stack.length) S.stack[S.stack.length - 1].to = Math.min(S.stack[S.stack.length - 1].to, to);
    }
    S.score = to;
    drawGrid();
    drawBands(live && to > from);
  }
  const handlers = {
    session_started(d) {
      S = fresh();
      S.sid = d.sid || null; S.lang = d.lang || 'de'; S.max = num(d.n_max, 6); S.started = true;
      held = [];
      hemySet('wake');
      drawAll(false);
    },
    question(d) {
      if (!S.started) { S.started = true; S.sid = d.sid || S.sid; }
      S.n = num(d.n, S.n + 1); S.max = num(d.max, S.max); S.family = d.family; S.text = String(d.text || '');
      const qi = qInfo(S.text);
      S.topic = qi ? qi[1] : null;
      S.gloss = qi && S.lang !== 'en' ? qi[0] : '';
      if (hm && hm.state !== 'listen' && !print) hemySet('listen');
      if (ctx.motion && !print) {
        ctx.animate(qText, [{ opacity: 0, transform: 'translateX(24px)' }, { opacity: 1, transform: 'none' }], { duration: 460, easing: 'cubic-bezier(.16,1,.3,1)' });
        if (hm && hm.setSpeaking) { hm.setSpeaking(true); ctx.after(900, () => { if (hm) hm.setSpeaking(false); }); }
      }
      drawScreen();
    },
    evidence(d, ev) {
      if (!S.started) S.started = true;
      // Hemy reacts the same way to every answer (CONTRACT section 11): think, then listen. Never right or wrong.
      if (!print && hm && hm.play) { hemySet('think'); ctx.after(700, () => { if (!S.outcome) hemySet('listen'); }); }
      if (sealed && !print) { held.push(d); return; }
      applyEvidence(d, !!(ev && ev.at) || replaying);
    },
    decision(d) {
      if (held.length) { held.forEach((x) => applyEvidence(x, false)); held = []; }
      S.outcome = d.outcome || null;
      if (!print) ctx.presenter(SAY[S.outcome] || '');
      if (typeof d.score_bits === 'number' && Math.abs(d.score_bits - S.score) > 1e-6 && !S.stack.length) S.score = d.score_bits;
      hemySet(S.outcome === 'FULL' ? 'happy' : 'reassure');
      if (S.outcome === 'FULL' && ctx.motion) ctx.after(1400, () => { if (S.outcome === 'FULL') hemySet('idle'); });
      drawAll(false);
      if (S.outcome === 'FULL' && ctx.motion) {
        ctx.animate(sheen, [{ transform: 'translateX(-190%)' }, { transform: 'translateX(380%)' }], { duration: 900, delay: 200, easing: 'ease-in-out' });
      }
    },
    key_issued(d) {
      // after a hand-over, a key means the night manager released one until 07:00 from the staff page
      if (S.outcome === 'HUMAN') { S.released = true; S.outcome = 'LIMITED'; }
      if (d.outcome && !S.outcome) S.outcome = d.outcome;
      S.until = hhmm(d.valid_until) || S.until;
      drawScreen();
      drawDoor();
      if (ctx.motion) {
        ctx.animate(ring, [{ transform: 'scale(1)', opacity: 0.9 }, { transform: 'scale(3.4)', opacity: 0 }], { duration: 900, iterations: 3, easing: 'ease-out' });
        ctx.animate(doorState, [{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 420, easing: 'cubic-bezier(.16,1,.3,1)' });
      }
    },
    call(d) {
      if (!d || !S.started) return;
      S.call = d.state || 'calling';
      drawDoor();
      ctx.presenter(S.call === 'key' ? 'The night manager released a key until 07:00.' : 'Night call: ' + S.call + ' (the staff page decides; Hemy only alerted).');
    },
    handover(d) {
      if (!d || !S.started) return;
      if (!S.call) { S.call = 'calling'; drawDoor(); }
    },
    porter(d) {
      if (print) return;
      // only this guest's jobs: the morning report (asked for after the decision, see prefetchReport) is not hers
      if (d.job === 'report' || (d.sid && S.sid && d.sid !== S.sid)) return;
      const job = JOB[d.job] || String(d.job || 'job');
      chip.textContent = '';
      chip.append(h('b', { text: 'Apertus' }), document.createTextNode(': ' + job + (typeof d.ms === 'number' ? ' · ' + Math.round(d.ms) + ' ms' : '') + (d.ok === false ? ' · fixed text' : '')));
      chip.classList.add('is-on');
      if (chipTimer) clearTimeout(chipTimer);
      chipTimer = setTimeout(() => chip.classList.remove('is-on'), 1800);
    },
  };
  ctx.onCleanup(() => { if (chipTimer) clearTimeout(chipTimer); });
  // live events are ignored while the recorded session plays; a new live guest after it has ended takes over again
  const guard = {};
  Object.keys(handlers).forEach((k) => {
    guard[k] = (d, ev) => {
      if (replaying && k === 'session_started' && phase === 'done') { replaying = false; phase = 'idle'; replayCtl = null; }
      if (!replaying) {
        handlers[k](d, ev);
        if (k === 'decision') prefetchReport(S.sid);
      }
    };
  });

  // A live decision: ask for the morning report a few seconds later (after Apertus has written the guest's message), so
  // the first call starts Apertus writing it and slide 10 finds it ready. A plain timer on purpose: it must outlive this
  // slide. Fire and forget; the answer is not used here.
  function prefetchReport(sid) {
    const k = sid || '?';
    if (!ctx.live || prefetched === k) return;
    prefetched = k;
    setTimeout(() => { try { ctx.api('/api/staff/report', undefined, { timeoutMs: 20000 }).catch(() => {}); } catch (e) { /* no backend */ } }, 6000);
  }

  // ---------------------------------------------------------------------------------------------- modes
  S = fresh();
  drawAll(false);

  function loadRecorded() {
    if (!recorded) recorded = ctx.fetchJSON(REPLAY_URL).then((j) => (j && Array.isArray(j.events) ? j.events : [])).catch(() => []);
    return recorded;
  }
  function playRecorded(instant) {
    if (replayCtl) { try { replayCtl.stop(); } catch (e) { /* done */ } replayCtl = null; }
    replaying = true;
    S = fresh();
    hemySet('sleep');
    drawAll(false);
    return loadRecorded().then((evs) => {
      if (!evs.length) { caption.textContent = 'The recorded session is missing (' + REPLAY_URL + ').'; return; }
      replayCtl = ctx.replay(evs, handlers, instant ? { instant: true } : { speed: REPLAY_SPEED, delay: 500 });
      phase = instant ? 'done' : 'playing';
      if (replayCtl && replayCtl.done) replayCtl.done.then(() => { if (phase === 'playing') phase = 'done'; });
    });
  }
  function clearMeter() {
    if (replayCtl) { try { replayCtl.stop(); } catch (e) { /* done */ } replayCtl = null; }
    replaying = false;
    phase = 'idle';
    S = fresh();
    held = [];
    hemySet('sleep');
    drawAll(false);
  }

  let phase = 'idle';   // replay steps: idle -> playing -> done
  if (print) {
    replaying = true;
    ctx.wait(Promise.all([tReady, loadRecorded()]).then(([, evs]) => { S = fresh(); ctx.replay(evs, handlers); drawStatus(); }));
  } else if (ctx.live) {
    // rebuild a session that is running now, or one this deck saw live; otherwise wait for the next guest
    const buf = ctx.events();
    let start = -1;
    for (let i = buf.length - 1; i >= 0; i--) { if (buf[i].event === 'session_started') { start = i; break; } }
    if (start >= 0) {
      const tail = buf.slice(start);
      const decided = tail.some((e) => e.event === 'decision');
      if (!decided || tail[0].at) tail.forEach((e) => { const fn = handlers[e.event]; if (fn) fn(e.data, { at: null }); });
    }
    ctx.stream(guard);
    ctx.onLive(() => drawStatus());
  } else if (ctx.direction < 0) {
    playRecorded(true);
  } else if (ctx.auto) {
    ctx.after(1500, () => { if (phase === 'idle') playRecorded(false); });
  }
  ctx.listen(window, 'online', drawStatus);
  ctx.listen(window, 'offline', drawStatus);

  // Next: without a backend it plays the recording, then shows its end, then moves on.
  ctx.steps({
    next() {
      if (overMode) { closeOver(); return true; }   // any hand-over open: Next first goes back to the slide
      if (ctx.live && !replaying) return false;
      if (phase === 'idle') { playRecorded(false); return true; }
      if (phase === 'playing') { playRecorded(true); return true; }
      return false;
    },
    prev() {
      if (phase !== 'idle' && (replaying || !ctx.live)) { clearMeter(); return true; }
      return false;
    },
  });
  // ---------------------------------------------------------------------------------------------- hand-over (live deck, Sat night)
  // H: the real robot screen on the beamer (the kiosk at /, live and tappable, 16:10), with the meter beside it.
  // A: the audience view (/audience, needs the staff cookie) over the whole slide.
  // V: the recorded run: the real kiosk screens of the session recorded Fri 19:44 (assets/demo-how), at their own times,
  //    with the meter fed by the same session's events. Starts with one key, needs no backend, looks like H.
  // Without a backend, H and A play V instead. Escape (or the same key) goes back to the slide.
  const over = h('div', { class: 'c3-over', hidden: true, 'data-noswipe': '' });
  const overTop = h('div', { class: 'c3-over-top' });
  const overFrame = h('div', { class: 'c3-over-frame' });
  over.append(overTop, overFrame);
  work.append(over);
  const full = h('div', { class: 'c3-full', hidden: true, 'data-noswipe': '' });
  el.append(full);
  let overMode = '';
  let robotTimers = [];
  const clearRobot = () => { robotTimers.forEach(clearTimeout); robotTimers = []; };
  ctx.onCleanup(clearRobot);
  function overHead(kind, text) {
    overTop.textContent = '';
    overTop.append(ctx.ui.badge(kind), h('span', { class: 'c3-over-t', text }));
  }
  function forwardKeys(frame) {
    // a click into the kiosk moves the focus there; the clicker's keys and Escape must still reach the deck
    try {
      frame.contentWindow.addEventListener('keydown', (ev) => {
        if (ev.key === 'Escape') { ev.preventDefault(); closeOver(); }
        else if (ev.key === 'PageDown') { ev.preventDefault(); closeOver(); ctx.nav.next(); }
        else if (ev.key === 'PageUp') { ev.preventDefault(); closeOver(); }
      });
    } catch (err) { /* another origin: Escape works once the deck has the focus again */ }
  }
  function openLiveFrame(mode) {
    closeOver();
    overMode = mode;
    if (mode === 'robot') {
      overHead('auto', 'The robot screen, live: the kiosk at ' + location.host + '. Escape goes back.');
      const fr = h('iframe', { class: 'c3-kiosk', src: '/', title: 'The robot screen (kiosk)', allow: 'microphone' });
      fr.addEventListener('load', () => forwardKeys(fr));
      overFrame.append(h('div', { class: 'c3-temi' }, fr));   // the kiosk lays out at temi's 1280 x 800, scaled to the frame
      over.hidden = false;
      el.classList.add('c3-is-over');
    } else {
      const fr = h('iframe', { class: 'c3-aud', src: '/audience', title: 'Audience view' });
      fr.addEventListener('load', () => forwardKeys(fr));
      full.append(fr);
      full.hidden = false;
    }
    ctx.presenter(mode === 'robot' ? 'Robot screen on the beamer (H). Escape returns to the slide.' : 'Audience view on the beamer (A). Escape returns.');
  }
  function playRobot() {
    closeOver();
    overMode = 'recorded';
    overHead('replay', 'Recorded run, Fri 19:44, 1.3× speed: the real robot screen, Apertus v1.5 8B on this laptop. Not a measurement.');
    const img = h('img', { class: 'c3-shot', alt: '' });
    const img2 = h('img', { class: 'c3-shot', alt: '' });
    const cap = h('p', { class: 'c3-shot-cap' });
    overFrame.append(h('div', { class: 'c3-temi' }, img, img2), cap);
    over.hidden = false;
    el.classList.add('c3-is-over');
    ctx.presenter('Recorded run playing (V). Escape returns to the slide.');
    ctx.fetchJSON('assets/demo-how/session.json').then((j) => {
      if (overMode !== 'recorded') return;
      // from the home screen on (the attract loop is skipped), 1.3 times as fast: about 54 s
      const SPEED = 1.3;
      const all = (j && j.screens) || [];
      const screens = all.filter((x) => !/attract/.test(x.src || ''));
      const evs = (j && j.events) || [];
      if (!screens.length) { cap.textContent = 'The recording is missing (assets/demo-how/session.json).'; return; }
      const t0 = screens[0].t;
      let front = img;
      const showShot = (sc) => {
        const back = front === img ? img2 : img;
        back.src = ctx.url(sc.src);
        back.classList.add('is-on');
        front.classList.remove('is-on');
        front = back;
        cap.textContent = sc.label || '';
      };
      img.src = ctx.url(screens[0].src); img.classList.add('is-on'); cap.textContent = screens[0].label || '';
      const lead = -t0;
      screens.slice(1).forEach((sc) => robotTimers.push(setTimeout(() => { if (overMode === 'recorded') showShot(sc); }, (sc.t - t0) / SPEED)));
      // the meter follows the same session's events, on the same clock
      replaying = true;
      S = fresh();
      hemySet('sleep');
      drawAll(false);
      if (replayCtl) { try { replayCtl.stop(); } catch (err) { /* done */ } }
      replayCtl = ctx.replay(evs.map((e) => ({ event: e.event, data: e.data, t: (e.t + lead) / SPEED })), handlers, {});
      phase = 'playing';
      if (replayCtl && replayCtl.done) replayCtl.done.then(() => { if (phase === 'playing') phase = 'done'; });
    }).catch(() => { cap.textContent = 'The recording is missing (assets/demo-how/session.json).'; });
  }
  // fix pass, Sat 03:00: V plays the newest recorded run of the video builder when stage.sh has copied it
  // (pitch/tools/sync_stage_run.sh: pitch/video/clips/lena.webm -> assets/demo-run/run.webm, its notes -> run.json):
  // the build with the microphone, "I lost my key" and the night-manager button, full slide, with its own labels.
  // Without that clip, the Friday 19:44 screens above play as before.
  function playRun() {
    closeOver();
    overMode = 'recorded';
    ctx.presenter('Recorded run playing (V). Escape returns to the slide.');
    ctx.fetchJSON('assets/demo-run/run.json', 1500).then((j) => {
      if (overMode !== 'recorded') return;
      if (!j || !j.ok) throw new Error('no run');
      const v = h('video', { class: 'c3-aud c3-run', src: ctx.url('assets/demo-run/run.webm'), playsinline: true, preload: 'auto' });
      full.append(v);
      full.hidden = false;
      const when = /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(String(j.shot_at || ''));
      const at = when ? new Date(Date.UTC(+when[1], +when[2] - 1, +when[3], +when[4], +when[5])) : null;
      ctx.presenter('Recorded run (V): ' + (j.variant || 'run') + (at ? ', shot ' + at.toLocaleString('en-GB', { weekday: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Zurich' }) : '') + ', ' + (j.outcome || '') + '. Say "Here is the same run, recorded." Escape returns.');
      v.play().catch(() => { v.muted = true; v.play().catch(() => {}); });
    }).catch(() => { if (overMode === 'recorded') { overMode = ''; playRobot(); } });
  }
  function closeOver() {
    if (!overMode) return false;
    clearRobot();
    overFrame.textContent = '';
    full.textContent = '';
    over.hidden = true;
    full.hidden = true;
    el.classList.remove('c3-is-over');
    overMode = '';
    ctx.presenter('');
    return true;
  }
  ctx.onCleanup(() => { overFrame.textContent = ''; full.textContent = ''; });

  ctx.__c3 = {
    onKey(e) {
      const k = e.key;
      if (k === 'Escape') return closeOver();
      if (k === 'h' || k === 'H') { if (overMode === 'robot') closeOver(); else if (ctx.live) openLiveFrame('robot'); else playRun(); return true; }
      if (k === 'a' || k === 'A') { if (overMode === 'audience') closeOver(); else if (ctx.live) openLiveFrame('audience'); else playRun(); return true; }
      if (k === 'v' || k === 'V') { if (overMode === 'recorded') closeOver(); else playRun(); return true; }
      if (k === 'p' || k === 'P') { playRecorded(false); return true; }
      if (k === 's' || k === 'S') { sealed = !sealed; if (!sealed && held.length) { held.forEach((x) => applyEvidence(x, false)); held = []; } drawStatus(); return true; }
      if (k === 'c' || k === 'C') { clearMeter(); return true; }
      return false;
    },
  };
}
