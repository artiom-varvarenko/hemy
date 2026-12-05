// Slide 6 · 01:40 · Someone who shared her evening can sometimes get in.     (evidence-results builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 6 (the honest limit), with the evidence meter of slide 3 (the black key card stood on end,
// the same marks). Field: the meter for her friend's session, and slide 2's till roll as the friend's answers: the bar
// line marked (a second glass: she was there), each line with what the friend knew and what it weighed, and a total
// line with the guesser's chance. Work column: the claim, the friend's outcome (the kiosk's "Tonight only, until 07:00"
// card), the "Was this you?" notice on Lena's phone, the thin-first-night line and the desk result (K2, pending).
//
// Present: the slide opens at the start of the friend's session. Next plays her six answers (one every 0.65 s), then
//          the outcome. K / W / D (or the pills top right) answer the next question yourself: knew it, wrong, don't
//          know; C starts over. The engine's own rules decide: weights log2(pg/ps) capped at log2 20, wrong
//          log2((1-pg)/(1-ps)), don't know 0; stop at the 1-in-1000 bar or at the night-manager bar, after 6 questions
//          a key until 07:00 from the 1-in-100 bar; the room's second try tonight is capped at that key (H1-H4).
// Live:    with the backend, a NEW session on any room takes the meter over (Live badge). It is sealed by default:
//          questions show as topics, the evidence only after the decision (CONTRACT section 9). S toggles the seal,
//          V rebuilds the last session from the deck's event buffer, C goes back to the illustrative friend.
// Print:   the friend's whole session (illustrative), the key until 07:00, the notice, the first-night line, the
//          desk line (pending until desk.metrics.kinds.companion exists) and the source line.
// Numbers: the meter's 1 in 100 / 1 in 1000 (H2, H7 wording); the watcher bars bound to results.json (R6); the
//          receipt's "1 in 240" is the illustrative session under our guessing model (H7), no bits shown.
// Final assembly (Fri evening): headline "... can get in first" (the simulation says so: before her 47%, after her
//          never a full key); the desk line (K2, no data) and the Hang study (D4, now in the notes) left the slide;
//          the meter card reads "Evidence"; "Who is booked" is "How many guests"; the notice is captioned as what it
//          is, an e-mail to the booking address through the mock outbox; open items and next steps sit under it; the
//          presenter pills show only with ?pills=1 (keys K W D C P S V always work).

export const key = 'companion';
export const title = 'Someone who shared her evening can get in first.';
export const corner = '01:40';
export const palette = 'night';
export const seconds = [25, 45];
export const facts = ['R6', 'H1', 'H2', 'H3', 'H4', 'H7', 'D4'];
export const css = true;
export const notes = `- "1:40. Her friend from the bar tries her room. This is our honest limit: someone who shared her evening knows part of it."
- "We simulated the worst case: someone who watched her whole evening. If they come after her, the room's second try tonight is capped: at most a key until 7, never a full key. If they come first, they get a key about half the time, and today nobody is told."
- "So this is what we fix next: a notice on every key, a second try that goes to a person, and ringing the room first."
- Numbers (R6, simulation, not blind; replay mode, no model): before her, 4,777 of 10,080 got a key (47%), 3,414 a full key (34%). After her key: 1,097 of 6,048 a key until 07:00 (18%), 0 of 6,048 a full key. The watcher knows all of tonight's events, the check-out day and the party.
- Today only the key until 07:00 writes "Was this you?" (engine.py, O2 open): a full key sends no notice. Never say "the guest is always told".
- The notice is an e-mail to the booking address; in this demo it goes to a mock outbox, nothing is sent.
- Research behind the limit (D4): in a study of phone-use questions (Hang et al., CHI 2015, 11 participants), people close to the owner got 54.5% right, the owners 87.7%.
- A thin first night: Hemy has little to ask, so it hands over to the night manager. It never guesses.
- The receipt is an illustrative session computed with the engine's formula: four right answers give a guesser about 1 in 240 under our guessing model. Her friend is not guessing: that is the point of this slide.
- 7 min or Q&A, Q2 (booking e-mail): someone reading her booking e-mail got a key in 934 of 12,350 simulated tries (7.6%); if they also say "I used nothing" so the stay topics are skipped, 5,132 of 12,350 (41.6%), in replay mode with keyword rules (R6). Live, Apertus screens such remarks; not measured. Booking facts alone can still reach a full key in this build (O1).
- Keys: Next plays the friend's answers, then her key until 07:00 and Lena's notice; Next again goes on. K = knew it, W = wrong, D = didn't know (the next question, the engine's own weights); P = play the friend's answers; C = start over. The pills show only with ?pills=1.
- 7 min, live: a teammate who was at our bar with Lena starts a second session on demo room A. The meter takes it over by itself, sealed (topics only until the decision). As the room's second session tonight it can reach at most a key until 07:00 (H4). If it ends with the night manager, say that instead.
- S = seal on/off (keep it on for impostors), V = rebuild the last session from the deck's buffer.`;

