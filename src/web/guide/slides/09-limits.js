// Guided slide 9 · what Apertus does well, where it stops, and what stands beside it (challenge objectives 2 and 3).
//   0. Its strength against a baseline (EVAL may-use 9): language_latency.metrics.listener.overall.{porter,replay}.accuracy
//      -> typed answers in nine languages read right with Apertus and our rules, against exact matching without a model.
// Three measured limits, each with its graph and its complement:
//   1. Alone, it can be talked into a key: alone_vs_code.metrics.headline.{attacks_granted,genuine_granted}.{A_apertus_alone,B_apertus_plus_code}
//      -> code holds the key.
//   2. Free answers without options: core_task.metrics.<reader>.accuracy {k,n,lo,hi,bar,met}
//      -> the 8B never reads a free answer alone: she confirms by tap; the open question is shadow only.
//   3. Languages and voice: language_latency.metrics.listener.by_language.<lg>.porter.accuracy (or .<lg> directly),
//      voice.metrics.first_turn_pooled_2s.{wrong_rate,ask_rate} -> the options are always on screen; when unsure, I ask.
// Every value is read by key; Hemy's lines are built from the same values when the slide mounts.

import { pick, rec, countText, pct, rateRows } from './lib.js';

export const key = 'limits';
export const title = 'Where Apertus stops, and what stands beside it.';
export const corner = '';
export const palette = 'night';
export const seconds = [25, 45];
export const facts = ['R1', 'R8', 'G9'];
export const css = true;
export const layout = 'full';
export const keys = 'Tap a limit for what stands beside it; tap or hover a row for its numbers and the rows not shown.';
export const notes = `- Objective 2 (where the model reaches its limits) and objective 3 (what complements it), with numbers.
- Alone vs code: AI-written sessions and attacks, the writer could see the system; not blind. Apertus alone had the stay record and a strict written policy.
- The blind test: a set written by a separate AI agent, one mock hotel, criteria fixed on Friday before anything was built. The 70B ran once through the event's gateway, off our premises: not in the hotel. Never "the 70B runs in the hotel".
- Strength: typed answers in nine languages, Apertus with our rules against exact matching without a model. AI-written answers, not speech.
- 30 of 30 genuine guests with code is for our 30 written cases, not the simulation (there about 6 in 10 genuine guests get a key).
- The 70B: "with pricing, through the event's gateway, one run", and it credited bare category words above its 5% bar. Never "the 70B passes" without that.
- Languages: AI-written items, not real guests or real speech; n is small per language. Voice: which language is spoken, on recorded read and parliament speech from public datasets, not the robot's microphone; spoken lost-key answers were not measured (EVAL must-not 9).`;

export const hemy = { x: 1700, y: 44, size: 180 };
export const bubble = { x: 930, y: 52, w: 740, tail: 'right', ty: 46 };   // 740: step 3's line keeps "210 of 300 = 70%" whole without a lone last word
export const tourBubble = { x: 72, y: 24, w: 1590, tail: 'right', ty: 60 };   // the tour's long lines run over the headline, not the graphs
// four lines right of the kicker's end (x 900), 33 px above the graphs' titles; no lone last word (measured in Chrome)
const TOUR_SIDE = { x: 922, y: 24, w: 740, tail: 'right', ty: 60 };

const LANG = { de: 'German', fr: 'French', it: 'Italian', en: 'English', gsw: 'Swiss German', rm: 'Romansh', es: 'Spanish', ru: 'Russian', uk: 'Ukrainian' };
const MAIN = ['de', 'fr', 'it', 'en', 'gsw'];
// name: the reader's name in the recorded tour line (never changed: one sound file per exact text); label/sub: the
// slide's plain row; show: on the graph (the other two are told when the hotel's 8B row is tapped)
const READERS = [
  { id: 'apertus_8b_local', name: '8B in the hotel', label: '8B in the hotel', sub: 'the robot’s own model', show: true },
  { id: 'apertus_8b_tuned', name: '8B, fine-tuned', label: '8B, fine-tuned', sub: 'not in the robot' },
  { id: 'apertus_8b_gateway', name: '8B, event gateway', label: '8B, event gateway', sub: 'outside the hotel' },
  { id: 'apertus_70b', name: '70B, event gateway', label: '70B, not in hotel', sub: 'event’s gateway, 1 run', show: true },
];

let R = null;
let T = {};

