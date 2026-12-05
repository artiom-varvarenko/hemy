// Guided slide 6 · the evidence meter, with the product's real scoring rule. The thresholds and the cap are read from
// the engine's code (../stage/assets/engine-rules.json, written by pitch/tools/sync_engine.py from src/hemy/config.py
// and questions.py); the weights follow the formula the same file names (questions.py weights()). The released build's
// night rules (docs/night/CHANGES.md): up to 2 extra questions when the answers sit between the bars after 6; a key
// until checkout needs one right answer about the stay (else a key until 07:00); no second key for a room in one night.
// The stay and the people are illustrative (the stage deck's slide 6 uses the same questions and priors).
// Hemy thinks while the meter moves, celebrates at a key until checkout, smiles at a key until 07:00, reassures at the
// hand-over. Step 4 hands the meter to the audience: Knew it / Wrong / Don't know (K, W, D), C starts over.
// Plain pass Sat 5 Dec 12:30: the rule in three plain lines (the formula behind "The exact rule"), the two lines on the
// meter named by what they give, the weights' column headed "Meter".

import { pick as pickKey, rec, fmtN } from './lib.js';

// a plain reading of a count, computed from it (", about 3 in 5"); nothing for a small n
function plainOf(r) {
  if (!r || r.n < 20 || !r.k) return '';
  const p = r.k / r.n; const FR = [[1, 5], [1, 4], [1, 3], [2, 5], [1, 2], [3, 5], [2, 3], [3, 4], [4, 5]];
  if (p < 0.18 || p > 0.85) return '';
  let best = FR[0];
  FR.forEach((f) => { if (Math.abs(f[0] / f[1] - p) < Math.abs(best[0] / best[1] - p)) best = f; });
  return ', about ' + best[0] + ' in ' + best[1];
}

export const key = 'meter';
export const title = 'Every answer moves my meter, by a rule fixed in code.';
export const corner = '';
export const palette = 'night';
export const seconds = [30, 50];
export const facts = ['H1', 'H2', 'H4', 'H7', 'R6'];
export const css = true;
export const keys = 'K = knew it · W = wrong · D = didn\'t know · C = start over · 1/2/3 = Lena, a stranger, her friend';
export const notes = `- The meter computes with the engine's own thresholds and weight formula (read from config.py and questions.py at sync time). If the formula changed, the slide says so; then do not tap it.
- The stay and the three people are illustrative. Every number from a simulation is read from results.json with its n.
- The bars are design bars under our guessing model: "1 in 100", "1 in 1000". Never "proven", never "at most" as a guarantee (EVAL must-not 1).
- The friend is our honest limit: someone who shared her evening can get a key until 07:00 if she comes first. Lena then gets "Was this you?" (every key sends it in this build).`;

export const hemy = { x: 1660, y: 36, size: 236 };
export const bubble = { x: 950, y: 52, w: 720, tail: 'right', ty: 46 };
// a two-line stage line gets the width that breaks it between phrases (measured in Chrome), not before one last word;
// the tour's long lines and the print page keep the slide's bubble unless a step says otherwise
export const tourBubble = { x: 950, w: 720 };
export const printBubble = { x: 1020, w: 650 };   // four lines: no "A" at a line's end, no word alone on the last (measured in Chrome)

const DEF = { full: Math.log2(1000), limited: Math.log2(100), human: Math.log2(1 / 20), cap: Math.log2(20) };
let EXTRA = 2;   // HEMY_EXTRA_QUESTIONS: the build's default; at mount read from the measured setting (simulation.measured_setting.env)
const STAY = [
  { id: 'bar', topic: 'Bar: what she ordered', pg: 0.88, ps: 0.2, stay: true },
  { id: 'minibar', topic: 'Minibar: what she took', pg: 0.90, ps: 0.2, stay: true },
  { id: 'wake', topic: 'Wake-up call: what time', pg: 0.90, ps: 0.2, stay: true },
  { id: 'party', topic: 'How many guests in the room', pg: 0.97, ps: 0.377, stay: false },
  { id: 'checkout', topic: 'Check-out day', pg: 0.95, ps: 0.2, stay: false },
  { id: 'hemy', topic: 'What she asked me at check-in', pg: 0.85, ps: 0.2, stay: true },
  { id: 'rest', topic: 'Restaurant: what she ate', pg: 0.85, ps: 0.2, stay: true },
  { id: 'rs', topic: 'Room service: what she ordered', pg: 0.85, ps: 0.2, stay: true },
];
const PEOPLE = {
  lena: { name: 'Lena', long: 'Lena, the guest', answers: ['right', 'right', 'right', 'right', 'right'] },
  stranger: { name: 'A stranger', long: 'A stranger who guesses', answers: ['wrong', 'dk', 'wrong'] },
  friend: { name: 'Her friend', long: 'Her friend from the bar', answers: ['right', 'dk', 'right', 'right', 'right', 'dk'] },
};
const WORD = { right: 'knew it', wrong: 'wrong', dk: 'didn’t know' };
const TOP = 11.5; const BOT = -5.6; const PXB = 540 / (TOP - BOT);   // the meter's scale: bits to px
const yOf = (b) => (TOP - b) * PXB;