// ------------------------------------------------------------------------------------------------ engine constants (config.py, H2, H4)
// The stop rules come from the code at sync time (pitch/tools/sync_engine.py -> assets/engine-rules.json, ctx.rules);
// these are the values of config.py on Fri evening, used only if that file is missing.
const BAR_DEFAULT = { full: Math.log2(1000), limited: Math.log2(100), human: Math.log2(1 / 20), cap: Math.log2(20) };
let BAR = BAR_DEFAULT;
let MAX_Q = 6;
function useRules(r) {
  const b = r && r.bits;
  const ok = b && [b.full, b.limited, b.human, b.cap].every((x) => typeof x === 'number' && isFinite(x));
  BAR = ok ? { full: b.full, limited: b.limited, human: b.human, cap: b.cap } : BAR_DEFAULT;
  MAX_Q = r && typeof r.max_questions === 'number' ? r.max_questions : 6;
  return !!ok;
}
const EPS = 1e-9;

// The friend's session at 01:40: the questions Hemy would ask about Lena's illustrative stay (slide 2's till roll),
// topics only. pg = questions.yaml recall prior. ps = the stranger's chance: 1 in 5 for five shown options (the
// floor), except "who stays" (party), where the share of comparable stays sets it; 0.377 reproduces the 1.363 bits
// the recorded demo session gave a right answer (assets/open-close/session-replay.json).
const STAY = [
  { id: 'bar_item', time: '22:40', topic: 'Bar', pg: 0.88, ps: 0.2, friend: 'right', shared: true },
  { id: 'minibar_drink', time: '19:15', topic: 'Minibar', pg: 0.90, ps: 0.2, friend: 'dont_know' },
  { id: 'wakeup_time', time: '21:30', topic: 'Wake-up call', pg: 0.90, ps: 0.2, friend: 'right' },
  { id: 'party', time: '', topic: 'How many guests', band: 'Guests', pg: 0.97, ps: 0.377, friend: 'right' },
  { id: 'checkout_day', time: '', topic: 'Check-out day', pg: 0.95, ps: 0.2, friend: 'right' },
  { id: 'hemy_topic', time: '18:52', topic: 'Asked Hemy', pg: 0.85, ps: 0.2, friend: 'dont_know' },
];
const FAMILY = { minibar: 'Minibar', bar: 'Bar', restaurant: 'Restaurant', room_service: 'Room service', charges: 'Charges', requests: 'Request', request: 'Request', hemy: 'Check-in chat', hemy_chat: 'Check-in chat', booking: 'Booking', room: 'Room', stay: 'Stay' };
const WORD = { right: 'knew it', wrong: 'wrong', dont_know: 'didn’t know' };
const CARD_W = 264;
const AREA = { top: 80, height: 320 };       // the meter area inside the card (px); 06-companion.css draws the card around it
const STEP_MS = 650;
const OC_W = 180;                            // the outcome card (key card, or the night-manager tile) in the work column

const topicOf = (f) => FAMILY[f] || (f ? String(f).replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()) : 'Question');
const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
const hhmm = (iso) => { const m = /T(\d\d):(\d\d)/.exec(String(iso || '')); return m ? m[1] + ':' + m[2] : ''; };
function weight(q, result) {
  if (result === 'right') return Math.min(Math.log2(q.pg / q.ps), BAR.cap);
  if (result === 'wrong') return Math.log2((1 - q.pg) / (1 - q.ps));
  return 0;
}
// 2^bits as "1 in N": whole numbers below 100, two significant digits above (2^9.97 = 1003 -> 1,000)
function oneIn(bits) {
  const n = Math.pow(2, bits);
  if (n < 100) return String(Math.round(n));
  const p = Math.pow(10, Math.floor(Math.log10(n)) - 1);
  return (Math.round(n / p) * p).toLocaleString('en-US');
}

