// Slide 4 · 01:08, behind the screen · Apertus is the night porter; code holds the key.   (demo-how builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 4. One large key card split down the middle: the left half (night red) is what Apertus does
// in her session, the right half (paper) is what code does; between them the card slot, where Hemy sits and through
// which only two things ever cross: "the option she meant" and "hand over to a human". At the bottom of the code half,
// the outcome ladder (three kiosk key cards) with Helbling's words. Under the card the rule line; top right the one
// measured line.
//
// Present: the card is complete and readable at rest; nothing depends on the motion.
//   - On entry the rows light from REAL porter events (job name and ms, never content):
//       backend up: the last session in the deck's event buffer (the one just run on slide 3), then any new session live;
//       no backend: assets/demo-how/session.json, a real kiosk session recorded Fri 19:44 with Apertus v1.5 8B (Q4_K_M,
//       llama.cpp on the laptop GPU) by record_demo.mjs, the minibar answer typed ("Rivella, glaub ich"). Badge: Replay.
//     The run is re-timed to one event every 0.42 s (about 11 s), so the badge says "sped up"; the ms shown are real.
//   - Step-through (STORY P2): each next press holds one row lit, Apertus rows first (Hemy in `think`), then code's rows
//     (Hemy `idle`); the last code row lights the ladder. After the last row the next press leaves the slide.
//     Entered backwards: at rest, the previous press walks back through the rows. P plays the session again.
//     Reduced motion: no sped-up replay on entry (the badge and the step-through stay; P plays it on request).
// Print:   the split card with all rows, Hemy, the slot and its two tokens, the ladder, the rule line, the measured line.
// Numbers: final assembly (Fri evening): the measured block is bound to results.json (FACTS R2, R3): typed answers
//          understood, Apertus with our checks vs exact matching without a model, and the step time. The base-model
//          76.3% (G8) and the "tuned: pending" box left the slide: the fine-tune has no result, so it is not shown.
//          Four rows a side; four tokens cross the slot, as porter.py allows (a listed question, the option she meant,
//          skip a topic, hand over); only the issued outcome lights; "Night manager", as on the robot screen (fix pass, Sat 03:00).

export const key = 'porter';
export const title = 'Apertus is the night porter; code holds the key.';
export const corner = '01:08 · behind the screen';
export const palette = 'night';
export const layout = 'full';
export const seconds = [35, 40];
export const facts = ['E10', 'H1', 'H2', 'H3', 'H4', 'H6', 'B9', 'R2', 'R3'];
export const css = true;
export const notes = `- "Behind that screen, Apertus does the conversation. It picks the next question from the list code allows, asks it in her language, understands a messy typed answer, and hears manipulation and hands over to a person."
- "Code does the arithmetic: weights from the hotel's own data, a bar fixed in advance, a cap on every try. And that's Helbling's own idea: if it's not so good, limit the actions. A key until checkout, a key until 7 with a 'Was this you?' notice, or the night manager: the hotel's person on call, by phone."
- "Apertus asks. Code decides. A human says no."
- The measured line (R2): "Typed answers understood, in nine languages: 138 of 164 with Apertus and our checks, 60 of 164 by exact matching without a model. Our own cases, written by an AI, not blind." Typed, not spoken: no voice path was tested.
- The speed (R3): "the next question follows her tap after about 1.4 seconds, median of 25 steps on the laptop GPU."
- Only four things cross the slot from Apertus to code: a question from code's list, the option she meant (she confirms it by tap), skip a topic, hand over to a person. None of them can raise an outcome (H6).
- Keys: next lights one row at a time (Apertus rows with Hemy thinking, then code's rows, the last one with the outcome this session got); after the last row, next leaves the slide. P plays the session again.
- On entry the rows light from the real porter events of the session just run (job name and milliseconds only), sped up. Without the backend they come from our recorded kiosk session (Fri 19:44, Apertus 8B on the laptop), and the badge says Replay.
- 7 min adds:
  - "Every Apertus output is checked by code before the guest sees it: a question must come from the allowed list, a reworded message may lose no fact and add no number. If it fails, a fixed text is shown." (porter.py say_ok; engine fallbacks)
  - The trade-off: three failed tries in one hotel night stop self-service for the whole hotel until morning (config.py GLOBAL_FAILED_LOCK = 3). It stops guessing at scale; the price is that three strangers can send everyone to the night manager that night.
  - Fine-tuning (R8, slide 8's Fine-tune tab): one LoRA run on our synthetic data. On our own held-out rows the listener went from 117 to 130 of 150; on 124 typed answers written by another agent, 107 against 108 (no measurable gain), and harmless texts sent to a person rose from 7 to 17 of 91. Not deployed: the guest server runs base Apertus. Never say "tuned" or "better" about the product.
- If asked "does the model decide?" (Q4): no. Apertus returns one of the option letters (or none), a question id from the allowed list, or a hand-over; code turns answers into evidence (H1), stops at fixed bars (H2) and caps every try (H4). Apertus can only lower an outcome, never raise one (H6).
- What Apertus sees: it is never told which option is right; only its question choice sees anything from the stay record (editor, claims_ok). Never say "Apertus never sees the answers".
- Careful: the question texts are written templates; Apertus phrases from them and code checks the result. Never say Apertus "translates the questions". Never call code "the AI".`;