let R = null;
let BAR = DEF;

function weight(q, a) {
  if (a === 'right') return Math.min(BAR.cap, Math.max(0, Math.log2(q.pg / q.ps)));
  if (a === 'wrong') return Math.min(0, Math.log2((1 - q.pg) / (1 - q.ps)));
  return 0;
}
// the engine's stop rules for one session (CHANGES.md night defaults)
function decide(list, maxQ) {
  let s = 0; let stayRight = false;
  for (let i = 0; i < list.length; i++) {
    s += list[i].w;
    if (list[i].a === 'right' && list[i].q.stay) stayRight = true;
    if (s >= BAR.full) return { at: i, out: stayRight ? 'FULL' : 'LIMITED', s };
    if (s <= BAR.human) return { at: i, out: 'HUMAN', s };
    const n = i + 1;
    if (n >= maxQ && s >= BAR.limited) return { at: i, out: 'LIMITED', s };
    if (n >= maxQ + EXTRA) return { at: i, out: s >= BAR.limited ? 'LIMITED' : 'HUMAN', s };
  }
  return { at: list.length - 1, out: null, s };
}
const OUT = {
  FULL: { t: 'A key until check-out', hemy: 'celebrate', say: 'A key until check-out. Welcome back, Lena!' },
  LIMITED: { t: 'A key until 07:00, ID at breakfast', hemy: 'happy', say: 'A key until 07:00, and her ID at breakfast.' },
  HUMAN: { t: 'The night manager', hemy: 'reassure', say: 'Not enough. I never say no: I alert the night manager.' },
};

function render(ctx, list, d, who) {
  if (!R) return;
  const s = list.reduce((a, x) => a + x.w, 0);
  const pos = Math.max(0, Math.min(TOP, s)); const neg = Math.max(0, Math.min(-BOT, -s));
  R.pos.style.transform = 'scaleY(' + (pos / TOP).toFixed(4) + ')';
  R.neg.style.transform = 'scaleY(' + (neg / -BOT).toFixed(4) + ')';
  R.rows.forEach((row, i) => {
    const x = list[i];
    row.el.classList.toggle('is-asked', !!x);
    row.a.textContent = x ? WORD[x.a] : '';
    row.w.textContent = x ? (x.w > 0 ? '+' : x.w < 0 ? '−' : '±') + Math.abs(x.w).toFixed(2) : '';
    row.el.dataset.a = x ? x.a : '';
  });
  R.who.textContent = who || '';
  const o = d && d.out ? OUT[d.out] : null;
  R.out.textContent = o ? o.t : list.length ? 'Next question …' : '';
  R.out.dataset.out = d && d.out ? d.out : '';
  R.odds.textContent = list.length ? 'A guesser gets this far about 1 time in ' + oneIn(s) + ', by our estimate.' : '';
  R.odds.hidden = !(s > 1);
  R.pills.classList.toggle('is-off', !!(d && d.out));
}
function oneIn(bits) {
  const n = Math.pow(2, bits);
  if (n < 100) return String(Math.max(1, Math.round(n)));
  const p = Math.pow(10, Math.floor(Math.log10(n)) - 1);
  return (Math.round(n / p) * p).toLocaleString('en-US');
}