export function onKey(e, ctx) { return !!(ctx && ctx.__c6 && ctx.__c6.onKey(e)); }
// The answer pills are the audience's way in (live deck, Sat night): a juror taps "Knew it / Wrong / Didn't know" and the
// meter moves by the engine's own rule. ?pills=0 hides them; the keys K W D always work.
const SHOW_PILLS = (() => { try { const q = new URLSearchParams(location.search); return !(q.has('pills') && /^(0|off|no)$/i.test(q.get('pills'))); } catch (e) { return true; } })();

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const print = ctx.mode === 'print';
  const back = ctx.direction < 0;
  const { field, work } = ctx.ui.split(el);
  const rulesOk = useRules(ctx.rules);
  const formulaOk = !!(ctx.rules && ctx.rules.weights && ctx.rules.weights.formula_matches);
  if (!print) ctx.presenter(!rulesOk ? 'Engine rules missing (assets/engine-rules.json): the meter uses Friday\'s values. Run pitch/tools/sync_engine.py.'
    : !formulaOk ? 'The weight formula in questions.py changed: the friend\'s meter no longer matches the product. Do not tap it on stage.' : '');

  // ---------------------------------------------------------------------------------------------- field: the meter
  const card = ctx.ui.keycard({ w: CARD_W, class: 'c6-card', brand: 'Evidence' });
  const area = h('div', { class: 'c6-area' });
  const gridFull = h('i', { class: 'c6-gl is-full' });
  const gridLim = h('i', { class: 'c6-gl is-lim' });
  const gridStart = h('i', { class: 'c6-gl is-start' });
  const negBand = h('i', { class: 'c6-neg', hidden: true });
  const bandsBox = h('div', { class: 'c6-bands' });
  area.append(gridFull, gridLim, negBand, bandsBox, gridStart);
  card.append(area);
  const mark = (cls, n, t, f) => h('div', { class: 'c6-mark ' + cls, dataset: { facts: f } },
    n ? h('span', { class: 'c6-mark-n n', text: n }) : null, h('span', { class: 'c6-mark-t', text: t }));
  const markFull = mark('is-full', '1 in 1000', 'key until checkout', 'H2 H7');
  const markLim = mark('is-lim', '1 in 100', 'key until 07:00', 'H2 H7');
  const markStart = mark('is-start', '', 'Start', '');
  const markHuman = mark('is-human', '', 'Night manager', 'H2');
  const ticks = ['is-full', 'is-lim', 'is-start', 'is-human'].map((c) => h('i', { class: 'c6-tick ' + c }));
  const badgeSlot = h('div', { class: 'c6-badge' });
  const meter = h('div', { class: 'c6-meter' }, card, ticks, markFull, markLim, markStart, markHuman, badgeSlot);

  // the till roll: slide 2's receipt, now the friend's answers
  const zig = (top) => svg('svg', { class: 'c6-zig ' + (top ? 'top' : 'bottom'), viewBox: '0 0 720 14', preserveAspectRatio: 'none', 'aria-hidden': 'true' },
    svg('path', { d: zigPath(720, 14, 24, top) }));
  const rcTitle = h('span', { class: 'c6-rc-title' });
  const rcNote = h('span', { class: 'c6-rc-note' });
  const linesBox = h('ol', { class: 'c6-lines' });
  const totBits = h('span', { class: 'c6-tot-bits n' });
  const totOdds = h('span', { class: 'c6-tot-odds' });
  const total = h('div', { class: 'c6-total', dataset: { facts: 'H7' } }, totBits, totOdds);
  const receipt = h('div', { class: 'c6-receipt' }, zig(true),
    h('div', { class: 'c6-paper' }, h('div', { class: 'c6-rc-head' }, rcTitle, rcNote), linesBox, total), zig(false));

  // presenter pills (present mode only; keys K W D C do the same)
  const pills = h('div', { class: 'c6-pills', 'data-noswipe': '' });
  const pill = (txt, fn, cls) => h('button', { class: 'c6-pill' + (cls ? ' ' + cls : ''), type: 'button', text: txt, onclick: fn });
  field.append(h('div', { class: 'c6-pic' }, meter, receipt), pills);

  // ---------------------------------------------------------------------------------------------- work column
  work.append(ctx.ui.headline({ text: 'Someone who shared her\nevening can get in first.' }));
  const ocSlot = h('div', { class: 'c6-oc-card' });
  const ocCap = h('p', { class: 'c6-oc-cap' });
  const phoneTime = h('span', { class: 'c6-ph-time n' });
  const phoneHead = h('p', { class: 'c6-ph-h' });
  const phoneText = h('p', { class: 'c6-ph-t' });
  const phone = h('div', { class: 'c6-phone' },
    h('div', { class: 'c6-ph-top' }, h('span', { class: 'c6-ph-app' }, ctx.ui.picto('p-phone', 30), h('span', { text: 'Hotel Apertus Basel' })), phoneTime),
    phoneHead, phoneText);
  const phoneCap = h('p', { class: 'c6-oc-cap', text: 'E-mail to her booking address (mock outbox)' });
  const thin = h('p', { class: 'c6-thin', dataset: { facts: 'R6' } },
    h('b', { text: 'Open: ' }), 'a key until checkout sends no notice yet. ',
    h('b', { text: 'Next: ' }), 'a notice on every key; a second try goes to a person; ring the room first.');
  const outcome = h('div', { class: 'c6-outcome' },
    h('div', { class: 'c6-oc-a' }, ocSlot, ocCap),
    h('div', { class: 'c6-oc-b' }, phone, phoneCap));
  // the watcher, simulated (R6): someone who saw her whole evening, trying before her and after her key. Bound.
  const W = {
    before: { full: 'simulation.metrics.personas.demo_watcher.full', lim: 'simulation.metrics.personas.demo_watcher.limited' },
    after: { full: 'simulation.metrics.limits.watcher_after_guest.second.full', lim: 'simulation.metrics.limits.watcher_after_guest.second.limited' },
  };
  const kn = (v) => (v && typeof v === 'object' && num(v.k, null) != null && num(v.n, null) != null ? v : null);
  const p0 = (k, n) => Math.round(100 * k / n) + '%';
  const wRow = (lab, w, after) => {
    const f = kn(ctx.get(w.full)); const l = kn(ctx.get(w.lim));
    if (!f || !l) return h('div', { class: 'c6-w-row' }, h('span', { class: 'c6-w-lab', text: lab }), h('span', { class: 'c6-w-bar' }), h('span', { class: 'c6-w-fig' }, ctx.ui.pending()));
    const fullSeg = h('b', { class: 'c6-w-full' }); fullSeg.style.width = (100 * f.k / f.n).toFixed(2) + '%';
    const limSeg = h('b', { class: 'c6-w-lim' }); limSeg.style.width = (100 * l.k / l.n).toFixed(2) + '%';
    const fig = after
      ? 'until 07:00 ' + p0(l.k, l.n) + ', full ' + (f.k === 0 ? '0 of ' + f.n.toLocaleString('en-US') : p0(f.k, f.n))
      : 'a key ' + p0(f.k + l.k, f.n) + ', full ' + p0(f.k, f.n);
    return h('div', { class: 'c6-w-row', title: lab + ': full key ' + f.k + ' of ' + f.n + ', key until 07:00 ' + l.k + ' of ' + l.n },
      h('span', { class: 'c6-w-lab', text: lab }), h('span', { class: 'c6-w-bar' }, fullSeg, limSeg), h('span', { class: 'c6-w-fig', text: fig }));
  };
  const watch = h('div', { class: 'c6-watch', dataset: { facts: 'R6' } },
    h('p', { class: 'c6-w-t', text: 'Simulated: someone who saw her whole evening' }),
    wRow('Comes first', W.before, false),
    wRow('After her key', W.after, true),
    h('p', { class: 'c6-w-key' }, h('i', { class: 'c6-w-sw is-full' }), 'full key', h('i', { class: 'c6-w-sw is-lim' }), 'key until 07:00', h('span', { class: 'c6-w-nb', text: ' · simulation, not blind' })),
    thin);
  work.append(outcome, watch);
  // the steps after the friend's session: the simulated numbers, then the open line (built with the deck's reveal)
  const rv = ctx.reveal([watch, thin], { initial: 0 });

  ctx.setSource([
    { text: 'simulation, Fri 18:57, replay mode, 10,080 and 6,048 tries', facts: ['R6'] },
    { text: '“1 in …”: design bars, under our guessing model', facts: ['H2', 'H7'] },
  ]);

  // ---------------------------------------------------------------------------------------------- state
  let S = null;
  let timers = [];
  let live = { on: false, sealed: true, sid: null, held: [], decided: false };
  const span = BAR.full - BAR.human;
  const pct = (b) => Math.max(0, Math.min(100, ((b - BAR.human) / span) * 100));
  const yOf = (b) => AREA.top + AREA.height * (1 - pct(b) / 100);

  function fresh(kind) {
    return { kind, lines: [], score: 0, n: 0, outcome: null, caps: [], until: '', notice: null, playing: false, second: kind === 'friend' };
  }
  function friendLines() {
    return STAY.map((q) => ({ q, topic: q.topic, band: q.band || q.topic, time: q.time, shared: !!q.shared, result: null, delta: 0, asked: false }));
  }
  function clearTimers() { timers.forEach(clearTimeout); timers = []; }

  // ---------------------------------------------------------------------------------------------- drawing
  function drawGrid() {
    gridFull.style.top = (yOf(BAR.full) - AREA.top) + 'px';
    gridLim.style.top = (yOf(BAR.limited) - AREA.top) + 'px';
    gridStart.style.top = (yOf(0) - AREA.top) + 'px';
    [[markFull, ticks[0], BAR.full], [markLim, ticks[1], BAR.limited], [markStart, ticks[2], 0], [markHuman, ticks[3], BAR.human]].forEach(([m, t, b]) => {
      m.style.top = yOf(b) + 'px';
      t.style.top = yOf(b) + 'px';
    });
  }
  function stackOf(lines) {
    let score = 0;
    const stack = [];
    lines.forEach((ln) => {
      if (!ln.result) return;
      const prev = score;
      score += ln.delta;
      if (ln.delta > 0) {
        const lo = Math.max(0, prev);
        const hi = Math.max(0, score);
        if (hi > lo + EPS) stack.push({ lo, hi, label: ln.band || ln.topic });
      } else if (ln.delta < 0) {
        const floor = Math.max(0, score);
        while (stack.length && stack[stack.length - 1].lo >= floor - EPS) stack.pop();
        if (stack.length) stack[stack.length - 1].hi = Math.min(stack[stack.length - 1].hi, floor);
      }
    });
    return { score, stack };
  }
  function drawMeter(animateTop) {
    const { score, stack } = stackOf(S.lines);
    bandsBox.textContent = '';
    stack.forEach((b, i) => {
      const lo = pct(b.lo);
      const hi = pct(Math.min(BAR.full + 0.6, b.hi));
      if (hi - lo <= 0.2) return;
      const band = h('div', { class: 'c6-band' });
      band.style.bottom = (lo - pct(BAR.human)) + '%';
      band.style.height = (hi - lo) + '%';
      const lbl = h('span', { class: 'c6-band-t', text: b.label });
      band.append(lbl);
      if ((hi - lo) / 100 * AREA.height < 28) lbl.hidden = true;
      bandsBox.append(band);
      if (animateTop && i === stack.length - 1 && ctx.motion) {
        ctx.animate(band, [{ transform: 'scaleY(0)' }, { transform: 'none' }], { duration: 520, easing: 'cubic-bezier(.16,1,.3,1)' });
        ctx.animate(lbl, [{ opacity: 0 }, { opacity: 0, offset: 0.45 }, { opacity: 1 }], { duration: 520 });
      }
    });
    if (score < -EPS) {
      negBand.hidden = false;
      const lo = Math.max(BAR.human - 0.4, score);
      negBand.style.top = (yOf(0) - AREA.top) + 'px';
      negBand.style.height = Math.max(4, yOf(lo) - yOf(0)) + 'px';
    } else negBand.hidden = true;
    markFull.classList.toggle('is-on', score >= BAR.full - EPS);
    markLim.classList.toggle('is-on', score >= BAR.limited - EPS);
    markHuman.classList.toggle('is-on', score <= BAR.human + EPS);
  }
  function drawReceipt() {
    linesBox.textContent = '';
    const nextIdx = S.lines.findIndex((l) => !l.result);
    S.lines.forEach((ln, i) => {
      const topic = h('span', { class: 'c6-topic' }, h('span', { text: ln.topic }));
      if (ln.shared) topic.append(glasses(svg), h('span', { class: 'c6-there', text: 'she was there' }));
      const res = h('span', { class: 'c6-res' });
      if (ln.result) {
        res.textContent = WORD[ln.result] || ln.result;   // no bits on the slide (final assembly): the words carry it
      } else if (ln.asked) res.textContent = live.sealed && live.on && !live.decided ? 'answered' : '';
      const cls = ['c6-line'];
      if (ln.shared) cls.push('is-shared');
      if (ln.result) cls.push('is-done', 'r-' + ln.result);
      else if (ln.asked) cls.push('is-asked');
      else cls.push('is-wait');
      if (!print && !S.outcome && i === nextIdx && S.kind === 'friend') cls.push('is-next');
      linesBox.append(h('li', { class: cls.join(' ') }, h('span', { class: 'c6-time n', text: ln.time || '' }), topic, res));
    });
    const { score } = stackOf(S.lines);
    const anyDone = S.lines.some((l) => l.result);
    if (S.kind === 'live' && live.sealed && !live.decided && S.lines.some((l) => l.asked)) {
      totBits.textContent = 'sealed';
      totOdds.textContent = 'the evidence shows after the decision';
      return;
    }
    totBits.textContent = '';
    totOdds.textContent = '';
    if (!anyDone) totBits.textContent = 'No evidence yet';
    else if (score <= EPS) totBits.textContent = score < -EPS ? 'Points away from her room' : 'No evidence for her yet';
    else {
      totBits.append(document.createTextNode('Someone guessing: '), h('span', { class: 'n strong', text: '1 in ' + oneIn(score) }));
      totOdds.textContent = 'by our guessing model. Her friend is not guessing.';
    }
  }
  function drawOutcome(animate) {
    ocSlot.textContent = '';
    const o = S.outcome;
    outcome.classList.toggle('is-on', !!o);
    let obj = null;
    if (!o) {
      obj = h('div', { class: 'c6-slot' }, ctx.ui.picto('p-key', 72));
    } else if (o === 'HUMAN') {
      obj = h('div', { class: 'c6-human' }, ctx.ui.picto('p-bell', 64), h('p', { class: 'c6-human-h', text: 'Night manager' }), h('p', { class: 'c6-human-s', text: 'No key from Hemy' }));
    } else {
      const lim = o === 'LIMITED';
      obj = ctx.ui.keycard({ w: OC_W, label: lim ? 'Tonight only, until' : 'New key, valid until', value: S.until || (lim ? '07:00' : '11:00'), foot: 'Room', dots: 3 });
    }
    ocSlot.append(obj);
    const capped = S.caps.indexOf('second_session_max_limited') >= 0;
    const lowered = S.caps.indexOf('porter_lowered') >= 0;
    const who = S.kind === 'friend' ? 'Her friend' : 'This session';
    ocCap.textContent = !o ? ''
      : capped ? 'Capped: the room’s\nsecond try tonight'
      : lowered ? 'A remark sent it\nto a human'
      : o === 'HUMAN' ? who + ': no key'
      : S.kind === 'friend' ? 'Her friend’s key' : 'The key of this session';
    // the phone: only a key until 07:00 writes "Was this you?" (engine.py _finish; O2 open)
    const n = S.notice;
    phone.classList.toggle('is-quiet', !n);
    phoneTime.textContent = n ? n.time : (S.kind === 'friend' ? '01:40' : '');
    if (n) {
      phoneHead.textContent = 'Was this you?';
      phoneText.textContent = ctx.ui.noOrphan('A key card for room ••• was issued at ' + n.time + ' tonight at Hemy. If this was not you, tap here to block it.');
    } else {
      phoneHead.textContent = 'No message';
      phoneText.textContent = !o ? 'Lena is back in her room, asleep.' : o === 'FULL' ? 'A key until checkout sends no notice yet.' : 'Nobody got a key for her room.';
    }
    if (animate && o && ctx.motion) {
      ctx.animate(obj, [{ opacity: 0, transform: 'translateY(56px)' }, { opacity: 1, transform: 'none' }], { duration: 760, easing: 'cubic-bezier(.16,1,.3,1)' });
      if (n) ctx.animate(phone, [{ opacity: 0.35, transform: 'translateY(14px)' }, { opacity: 1, transform: 'none' }], { duration: 520, delay: 420, easing: 'cubic-bezier(.16,1,.3,1)', fill: 'backwards' });
    }
  }
  function drawBadge() {
    badgeSlot.textContent = '';
    if (S.kind === 'live') {
      badgeSlot.append(ctx.ui.badge('auto'));
      if (live.sealed && !live.decided) badgeSlot.append(h('span', { class: 'c6-sealed', text: 'Sealed' }));
    }
  }
  function drawHead() {
    if (S.kind === 'live') {
      rcTitle.textContent = 'This session';
      rcNote.textContent = live.sealed && !live.decided ? 'sealed until the decision' : 'topics only, never answers';
    } else {
      rcTitle.textContent = 'Lena’s stay';
      rcNote.textContent = '(illustrative) · her friend answers';
    }
  }
  function drawAll(animateTop) { drawMeter(animateTop); drawReceipt(); drawOutcome(); drawBadge(); drawHead(); drawPills(); }

  // ---------------------------------------------------------------------------------------------- the engine's rules, for the friend
  function answer(result) {
    if (S.kind !== 'friend' || S.outcome) return false;
    const ln = S.lines.find((l) => !l.result);
    if (!ln) return false;
    ln.result = result;
    ln.asked = true;
    ln.delta = weight(ln.q, result);
    S.n += 1;
    const { score } = stackOf(S.lines);
    S.score = score;
    let o = null;
    if (score >= BAR.full - EPS) o = 'FULL';
    else if (score <= BAR.human + EPS) o = 'HUMAN';
    else if (S.n >= MAX_Q) o = score >= BAR.limited - EPS ? 'LIMITED' : 'HUMAN';
    drawMeter(true);
    drawReceipt();
    if (o) finishFriend(o);
    return true;
  }
  function finishFriend(o) {
    S.caps = [];
    if (o === 'FULL' && S.second) { o = 'LIMITED'; S.caps.push('second_session_max_limited'); }
    S.outcome = o;
    S.until = o === 'LIMITED' ? '07:00' : o === 'FULL' ? '11:00' : '';
    S.notice = o === 'LIMITED' ? { time: '01:40' } : null;
    // questions never asked stay on the roll, unasked
    drawAll(false);
    drawOutcome(true);
  }
  function playFriend() {
    clearTimers();
    S = fresh('friend');
    S.lines = friendLines();
    S.playing = true;
    drawAll(false);
    const order = STAY.map((q) => q.friend);
    if (!ctx.motion) { order.forEach((r) => answer(r)); S.playing = false; drawPills(); return; }
    order.forEach((r, i) => {
      timers.push(setTimeout(() => {
        if (!S || S.kind !== 'friend') return;
        answer(r);
        if (i === order.length - 1) { S.playing = false; drawPills(); }
      }, 250 + i * STEP_MS));
    });
  }
  function resetFriend() {
    clearTimers();
    S = fresh('friend');
    S.lines = friendLines();
    live.on = false;
    drawAll(false);
  }
  function completeFriend() {
    clearTimers();
    S = fresh('friend');
    S.lines = friendLines();
    STAY.forEach((q) => answer(q.friend));
  }
  ctx.onCleanup(clearTimers);

  // ---------------------------------------------------------------------------------------------- live: follow a new session (sealed)
  function liveStart(d) {
    clearTimers();
    live = { on: true, sealed: live.sealed, sid: d && d.sid, held: [], decided: false };
    S = fresh('live');
    S.lines = [];
    drawAll(false);
  }
  function liveQuestion(d) {
    if (!live.on || (d && d.sid && live.sid && d.sid !== live.sid)) return;
    const n = num(d.n, S.lines.length + 1);
    while (S.lines.length < n) S.lines.push({ topic: '', band: '', time: '', result: null, delta: 0, asked: false });
    const ln = S.lines[n - 1];
    ln.topic = topicOf(d.family);
    ln.band = ln.topic;
    ln.asked = true;
    if (S.lines.length > MAX_Q) S.lines = S.lines.slice(-MAX_Q);
    drawReceipt();
  }
  function liveApply(d) {
    const n = num(d.n, null);
    let ln = n != null ? S.lines[n - 1] : S.lines.find((l) => !l.result);
    if (!ln) { ln = { topic: topicOf(d.family), band: topicOf(d.family), time: '', result: null, delta: 0, asked: true }; S.lines.push(ln); }
    if (!ln.topic) { ln.topic = topicOf(d.family); ln.band = ln.topic; }
    ln.result = d.result === 'right' || d.result === 'wrong' ? d.result : 'dont_know';
    ln.delta = num(d.delta_bits, 0);
    ln.asked = true;
    drawMeter(true);
    drawReceipt();
  }
  function liveEvidence(d) {
    if (!live.on || (d && d.sid && live.sid && d.sid !== live.sid)) return;
    if (live.sealed && !live.decided) { live.held.push(d); liveQuestion({ n: d.n, family: d.family }); return; }
    liveApply(d);
  }
  function liveDecision(d) {
    if (!live.on || (d && d.sid && live.sid && d.sid !== live.sid)) return;
    live.decided = true;
    const held = live.held.slice();
    live.held = [];
    const end = () => {
      S.outcome = d.outcome === 'FULL' || d.outcome === 'LIMITED' ? d.outcome : 'HUMAN';
      S.caps = Array.isArray(d.caps) ? d.caps.slice() : [];
      if (!S.until) S.until = S.outcome === 'LIMITED' ? '07:00' : S.outcome === 'FULL' ? '11:00' : '';
      drawAll(false);
      drawOutcome(true);
    };
    drawBadge();
    drawHead();
    if (!held.length) { end(); return; }
    if (!ctx.motion) { held.forEach(liveApply); end(); return; }
    held.forEach((ev, i) => timers.push(setTimeout(() => liveApply(ev), 120 + i * 420)));
    timers.push(setTimeout(end, 200 + held.length * 420));
  }
  function liveKey(d) {
    if (!live.on) return;
    if (d && d.valid_until) S.until = hhmm(d.valid_until) || S.until;
    if (S.outcome) drawOutcome();
  }
  function liveNotice(d) {
    if (!live.on || (d && d.kind && d.kind !== 'was_this_you')) return;
    const set = (t) => { S.notice = { time: t }; if (S.outcome) drawOutcome(); };
    const local = () => { const d = new Date(); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); };
    set(local());
    ctx.api('/api/clock').then((c) => { const t = hhmm(c && c.now); if (t) set(t); }).catch(() => {});
  }
  const handlers = {
    session_started: liveStart, question: liveQuestion, evidence: liveEvidence, decision: liveDecision,
    key_issued: liveKey, notice: liveNotice,
  };
  function rebuildLast() {
    if (!ctx.live) return false;
    const evs = ctx.events();
    let i0 = -1;
    for (let i = evs.length - 1; i >= 0; i--) { if (evs[i].event === 'session_started') { i0 = i; break; } }
    if (i0 < 0) return false;
    const sealedWas = live.sealed;
    evs.slice(i0).forEach((ev) => { const fn = handlers[ev.event]; if (fn) { try { fn(ev.data || {}); } catch (e) { console.error(e); } } });
    live.sealed = sealedWas;
    return true;
  }
  let subscribed = false;
  const follow = () => { if (!print && ctx.live && !subscribed) { ctx.stream(handlers); subscribed = true; } };
  follow();
  ctx.onLive(follow);

  // ---------------------------------------------------------------------------------------------- presenter pills and keys
  function drawPills() {
    pills.textContent = '';
    if (print || !SHOW_PILLS) return;
    if (S && S.kind === 'live') {
      pills.append(pill(live.sealed ? 'Unseal (S)' : 'Seal (S)', () => toggleSeal()), pill('Her friend (C)', () => resetFriend(), 'is-quiet'));
      return;
    }
    const done = !S || !!S.outcome || !S.lines.some((l) => !l.result);
    if (done) { pills.append(pill('Start over', () => resetFriend(), 'is-quiet')); return; }
    pills.append(
      pill('Knew it', () => { clearTimers(); S.playing = false; answer('right'); drawPills(); }),
      pill('Wrong', () => { clearTimers(); S.playing = false; answer('wrong'); drawPills(); }),
      pill('Didn’t know', () => { clearTimers(); S.playing = false; answer('dont_know'); drawPills(); }));
  }
  function toggleSeal() {
    live.sealed = !live.sealed;
    if (!live.sealed && live.held.length) { const held = live.held.slice(); live.held = []; held.forEach(liveApply); }
    drawBadge(); drawHead(); drawReceipt(); drawPills();
  }
  ctx.__c6 = {
    onKey(e) {
      const k = (e.key || '').toLowerCase();
      const tap = (r) => { if (S.kind !== 'friend') resetFriend(); clearTimers(); S.playing = false; answer(r); drawPills(); return true; };
      if (k === 'k') return tap('right');
      if (k === 'w') return tap('wrong');
      if (k === 'd') return tap('dont_know');
      if (k === 'c') { resetFriend(); return true; }
      if (k === 's') { toggleSeal(); return true; }
      if (k === 'v') { rebuildLast(); return true; }
      if (k === 'p') { playFriend(); return true; }
      return false;
    },
  };
  // Steps: 1 plays the friend's answers (a second press completes them), 2 the simulated numbers, 3 the open line.
  ctx.steps({
    next() {
      if (S.kind !== 'live') {
        if (S.playing) { completeFriend(); drawPills(); return true; }
        if (!S.outcome && !S.lines.some((l) => l.result)) { playFriend(); return true; }
        if (!S.outcome) { completeFriend(); drawPills(); return true; }
      }
      return rv.next();
    },
    prev() {
      if (rv.prev()) return true;
      if (S.kind === 'friend' && (S.outcome || S.lines.some((l) => l.result))) { resetFriend(); return true; }
      return false;
    },
  });

  // ---------------------------------------------------------------------------------------------- first state
  drawGrid();
  if (print || back) completeFriend();
  else resetFriend();
  drawPills();
  if (ctx.auto && !print && !back) ctx.after(900, () => { if (S.kind === 'friend' && !S.lines.some((l) => l.result)) playFriend(); });
}