// ---------------------------------------------------------------------------------------------------------- content
// Apertus's jobs (porter.py): the rows light on `porter` events with these job names. Greeting, explaining and the
// morning report still light the nearest row; they are said, not shown (slide 10 has the report).
const APERTUS = [
  { jobs: ['choose', 'say:first'], text: 'Picks a question code allows' },
  { jobs: ['phrase'], text: 'Asks it in her language' },
  { jobs: ['label'], text: 'Understands “Rivella, glaub ich”' },
  { jobs: ['screen', 'say:later', 'report'], text: 'Hears “I’m the manager”, hands over' },
];
// Code's jobs (engine.py, questions.py, config.py): the rows light on these SSE events.
const CODE = [
  { text: 'Lists the questions her stay allows' },
  { text: 'Weighs answers by tonight’s guests' },
  { text: 'Stops at a fixed bar, caps every try' },
  { text: 'Issues the key' },
];
const LADDER = [
  { outcome: 'FULL', pg: 'p-key', text: 'Key until checkout' },
  { outcome: 'LIMITED', pg: 'p-key', text: 'Key until 07:00 + notice' },
  { outcome: 'HUMAN', pg: 'p-bell', text: 'Night manager' },
];
// what Apertus may hand to code (porter.py header): nothing else crosses
const TOKENS = [
  { id: 'question', text: 'a listed question' },
  { id: 'option', text: 'the option she meant' },
  { id: 'skip', text: 'skip a topic' },
  { id: 'human', text: 'hand over' },
];
// step-through: one row per press
const STEPS = [
  { ap: 0, token: 'question' }, { ap: 1 }, { ap: 2, token: 'option' }, { ap: 3, token: 'human' },
  { code: 0 }, { code: 1 }, { code: 2 }, { code: 3, ladder: true },
];

const REPLAY_URL = 'assets/demo-how/session.json';
const STEP_MS = 420;          // re-timed replay: one event every 0.42 s
const LIGHT_MS = 1000;        // how long a row stays lit in the replay
const AUTO_STEP_MS = 2400;    // ?auto=1: the step-through plays itself after the replay

// The measured block (FACTS R2, R3), read from results.json at run time; "measured tonight / pending" if a key is missing.
const LISTEN = {
  apertus: 'language_latency.metrics.listener.overall.porter.accuracy',
  plain: 'language_latency.metrics.listener.overall.replay.accuracy',
  step: 'language_latency.metrics.session.step_ms.answer_to_next_screen',
};