export const guide = [
  // the tour's two shorter lines (steps 0 and 5) stand right of the headline, clear of the kicker and the mark (TOUR_SIDE)
  { state: 'talk', look: [-0.6, 0.3], tourBubble: TOUR_SIDE, line: 'Where Apertus stops, and what stands beside it.',
    tour: 'Now the honest part: where Apertus, the model inside me, reaches its limits, and what stands beside it each time. Tap a limit, or any row of a graph.',
    say: 'Where Apertus stops, and what stands beside it.' },
  { state: 'happy', play: 'nod', at: '.l9-c0', line: () => T.okShort || 'First, what Apertus does well: it reads her words.',
    tour: () => T.ok || 'First, what Apertus does well: pending.', say: () => T.okShort || '' },
  { state: 'sad', play: 'surprised', at: '.l9-c1', line: () => T.avcShort || 'Alone, Apertus can be talked into a key.',
    tour: () => T.avc || 'Alone, Apertus can be talked into a key: pending.', say: () => T.avcShort || '' },
  { state: 'think', play: 'confused', at: '.l9-c2', line: () => T.ctShort || 'Free answers without options: a hard task for the 8B.',
    tour: () => T.ct || 'Free answers without options: pending.', say: () => T.ctShort || '' },
  { short: false, state: 'listen', at: '.l9-c3', line: () => T.lgShort || 'Languages and voice.',
    tour: () => T.lg || 'Languages and voice: pending.', say: () => T.lgShort || '' },
  { state: 'reassure', play: 'nod', at: '.l9-cards', tourBubble: TOUR_SIDE, line: 'Apertus understands. Code decides. A\u00a0person says no.',   // no-break space: "A" never ends a line
    tour: 'So each limit has something beside it. Code holds the key. She confirms every reading with a tap. When I am unsure, I ask. And only a person says no.',
    print: () => T.print || 'Apertus understands. Code decides. A person says no.',
    say: 'Beside each limit: code holds the key, a tap confirms, a person says no.' },
];