// play a person's answers one by one (instant in print or without motion)
function play(ctx, id, done) {
  if (!R) return;
  const p = PEOPLE[id];
  R.mode = id; R.list = []; stopTimers();
  R.people.forEach((b) => b.classList.toggle('is-on', b.dataset.id === id));
  const hm = ctx.hemyApi();
  const all = p.answers.map((a, i) => ({ q: STAY[i], a, w: weight(STAY[i], a) }));
  const finish = () => {
    const d = decide(R.list, R.maxQ);
    render(ctx, R.list, d, p.long);
    if (d.out && hm) hm.setState(OUT[d.out].hemy === 'celebrate' ? 'idle' : OUT[d.out].hemy);
    if (d.out && hm && OUT[d.out].hemy === 'celebrate') hm.play('celebrate');
    if (id === 'friend') { R.sim.hidden = false; R.rule.hidden = true; }
    if (done) done(d);
  };
  R.sim.hidden = true; R.rule.hidden = false;
  if (!ctx.motion) { R.list = all.slice(0, decide(all, R.maxQ).at + 1); finish(); return; }
  if (hm) hm.setState('think');
  render(ctx, R.list, null, p.long);
  let i = 0;
  const tick = () => {
    if (!R || R.mode !== id) return;
    R.list.push(all[i]); i++;
    if (hm) hm.play('nod');
    const d = decide(R.list, R.maxQ);
    if (d.out || i >= all.length) { finish(); return; }
    render(ctx, R.list, null, p.long);
    R.t = setTimeout(tick, 700);
  };
  R.t = setTimeout(tick, 500);
}
function stopTimers() { if (R && R.t) { clearTimeout(R.t); R.t = null; } }

function answer(ctx, a) {
  if (!R) return;
  if (R.mode !== 'you') { R.mode = 'you'; R.list = []; R.people.forEach((b) => b.classList.remove('is-on')); }
  const d0 = decide(R.list, R.maxQ);
  if (d0.out || R.list.length >= STAY.length) return;
  const q = STAY[R.list.length];
  const x = { q, a, w: weight(q, a) };
  R.list.push(x);
  const d = decide(R.list, R.maxQ);
  render(ctx, R.list, d, 'You, answering for someone');
  const hm = ctx.hemyApi();
  if (d.out) {
    if (hm) { hm.setState(OUT[d.out].hemy === 'celebrate' ? 'idle' : OUT[d.out].hemy); if (OUT[d.out].hemy === 'celebrate') hm.play('celebrate'); }
    ctx.say(OUT[d.out].say);
  } else {
    if (hm) hm.play('nod');
    const sign = x.w > 0 ? 'moves the meter up ' + x.w.toFixed(2) : x.w < 0 ? 'moves it down ' + (-x.w).toFixed(2) : 'does not move it';
    ctx.say(q.topic.split(':')[0] + ': "' + WORD[a] + '" ' + sign + '. ' + (STAY[R.list.length] ? 'Next: ' + STAY[R.list.length].topic.split(':')[0] + '.' : ''));
  }
}
function reset(ctx) {
  if (!R) return;
  stopTimers();
  R.mode = 'you'; R.list = [];
  R.sim.hidden = true; R.rule.hidden = false;   // the friend's simulated rate belongs to the friend's step, not to "your turn"
  R.people.forEach((b) => b.classList.remove('is-on'));
  render(ctx, [], null, 'You, answering for someone');
  const hm = ctx.hemyApi();
  if (hm) hm.setState('listen');
}

const START_OVER = 'The meter is back at the start. Answer for anyone: knew it, wrong, or didn’t know.';
export function onKey(e, ctx) {
  const k = e.key.toLowerCase();
  if (k === 'k') { answer(ctx, 'right'); return true; }
  if (k === 'w') { answer(ctx, 'wrong'); return true; }
  if (k === 'd') { answer(ctx, 'dk'); return true; }
  if (k === 'c') { reset(ctx); ctx.say(START_OVER, { play: 'nod' }); return true; }
  if (k === '1' || k === '2' || k === '3') return false;   // digits are the deck's jump keys
  return false;
}