export function print(el, ctx) { return mount(el, ctx); }

// two glasses on the bar line: Lena's, and her friend's (outline)
function glasses(svg) {
  const glass = (x, filled) => svg('g', { class: filled ? 'is-full' : 'is-open' },
    svg('path', { d: `M${x} 6 H${x + 20} L${x + 17} 38 H${x + 3} Z` }),
    filled ? svg('path', { class: 'c6-beer', d: `M${x + 1.6} 14 H${x + 18.4} L${x + 16.2} 36 H${x + 3.8} Z` }) : null);
  return svg('svg', { class: 'c6-glasses', viewBox: '0 0 52 42', 'aria-hidden': 'true' }, glass(2, true), glass(29, false));
}

// a zig-zag (torn till roll) edge, as on slide 2
function zigPath(w, hgt, tw, top) {
  const n = Math.round(w / tw);
  const step = w / n;
  let d = top ? `M0 ${hgt}` : 'M0 0';
  for (let i = 0; i < n; i++) {
    const x0 = i * step;
    d += top ? ` L${(x0 + step / 2).toFixed(1)} 0 L${(x0 + step).toFixed(1)} ${hgt}` : ` L${(x0 + step / 2).toFixed(1)} ${hgt} L${(x0 + step).toFixed(1)} 0`;
  }
  return d + ' Z';
}