// ---------------------------------------------------------------------------------------------------------- helpers
function fmtMs(ms) {
  const n = Number(ms);
  if (!isFinite(n)) return '';
  return n < 1000 ? Math.round(n) + ' ms' : (n / 1000).toFixed(1) + ' s';
}
function kOfN(v) {
  if (v && typeof v === 'object' && v.k != null && v.n != null) return v.k + ' of ' + v.n;
  return null;
}
function pct0(v) {
  if (v && typeof v === 'object' && v.rate != null) v = v.rate;
  const n = Number(v);
  return isFinite(n) ? Math.round(n <= 1 ? n * 100 : n) + '%' : null;
}
// The measured block, top right: typed answers understood, Apertus with our checks vs exact matching; then the step time.
function measured(ctx) {
  const { h } = ctx.ui;
  const box = h('div', { class: 's4-meas', dataset: { facts: 'R2 R3' } });
  const ap = ctx.get(LISTEN.apertus);
  const pl = ctx.get(LISTEN.plain);
  const st = ctx.get(LISTEN.step);
  const num = (v, soft) => (kOfN(v)
    ? h('div', { class: 's4-meas-num n' + (soft ? ' is-soft' : ''), text: kOfN(v) })
    : h('div', { class: 's4-meas-pend' }, ctx.ui.pending()));
  const cell = (v, soft, lab) => h('div', { class: 's4-meas-cell' }, num(v, soft), h('div', { class: 's4-meas-lab', text: lab + (pct0(v) ? ' (' + pct0(v) + ')' : '') }));
  box.append(
    h('p', { class: 's4-meas-k', text: 'Typed answers understood, 9 languages · AI-written, not blind' }),
    h('div', { class: 's4-meas-row' }, cell(ap, false, 'Apertus'), cell(pl, true, 'exact matching')),
    st && st.median ? h('p', { class: 's4-meas-st', text: 'Next question ' + (st.median / 1000).toFixed(1) + ' s after her tap (median of ' + st.n + ' steps)' }) : null);
  return box;
}