export const guide = [
  { state: 'listen', at: '.m6-meter', bubble: { x: 1070, w: 600 }, line: 'Every answer moves my meter, by a rule fixed in code.',
    tour: 'This is my evidence meter. Every answer moves it, by a rule fixed in the code before anyone talks to me. A right answer counts by how few of tonight\'s guests could give it, a wrong one counts against, and "I don\'t know" counts zero.',
    say: 'Every answer moves the meter, by a rule fixed in code.' },
  { state: 'think', at: '.m6-person[data-id="lena"]', bubble: { x: 1183, w: 487 }, line: 'Lena knows her evening: a key until check-out.',
    tour: 'Lena remembers her evening. Five right answers carry the meter past the top bar, where a guesser would get only about 1 time in 1000 under our model. One of them is about her stay, so she gets a key until checkout.',
    say: 'Lena knows her evening: past the top bar, a key until check-out.' },
  { state: 'think', at: '.m6-person[data-id="stranger"]', bubble: { x: 1175, w: 495 }, line: 'A stranger guesses. Wrong answers sink fast.',
    tour: 'A stranger can only guess. Wrong answers cost more than right ones earn, so the meter sinks below the bottom bar. I do not refuse: I alert the night manager.',
    say: 'A stranger guesses; wrong answers sink fast, and Hemy calls the night manager.' },
  { short: false, state: 'think', at: '.m6-person[data-id="friend"]', bubble: { x: 1070, w: 600 }, tourBubble: { x: 930, w: 740 }, line: 'Her friend shared her evening. My honest limit.',
    tour: 'Her friend from the bar shared part of her evening. She can reach a key until 07:00, if she comes first. That is my honest limit. So every key sends "Was this you?" to the booking e-mail, and the room gets no second key tonight.',
    say: 'Honest limit: her friend can get a key until 07:00. So every key e-mails her "Was this you?"' },
  { state: 'listen', at: '.m6-pills', bubble: { x: 1035, w: 635 }, line: 'Your turn: answer for someone. Knew it, wrong, or don\'t know?',
    tour: 'Now you try. Answer for anyone you like: tap "Knew it", "Wrong" or "Didn\'t know" for each question, and watch the same rule move the meter.',
    print: 'Lena knew her evening: five right answers carry her past the top bar, a key until check-out. A stranger sinks to the night manager.',
    printState: 'idle',
    say: 'Your turn: tell Hemy what to answer. K, W, D.' },
];

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const { field, work } = ctx.ui.split(el);
  const r = ctx.rules && ctx.rules.bits;
  const ok = r && [r.full, r.limited, r.human, r.cap].every((v) => typeof v === 'number' && isFinite(v));
  BAR = ok ? { full: r.full, limited: r.limited, human: r.human, cap: r.cap } : DEF;
  const formulaOk = !!(ctx.rules && ctx.rules.weights && ctx.rules.weights.formula_matches);
  const maxQ = ctx.rules && typeof ctx.rules.max_questions === 'number' ? ctx.rules.max_questions : 6;
  const ex = Number(ctx.get('simulation.measured_setting.env.HEMY_EXTRA_QUESTIONS'));
  EXTRA = isFinite(ex) && ex >= 0 ? ex : 2;
  const oneInBar = (b) => '1 in ' + Math.round(Math.pow(2, b)).toLocaleString('en-US');
  // the meter: the black key card stood on end
  const pos = h('i', { class: 'm6-pos' }); const neg = h('i', { class: 'm6-neg' });
  const area = h('div', { class: 'm6-area' }, pos, neg);
  const mk = (b, cls, t1, t2, t3) => h('div', { class: 'm6-mark ' + cls, style: { top: yOf(b) + 'px' } }, h('i'), h('span', null, t1 ? h('b', { text: t1 }) : null, h('span', { text: t2 }), t3 ? h('em', { class: 'm6-model', text: t3 }) : null));
  const guesser = (b) => 'a guesser: about ' + oneInBar(b).replace('1 in', 'once in') + ' tries';
  const meter = h('div', { class: 'm6-meter' },
    h('div', { class: 'm6-card' }, h('span', { class: 'm6-card-k', text: 'Evidence' }), area),
    mk(BAR.full, 'is-full', 'Key until check-out', '', guesser(BAR.full)), mk(BAR.limited, 'is-lim', 'Key until 07:00', '', guesser(BAR.limited)),
    mk(0, 'is-zero', '', 'start'), mk(BAR.human, 'is-human', '', 'below: the night manager'));
  area.style.setProperty('--zero', yOf(0) + 'px');
  const out = h('p', { class: 'm6-out' });
  const odds = h('p', { class: 'm6-odds' });
  field.append(h('div', { class: 'm6-fieldbox' }, meter, out, odds));
  // work column
  work.classList.add('m6-work');
  const people = Object.keys(PEOPLE).map((id) => h('button', { class: 'm6-person', type: 'button', dataset: { id }, text: PEOPLE[id].name,
    onclick: (e) => { e.stopPropagation(); play(ctx, id, (d) => ctx.say(PEOPLE[id].long + ': ' + OUT[d.out || 'HUMAN'].t.charAt(0).toLowerCase() + OUT[d.out || 'HUMAN'].t.slice(1) + '.')); } }));
  const who = h('p', { class: 'm6-who' });
  const rows = STAY.map((q) => {
    const a = h('span', { class: 'm6-a' }); const w = h('span', { class: 'm6-w n' });
    const el2 = h('li', { class: 'm6-row' }, h('span', { class: 'm6-q', text: q.topic }), a, w);
    return { el: el2, a, w };
  });
  const head = h('li', { class: 'm6-row m6-head', 'aria-hidden': 'true' }, h('span', { text: 'Question' }), h('span', { text: 'Answer' }), h('span', { class: 'm6-w', text: 'Meter' }));
  const list = h('ol', { class: 'm6-list' }, [head].concat(rows.map((x) => x.el)));
  const pill = (a, t, k) => h('button', { class: 'm6-pill', type: 'button', text: t, title: k, onclick: (e) => { e.stopPropagation(); answer(ctx, a); } });
  const pills = h('div', { class: 'm6-pills' }, pill('right', 'Knew it', 'K'), pill('wrong', 'Wrong', 'W'), pill('dk', 'Didn’t know', 'D'),
    h('button', { class: 'm6-pill is-reset', type: 'button', text: 'Start over', onclick: (e) => { e.stopPropagation(); reset(ctx); ctx.say(START_OVER, { play: 'nod' }); } }));
  // the rule in plain words on the slide; the formula from the engine's code behind a tap ("The exact rule")
  const formula = h('span', { class: 'm6-formula', hidden: true, text: 'From the engine\'s code: right adds log2(p guest ÷ p stranger), at most ' + BAR.cap.toFixed(2) + '; wrong adds log2((1 − p guest) ÷ (1 − p stranger)); “I don’t know” adds 0. Up to ' + maxQ + ' questions' + (EXTRA > 0 ? ', ' + EXTRA + ' more while between the bars.' : '.') });
  const plain = h('span', { class: 'm6-plain' }, h('span', { text: 'Right answer: up, more if it is hard to guess.' }), h('span', { text: 'Wrong answer: down, by more.' }), h('span', { text: '“I don’t know”: no move.' }));
  const exact = h('button', { class: 'm6-exact', type: 'button', text: 'The exact rule', onclick: (e) => { e.stopPropagation(); const f = formula.hidden; formula.hidden = !f; plain.hidden = f; exact.textContent = f ? 'In plain words' : 'The exact rule'; } });
  const rule = formulaOk ? h('div', { class: 'm6-rule' }, plain, formula, exact)
    : h('p', { class: 'm6-rule', text: 'The weight formula in the engine changed since this slide was built: the meter is shown, but it no longer matches the product.' });
  const sim = h('p', { class: 'm6-sim', hidden: true });
  const w6 = pickKey(ctx.get, ['simulation.metrics.personas.demo_watcher.any_key']);
  const wr = w6 && rec(w6.v);
  sim.textContent = wr ? 'In simulation, someone who watched the guest all evening and came first got a key in ' + fmtN(wr.k) + ' of ' + fmtN(wr.n) + ' tries' + plainOf(wr) + ' (our own test cases).' : 'Simulated rate for someone who watched her evening: pending.';
  work.append(h('div', { class: 'm6-people' }, people), who, list, pills, rule, sim);
  if (!formulaOk) { pills.hidden = true; people.forEach((b) => { b.disabled = true; }); }
  ctx.setSource(['Made-up stay and people. Bars and rule: Hemy\'s own code.']);
  R = { pos, neg, rows, out, odds, who, people, pills, sim, rule, list: [], mode: null, t: null, maxQ };
  render(ctx, [], null, '');
}

export function step(k, ctx) {
  if (!R) return;
  stopTimers();
  const hm = ctx.hemyApi();
  if (ctx.mode === 'print') { play(ctx, 'lena'); return; }
  if (k === 0) { R.mode = null; R.list = []; R.sim.hidden = true; R.rule.hidden = false; R.people.forEach((b) => b.classList.remove('is-on')); render(ctx, [], null, ''); return; }
  if (k === 1) play(ctx, 'lena');
  else if (k === 2) play(ctx, 'stranger');
  else if (k === 3) play(ctx, 'friend');
  else if (k === 4) { reset(ctx); if (hm) hm.setState('listen'); }
}

export function unmount() { stopTimers(); R = null; }