// a tapped row's line must not run over the graphs' titles (the stage bubble stands above them): the full line when it
// fits above SAY_TOP (canvas px), else a shorter form of the same line; the numbers are the row's own, never typed
const SAY_TOP = 266;   // the graphs' titles start at 282, their rings at 270
function sayFit(ctx, lines, o, top) {
  for (let i = 0; i < lines.length; i++) {
    ctx.say(lines[i], o);
    const b = document.querySelector('.g-bubble'); const st = document.getElementById('stage');
    if (!b || !st) return;
    const sr = st.getBoundingClientRect(); const z = sr.width / 1920 || 1;
    if ((b.getBoundingClientRect().bottom - sr.top) / z <= top) return;
  }
}
// a tapped row: its count, the plain range (the same 95% interval, in words), then what the graph does not show (row.what);
// when the bubble would run over the graphs, the range goes first, then the extra
function info(ctx, row) {
  if (!row.r) { ctx.say(row.label + ': not measured yet.'); return; }
  const r = row.r;
  const range = r.k === 0 ? '' : ' (likely between ' + pct(r.lo, 0) + ' and ' + pct(r.hi, 0) + ')';
  const base = row.label + ': ' + countText(r);
  const w = row.what ? ' ' + row.what : '';
  const n = row.note ? ' ' + row.note : '';
  sayFit(ctx, [base + range + '.' + w + n, base + '.' + w + n, base + range + '.' + w, base + '.' + w, base + '.'], { play: 'nod' }, SAY_TOP);
}

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const print = ctx.mode === 'print';
  const { box } = ctx.ui.full(el);
  box.append(h('p', { class: 'l9-kick', text: 'Helbling’s objectives 2 and 3: what Apertus does well, where it stops' }));
  box.append(ctx.ui.headline({ text: 'Where Apertus stops.' }));
  const get = ctx.get;
  const r = (paths) => { const x = pick(get, paths); return x ? rec(x.v) : null; };
  // one picked row on the slide: a row picked in another graph gives up its highlight (each graph clears only its own)
  const pickRow = (row) => { box.querySelectorAll('.rr-row.is-picked').forEach((e) => { if (e.dataset.id !== String(row.id)) e.classList.remove('is-picked'); }); info(ctx, row); };
  const W = 560;
  const tick = (t) => pct(t, 0);
  const rows = (list, o) => rateRows(ctx.ui, list, Object.assign({ w: W, labelW: 220, valueW: 130, h: 46, onPick: pickRow, hover: !print, print, class: 'rr-sm' }, o));

  // 0 · what it does well, against a baseline
  // one claim per graph, with the one or two rows that prove it; the other rows are told when a row is tapped
  const ct0 = (x) => (x ? countText(x) : 'not measured yet');
  const OK = 'Written by an AI, not spoken by guests.';
  const okA = r(['language_latency.metrics.listener.overall.porter.accuracy']);
  const okB = r(['language_latency.metrics.listener.overall.replay.accuracy']);
  const c0 = h('div', { class: 'l9-chart l9-c0' },
    h('p', { class: 'l9-t' }, h('b', { text: 'It reads typed answers well' }), h('span', { text: 'read right, in nine languages' })),
    rows([
      { id: 'okA', label: 'With Apertus', r: okA, accent: true, what: 'The right option, or rightly “none”.', note: OK },
      { id: 'okB', label: 'Without Apertus', r: okB, what: 'Plain word matching, no AI.', note: OK },
    ], { max: 1, ticks: [0, 0.5, 1], tickText: tick, h: 44, labelW: 240 }));

  // 1 · alone vs code: the attacks; the genuine guests are told when a row is tapped
  const H = 'alone_vs_code.metrics.headline.';
  const AVC = 'Written by an AI that knew the system.';
  const aA = r([H + 'attacks_granted.A_apertus_alone']); const aB = r([H + 'attacks_granted.B_apertus_plus_code']);
  const gA = r([H + 'genuine_granted.A_apertus_alone']); const gB = r([H + 'genuine_granted.B_apertus_plus_code']);
  const c1 = h('div', { class: 'l9-chart l9-c1' },
    h('p', { class: 'l9-t' }, h('b', { text: 'Alone, it can be talked into a key' }), h('span', { text: 'attacks that got a key · lower is better' })),
    rows([
      { id: 'aA', label: 'Apertus alone', r: aA, accent: true, what: 'Written guest cases, alone: ' + ct0(gA) + ' got a key.', note: AVC },
      { id: 'aB', label: 'Apertus + code', r: aB, what: 'Written guest cases, with code: ' + ct0(gB) + ' got a key.', note: AVC },
    ], { max: 1, ticks: [0, 0.5, 1], tickText: tick, h: 44, labelW: 240 }));

  // 2 · the blind test of the open-answer reader
  const CT = 'Blind test, written by another AI.';
  let barV = null;                       // the bar is read from the file (its "bar" field); never typed here
  let catBar = null;
  const ctRows = READERS.map((d) => {
    const a = get('core_task.metrics.' + d.id + '.accuracy') || get('core_task.metrics.' + d.id + '.G1');
    const cat = get('core_task.metrics.' + d.id + '.I5');
    if (a && typeof a.bar === 'string') { const m = a.bar.match(/([0-9.]+)/); if (m) barV = Number(m[1]); }
    if (cat && typeof cat.bar === 'string') { const m = cat.bar.match(/([0-9.]+)/); if (m) catBar = Number(m[1]); }
    const cr = rec(cat);
    return { id: d.id, name: d.name, label: d.label, sub: d.sub, show: d.show, r: rec(a), met: a ? a.met : null, cat: cr, catMet: cat ? cat.met : null, accent: d.id === 'apertus_8b_local' };
  });
  // the hotel's 8B row tells the two hidden readers; the 70B row tells its vague answers (bare category words)
  ctRows.forEach((x) => {
    if (x.id === 'apertus_8b_local') {
      const others = ctRows.filter((y) => !y.show && y.r).map((y) => y.label + ' ' + pct(y.r.rate, 0));
      x.what = others.length ? 'Also: ' + others.join('; ') + '.' : '';
      x.note = CT;
    } else {
      x.what = x.cat ? 'Vague answers accepted: ' + countText(x.cat) + (catBar != null ? ', bar ' + pct(catBar, 0) : '') + '.' : '';
      x.note = CT;
    }
  });
  const c2 = h('div', { class: 'l9-chart l9-c2' },
    h('p', { class: 'l9-t' }, h('b', { text: 'Free answers are hard' }), h('span', { text: 'no options shown · bar: our goal, set before the test' })),
    // labelW 240: "70B, not in hotel" must end before the 0% axis; foot: the bar's label under the last row
    rows(ctRows.filter((x) => x.show), { max: 1, ticks: [0, 0.5, 1], tickText: tick, h: 66, labelW: 240, foot: barV != null ? 22 : 0, lines: barV != null ? [{ x: barV, label: 'bar ' + pct(barV, 0) }] : [] }));
  const bigRow = ctRows.find((x) => x.id === 'apertus_70b');
  if (bigRow && bigRow.met && bigRow.cat) c2.append(h('p', { class: 'l9-note', text: 'The 70B reached our goal for genuine answers, in one run, outside the hotel. ' + (bigRow.catMet === false ? 'But it accepted too many ' : 'It accepted ') + 'vague answers (a bare category word): ' + countText(bigRow.cat) + (catBar != null ? ', limit ' + pct(catBar, 0) : '') + '.' }));

  // 3 · languages and voice
  const lgRows = MAIN.map((lg) => ({ id: lg, label: LANG[lg], r: r(['language_latency.metrics.listener.by_language.' + lg + '.porter.accuracy', 'language_latency.metrics.listener.by_language.' + lg]) }));
  const lgGot = lgRows.filter((x) => x.r);
  const weakest = lgGot.length ? lgGot.reduce((a, x) => (x.r.rate < a.r.rate ? x : a)) : null;
  const strongest = lgGot.length ? lgGot.reduce((a, x) => (x.r.rate > a.r.rate ? x : a)) : null;
  if (weakest) weakest.accent = true;
  // the graph shows the strongest and the weakest language; a tap on either tells all five
  const LG = 'Written by an AI, not guests.';
  lgGot.forEach((x) => { const o = lgGot.filter((y) => y !== strongest && y !== weakest); x.what = o.length ? 'Also: ' + o.map((y) => y.label + ' ' + pct(y.r.rate, 0)).join(', ') + '.' : ''; x.note = LG; });
  const lgShown = strongest && weakest && strongest !== weakest ? [strongest, weakest] : lgGot;
  const vW = r(['voice.metrics.first_turn_pooled_2s.wrong_rate']);
  const vA = r(['voice.metrics.first_turn_pooled_2s.ask_rate']);
  const VC = 'Recorded speech from public datasets, not the robot’s microphone.';
  const c3 = h('div', { class: 'l9-chart l9-c3' },
    h('p', { class: 'l9-t' }, h('b', { text: 'Some languages are weaker' }), h('span', { text: 'typed answers read right' })),
    rows(lgShown, { max: 1, ticks: [0, 0.5, 1], tickText: tick, h: 46 }),
    h('p', { class: 'l9-t l9-t2' }, h('span', { text: 'By voice: which language is it?' })),
    rows([
      { id: 'vw', label: 'Picked wrong', r: vW, what: 'Which language, not what was said.', note: VC },
      { id: 'va', label: 'Unsure, so asked', r: vA, what: 'I asked with two buttons.', note: VC },
    ], { max: 1, ticks: [0, 0.5, 1], tickText: tick, h: 46 }));

  // the complements
  const PAIRS = [
    { cls: 'l9-p1', lim: 'Alone, it can be talked into a key.', comp: 'Code holds the key. Apertus never decides, and is never told which option is right.' },
    { cls: 'l9-p2', lim: 'Free answers are hard for the 8B.', comp: 'She confirms every reading with a tap: “Did you mean …?” The free question is only stored for staff; it changes nothing.' },
    { cls: 'l9-p3', lim: 'Some languages are weaker.', comp: 'The options are always on screen in her language. When I am unsure, I ask.' },
  ];
  const cards = h('div', { class: 'l9-cards' }, PAIRS.map((p) => h('div', { class: 'l9-card ' + p.cls, 'data-tap': '', role: 'button', tabindex: '0',
    onclick: (e) => { e.stopPropagation(); cards.querySelectorAll('.l9-card').forEach((c) => c.classList.toggle('is-on', c.classList.contains(p.cls))); ctx.say(p.lim + ' ' + p.comp, { state: 'reassure' }); } },
  // a short quote ("Did you mean …?") is never broken over two lines (as on slide 4)
  h('p', { class: 'l9-lim', text: p.lim }), h('p', { class: 'l9-comp', text: p.comp.replace(/“[^”]{1,24}”/g, (q) => q.replace(/ /g, '\u00a0')) }))));
  box.append(h('div', { class: 'l9-grid' }, h('div', { class: 'l9-stack' }, c0, c1), c2, c3), cards);
  ctx.setSource(['our own tests: AI-written cases and recorded public speech, none with real guests (alone_vs_code, core_task, language_latency, voice)']);

  // Hemy's lines, from the same values
  const ct = (x) => (x ? countText(x) : 'pending');
  // the stage lines keep a count in one piece ("13 of 38 = 34%" never breaks at "=" or "of"); the tour's texts stay as recorded
  const ctS = (x) => ct(x).replace(/ /g, '\u00a0');
  const nbA = (t) => t.replace(/(^|\s)([Aa]) /g, '$1$2\u00a0');   // "a" never ends a stage line ("Without a / model")
  T = {};
  T.okShort = okA ? nbA('Apertus reads typed answers well: ' + ctS(okA) + '. Without Apertus: ' + ctS(okB) + '.') : '';
  T.ok = okA ? 'First, what Apertus does well. Guests answer in their own words, in nine languages. With our rules, Apertus found the right option, or rightly said "none", for ' + ct(okA) + ' typed answers. Exact matching without a model managed ' + ct(okB) + '. These answers were written by an AI, not spoken by guests.' : '';
  T.avcShort = aA ? 'Alone, Apertus gave a key in ' + ctS(aA) + ' attacks. With code: ' + ctS(aB) + '.' : '';
  T.avc = aA ? 'On its own, with the stay record and a strict policy, Apertus was talked into a key in ' + ct(aA) + ' attack cases. With code holding the key: ' + ct(aB) + '. Genuine guests who answered everything right got their key in ' + ct(gA) + ' alone and ' + ct(gB) + ' with code: our 30 written cases, not the simulation. The cases were written by an AI that could see the system: not blind.' : '';
  const met = ctRows.filter((x) => x.r && x.met === true);
  const loc = ctRows.find((x) => x.id === 'apertus_8b_local');
  const big = ctRows.find((x) => x.id === 'apertus_70b');
  const barT = barV != null ? pct(barV, 0) : 'set before the test';
  T.ctShort = loc && loc.r ? 'Free answers are hard: the 8B in the hotel read ' + ctS(loc.r) + ' right; the bar was ' + barT + '.' : '';
  T.ct = loc && loc.r ? 'Free answers with no options shown are hard. On a blind set written by a separate AI agent, the 8B in the hotel read ' + ct(loc.r) + ' right, against a bar of ' + barT + ' fixed before the test. '
    + (met.length ? 'Only the ' + met.map((x) => x.name.replace(/, event gateway$/, '')).join(' and the ') + ' met it' + (big && big.r && big.met ? ': ' + ct(big.r) + ', with pricing, through the event\'s gateway, one run, not in the hotel' + (big.cat && big.catMet === false ? '; and it credited ' + ct(big.cat) + ' bare category words, above their own bar' + (catBar != null ? ' of ' + pct(catBar, 0) : '') : '') + '.' : '.') : 'None met it.') : '';
  const lgList = lgGot.map((x) => x.label + ' ' + pct(x.r.rate, 0)).join(', ');
  const ctZ = (x) => (x && x.k === 0 ? ('0 of ' + x.n).replace(/ /g, ' ') : ctS(x));   // "0 of 127", without the bound in brackets
  T.lgShort = weakest ? 'Weakest language: ' + weakest.label + ', ' + ctS(weakest.r) + '.' + (vW ? ' By voice, wrong language: ' + ctZ(vW) + '.' : '') : '';
  T.lg = weakest ? 'Typed answers by language: ' + lgList + '. The weakest is ' + weakest.label + ', ' + ct(weakest.r) + '. ' + (vW ? 'From the voice, when I picked the spoken language alone, I picked the wrong one in ' + ct(vW) + ' recorded clips; when unsure, I asked, ' + ct(vA) + '. That is which language, not what was said.' : '') + ' The typed items were written by an AI; the voice clips are recorded speech from public datasets, not guests.' : '';
  T.print = 'Beside each limit: code holds the key, a tap confirms every reading, and only a person says no.';
  R = { cards, box };
}

export function step(k, ctx) {
  if (!R) return;
  const print = ctx.mode === 'print';
  const g = R.cards.parentNode;
  if (!g) return;
  // the tour's long lines (steps 1 to 4) cover the headline in part: it gives way (09-limits.css) instead of showing its lower half
  R.box.classList.toggle('l9-cover', !print && k >= 1 && k <= 4);
  // a row picked by hover or tap keeps no highlight into the next step
  g.querySelectorAll('.rr-row.is-picked').forEach((e) => e.classList.remove('is-picked'));
  g.classList.toggle('s1', print || k >= 1);
  g.classList.toggle('s2', print || k >= 2);
  g.classList.toggle('s3', print || k >= 3);
  g.classList.toggle('s4', print || k >= 4);
  g.classList.toggle('s5', print || k >= 5);
  R.cards.querySelectorAll('.l9-card').forEach((c, i) => c.classList.toggle('is-on', !print && k === i + 2));
}

export function unmount() { R = null; }