// ---------------------------------------------------------------------------------------------------------- mount
export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const print = ctx.mode === 'print';
  const root = h('div', { class: 's4' });
  el.append(root);

  root.append(ctx.ui.headline({ text: 'Apertus is the night porter;\ncode holds the key.', class: 's4-hl' }));
  const meas = measured(ctx);
  root.append(meas);

  // ------------------------------------------------------------------ the split card
  const plate = () => h('i', { class: 's4-plate', 'aria-hidden': 'true' });
  const readout = h('span', { class: 's4-readout' });
  const badgeBox = h('span', { class: 's4-badge' });
  const apRows = APERTUS.map((r) => h('li', { class: 's4-row' }, plate(), h('span', { class: 's4-row-t', text: r.text })));
  const left = h('div', { class: 's4-half s4-ap' },
    h('div', { class: 's4-title' }, ctx.ui.picto('p-ask', 44), h('span', { class: 's4-title-t', text: 'Apertus asks' }), h('span', { class: 's4-now' }, badgeBox, readout)),
    h('ul', { class: 's4-rows' }, apRows));

  const hemyHost = h('div', { class: 's4-hemy' });
  const tokenEls = {};
  const slot = h('div', { class: 's4-slot' }, hemyHost, h('p', { class: 's4-slot-k', text: 'Only these cross:' }));
  TOKENS.forEach((t) => {
    const chev = svg('svg', { class: 's4-chev', viewBox: '0 0 24 24', 'aria-hidden': 'true' }, svg('path', { d: 'M8 4 L16 12 L8 20' }));
    tokenEls[t.id] = h('div', { class: 's4-token', dataset: { token: t.id } }, plate(), h('span', { class: 's4-token-t', text: t.text }), chev);
    slot.append(tokenEls[t.id]);
  });

  const codeRows = CODE.map((r) => h('li', { class: 's4-row' }, plate(), h('span', { class: 's4-row-t', text: r.text })));
  const ladder = LADDER.map((l) => h('div', { class: 's4-lcard', dataset: { outcome: l.outcome } },
    plate(), ctx.ui.picto(l.pg, 26), h('span', { class: 's4-lcard-t', text: l.text })));
  const right = h('div', { class: 's4-half s4-code' },
    h('div', { class: 's4-title' }, ctx.ui.picto('p-key', 44), h('span', { class: 's4-title-t', text: 'Code decides' })),
    h('ul', { class: 's4-rows' }, codeRows),
    h('div', { class: 's4-out' },
      h('div', { class: 's4-ladder' }, ladder),
      h('p', { class: 's4-quote', dataset: { facts: 'B9' } }, h('span', { class: 's4-quote-k', text: 'Helbling:' }), h('br'), '“we may limit', h('br'), 'the actions”')));

  root.append(h('div', { class: 's4-card' }, left, slot, right));

  // ------------------------------------------------------------------ the rule line
  root.append(h('div', { class: 's4-rule' },
    h('p', { class: 's4-rule-l', text: 'Apertus asks. Code decides. A human says no.' }),
    h('p', { class: 's4-rule-s', dataset: { facts: 'H6' }, text: 'Apertus is never told which option is right, has no key function, and can only lower an outcome.' })));

  ctx.setSource([
    { text: 'Hemy’s engine and porter code', facts: ['E10', 'H1', 'H2', 'H3', 'H4', 'H6'] },
    { text: 'Helbling workshop, 28:21', facts: ['B9'] },
    { text: 'measured Fri 18:18: 164 typed answers, 25 steps, Apertus 8B on the laptop GPU', facts: ['R2', 'R3'] },
  ]);

  // ------------------------------------------------------------------ Hemy, in the slot
  let hm = null;
  let hmWant = 'idle';
  const hemySet = (s) => { if (s === hmWant && hm && hm.state === s) return; hmWant = s; if (hm && hm.setState) { try { hm.setState(s); } catch (e) { /* art missing a state */ } } };
  ctx.hemy(hemyHost, { state: hmWant, placement: 'companion' }).then((x) => {
    hm = x;
    if (hm.setNight) hm.setNight(true);
    const rig = hemyHost.querySelector('svg');
    if (rig && (print || !ctx.motion)) rig.classList.add('hm-reduced');
    hemyHost.classList.toggle('is-card', !!(hm.aspect && hm.aspect < 0.8));
    if (hm.state !== hmWant) hemySet(hmWant);
  });

  if (print) return;

  // ------------------------------------------------------------------ the reader: choose a language, see what Apertus read
  // (live deck, Sat night) Real rows of the language run (assets/demo-how/listener-cases.json, pitch/tools/sync_stage_cases.py):
  // what the guest typed, the option Apertus picked, and whether that was what she meant, failures included. It takes the
  // place of the measured block while the "Understands" row is lit, or with J; a tap on a language shows its next row.
  const LANGS = [['de', 'DE'], ['fr', 'FR'], ['it', 'IT'], ['en', 'EN'], ['gsw', 'Swiss German'], ['rm', 'Romansh'], ['es', 'ES'], ['ru', 'RU'], ['uk', 'UK']];
  const LNAME = { de: 'German', fr: 'French', it: 'Italian', en: 'English', gsw: 'Swiss German', rm: 'Romansh', es: 'Spanish', ru: 'Russian', uk: 'Ukrainian' };
  const reader = h('div', { class: 's4-reader', hidden: true, 'data-noswipe': '' });
  const chips = h('div', { class: 's4-rd-chips' });
  const said = h('span', { class: 's4-rd-said' });
  const arrow = h('span', { class: 's4-rd-arrow', text: '→' });
  const got = h('span', { class: 's4-rd-got' });
  const verdict = h('p', { class: 's4-rd-v' });
  reader.append(h('p', { class: 's4-rd-k', text: 'What Apertus read · tap a language · typed, AI-written, not blind' }), chips,
    h('p', { class: 's4-rd-case' }, said, arrow, got), verdict);
  root.append(reader);
  let cases = null;
  let rdLang = 'de';
  let rdIdx = 0;
  let rdOn = false;
  const casesP = ctx.fetchJSON('assets/demo-how/listener-cases.json').then((j) => { cases = (j && j.languages) || {}; return cases; }).catch(() => { cases = {}; return cases; });
  function drawChips() {
    chips.textContent = '';
    LANGS.forEach(([lg, lab]) => {
      if (cases && !(cases[lg] && cases[lg].length)) return;
      chips.append(h('button', { type: 'button', class: 's4-rd-chip' + (lg === rdLang ? ' is-on' : ''), text: lab,
        onclick: () => { if (lg === rdLang) rdIdx++; else { rdLang = lg; rdIdx = 0; } drawCase(true); } }));
    });
  }
  let typeTimers = [];
  function drawCase(animate) {
    drawChips();
    typeTimers.forEach(clearTimeout); typeTimers = [];
    const list = (cases && cases[rdLang]) || [];
    if (!list.length) { said.textContent = ''; got.textContent = ''; verdict.textContent = 'No rows for this language.'; return; }
    const c = list[rdIdx % list.length];
    const acc = ctx.get('language_latency.metrics.listener.by_language.' + rdLang + '.porter.accuracy');
    const accText = acc && acc.k != null ? acc.k + ' of ' + acc.n + ' understood in ' + LNAME[rdLang] : '';
    got.textContent = c.got || 'nothing (no option)';
    got.classList.toggle('is-none', !c.got);
    reader.classList.toggle('is-wrong', !c.ok);
    verdict.textContent = c.ok ? 'What she meant' + (accText ? ' · ' + accText : '') + (typeof c.ms === 'number' ? ' · ' + c.ms + ' ms' : '')
      : 'Wrong: she meant ' + (c.meant ? '“' + c.meant + '”' : '“I don’t know”') + '. Her tap must confirm it.';
    const text = '“' + c.said + '”';
    if (!animate || !ctx.motion) { said.textContent = text; return; }
    // the answer arrives as text, then becomes an option
    said.textContent = '';
    [arrow, got, verdict].forEach((x) => x.classList.add('is-wait'));
    for (let i = 1; i <= text.length; i++) typeTimers.push(setTimeout(() => { said.textContent = text.slice(0, i); }, i * 28));
    typeTimers.push(setTimeout(() => [arrow, got, verdict].forEach((x) => x.classList.remove('is-wait')), text.length * 28 + 250));
  }
  ctx.onCleanup(() => typeTimers.forEach(clearTimeout));
  function setReader(on) {
    rdOn = on == null ? !rdOn : !!on;
    reader.hidden = !rdOn;
    meas.classList.toggle('is-under', rdOn);
    if (rdOn) casesP.then(() => drawCase(true));
  }
  S4.reader = (on) => setReader(on);
  S4.nextLang = () => { const ls = LANGS.map((x) => x[0]).filter((lg) => cases && cases[lg] && cases[lg].length); rdLang = ls[(ls.indexOf(rdLang) + 1) % ls.length] || 'de'; rdIdx = 0; if (!rdOn) setReader(true); else drawCase(true); };

  // ------------------------------------------------------------------ lighting: transient (replay, live) and held (steps)
  const timers = new Map();
  const allLit = () => apRows.concat(codeRows, ladder, TOKENS.map((t) => tokenEls[t.id]));
  function unlightAll() {
    timers.forEach((t) => clearTimeout(t));
    timers.clear();
    allLit().forEach((e) => e.classList.remove('is-lit'));
  }
  function flash(elm) {
    if (!elm) return;
    elm.classList.add('is-lit');
    clearTimeout(timers.get(elm));
    timers.set(elm, setTimeout(() => { elm.classList.remove('is-lit'); timers.delete(elm); }, LIGHT_MS));
  }
  ctx.onCleanup(() => timers.forEach((t) => clearTimeout(t)));
  function cross(id, hold) {
    const t = tokenEls[id];
    if (!t) return;
    if (hold) t.classList.add('is-lit'); else flash(t);
    ctx.animate(t, [{ transform: 'translateX(-40px)', opacity: 0.25 }, { transform: 'translateX(8px)', opacity: 1, offset: 0.7 }, { transform: 'none', opacity: 1 }], { duration: 700, easing: 'cubic-bezier(.16,1,.3,1)' });
  }
  function say(text) { readout.textContent = text || ''; }
  let thinkTimer = null;
  function thinkFor(ms) {
    hemySet('think');
    clearTimeout(thinkTimer);
    thinkTimer = setTimeout(() => { if (idx < 0 || idx >= STEPS.length) hemySet('idle'); }, ms);
  }
  ctx.onCleanup(() => clearTimeout(thinkTimer));

  // ------------------------------------------------------------------ the session's events -> rows
  let idx = ctx.direction < 0 ? STEPS.length : -1;   // -1 / STEPS.length: at rest; 0..9: a step is held
  const stepping = () => idx >= 0 && idx < STEPS.length;
  let sid = null; let asked = false; let lastJob = null;
  const handlers = {
    session_started(d) { sid = d && d.sid; asked = false; lastJob = null; if (!stepping()) flash(codeRows[0]); },
    question(d) { if (d && d.sid && sid && d.sid !== sid) return; asked = true; if (!stepping()) flash(codeRows[0]); },
    evidence(d) { if (d && d.sid && sid && d.sid !== sid) return; if (!stepping()) flash(codeRows[1]); },
    decision(d) {
      if ((d && d.sid && sid && d.sid !== sid) || stepping()) return;
      flash(codeRows[2]);
      if (d && d.outcome === 'HUMAN' && lastJob === 'screen') cross('human');
      const i = LADDER.findIndex((l) => l.outcome === (d && d.outcome));
      if (i >= 0) flash(ladder[i]);
    },
    key_issued(d) {
      if ((d && d.sid && sid && d.sid !== sid) || stepping()) return;
      flash(codeRows[3]);
      const i = LADDER.findIndex((l) => l.outcome === (d && d.outcome));
      if (i >= 0) flash(ladder[i]);
    },
    porter(d) {
      if (!d) return;
      const job = String(d.job || '');
      if (d.sid && sid && d.sid !== sid) {            // a new session's greeting comes before its session_started
        if (job !== 'say') return;
        sid = d.sid; asked = false; lastJob = null;
      }
      const want = job === 'say' ? (asked ? 'say:later' : 'say:first') : job;
      lastJob = job;
      if (stepping()) return;
      const i = APERTUS.findIndex((r) => r.jobs.indexOf(want) >= 0);
      if (i >= 0) flash(apRows[i]);
      if (job === 'label' && d.ok !== false) cross('option');
      if (job === 'choose' && d.ok !== false) cross('question');
      thinkFor(LIGHT_MS);
      say(job + ' · ' + fmtMs(d.ms) + (d.ok === false ? ' · fixed text' : ''));
    },
  };

  // the last session in the deck's buffer (the one just run on slide 3), else the bundled recording
  function lastSession(list) {
    let k = -1;
    for (let i = list.length - 1; i >= 0; i--) if (list[i].event === 'session_started') { k = i; break; }
    if (k < 0) return [];
    const s = list[k].data && list[k].data.sid;
    let j = k;
    while (j > 0 && list[j - 1].data && s && list[j - 1].data.sid === s) j--;   // the greeting comes just before
    return list.slice(j).filter((e) => !(e.data && e.data.sid && s && e.data.sid !== s));
  }
  let ctl = null;
  let recorded = null;
  let session = [];               // the events in use, for the ms shown while stepping
  function setBadge(kind, text) { badgeBox.textContent = ''; if (kind) badgeBox.append(ctx.ui.badge(kind, text)); }
  async function load(playing) {
    const sped = playing ? ', sped up' : '';
    let evs = ctx.live ? lastSession(ctx.events()) : [];
    if (evs.length) { setBadge('live', 'Just now' + sped); return evs; }
    if (!recorded) recorded = ctx.fetchJSON(REPLAY_URL).then((j) => (j && Array.isArray(j.events) ? j.events : [])).catch(() => []);
    evs = await recorded;
    setBadge(evs.length ? 'replay' : null, 'Replay' + sped);
    return evs;
  }
  async function play() {
    if (ctl) ctl.stop();
    idx = -1; unlightAll(); say(''); hemySet('idle');
    session = await load(true);
    const timed = session.map((e, i) => ({ event: e.event, data: e.data, t: i * STEP_MS }));
    sid = null; asked = false; lastJob = null;
    ctl = ctx.replay(timed, handlers, { delay: 700 });
    ctl.done.then(() => ctx.after(LIGHT_MS + 400, () => { if (!stepping()) { say(''); hemySet('idle'); } if (ctx.auto) autoSteps(); }));
  }
  function autoSteps() {
    const t = ctx.every(AUTO_STEP_MS, () => { if (!stepper.next()) clearInterval(t); });
  }

  // ------------------------------------------------------------------ step-through: one row per press
  function jobMs(stepAp) {
    const jobs = APERTUS[stepAp].jobs;
    let seenQ = false;
    for (const e of session) {
      if (e.event === 'question') seenQ = true;
      if (e.event !== 'porter' || !e.data) continue;
      const j = String(e.data.job || '');
      const want = j === 'say' ? (seenQ ? 'say:later' : 'say:first') : j;
      if (jobs.indexOf(want) >= 0) return j + ' · ' + fmtMs(e.data.ms);
    }
    return '';
  }
  function apply() {
    unlightAll();
    if (!stepping()) { say(''); hemySet('idle'); setReader(false); return; }
    const st = STEPS[idx];
    setReader(st.ap === 2);
    if (st.ap != null) {
      apRows[st.ap].classList.add('is-lit');
      if (st.token) cross(st.token, true);
      hemySet('think');
      say(jobMs(st.ap));
    } else {
      codeRows[st.code].classList.add('is-lit');
      if (st.ladder) {
        const dec = session.filter((e) => e.event === 'decision' && e.data && e.data.outcome).pop();
        const want = dec ? dec.data.outcome : 'FULL';
        ladder.forEach((l, i) => { if (LADDER[i].outcome === want) l.classList.add('is-lit'); });
      }
      hemySet('idle');
      say('');
    }
  }
  const stepper = ctx.steps({
    next() {
      if (idx >= STEPS.length - 1) return false;
      if (ctl) { ctl.stop(); ctl = null; }
      idx++; apply(); return true;
    },
    prev() {
      if (idx <= -1) return false;
      if (ctl) { ctl.stop(); ctl = null; }
      idx = idx >= STEPS.length ? STEPS.length - 1 : idx - 1; apply(); return true;
    },
  });
  if (idx === STEPS.length) { load().then((evs) => { session = evs; }); }       // entered backwards: at rest, nothing plays
  else if (ctx.motion) play();
  else load().then((evs) => { session = evs; });   // reduced motion: no sped-up replay on entry (P still plays it)

  // a new session while this slide is up lights the rows live
  if (ctx.live) ctx.stream({
    session_started(d) { if (ctl) { ctl.stop(); ctl = null; } if (!stepping()) { unlightAll(); say(''); hemySet('idle'); } setBadge('live', 'Live'); handlers.session_started(d); },
    question: handlers.question, evidence: handlers.evidence, decision: handlers.decision, key_issued: handlers.key_issued, porter: handlers.porter,
  });
  S4.play = play;
  ctx.onCleanup(() => { if (ctl) ctl.stop(); S4.play = null; S4.reader = null; S4.nextLang = null; });
}

const S4 = { play: null, reader: null, nextLang: null };
export function onKey(e) {
  if ((e.key === 'p' || e.key === 'P') && S4.play) { S4.play(); return true; }
  if ((e.key === 'j' || e.key === 'J') && S4.nextLang) { S4.nextLang(); return true; }
  if (e.key === 'Escape' && S4.reader) { S4.reader(false); return true; }
  return false;
}
