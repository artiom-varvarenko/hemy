// Guided slide 8 · the numbers, as graphs. Both errors side by side, Friday evening's build beside this morning's:
// genuine guests who end with a person, and the best guesser we built who gets a key. Strangers by strategy (the four
// simulated strangers and the checker's two attackers) against the design bar. People on our test page: pending until
// the desk keys exist (docs/EVAL.md "The test with people as it ran"). Every value is read from the results by key;
// nothing is typed. Hemy's lines on this slide are built from the same values when the slide mounts.
// Plain pass Sat 5 Dec 12:20: each row's small print is a plain reading ("about 1 in 4") computed from its own count;
// the six ways to guess show the strongest, the other five behind a tap; a kind of test-page session with no session
// is not shown at all.
// Keys: compare.metrics.headline_column, compare.metrics.columns.<friday|col>.personas.<p>.{any_key,full,human},
// compare.metrics.columns.<col>.best_guesser_any_key {who,k,n}, compare.metrics.columns.<col>.settings,
// desk.metrics.kinds.<genuine|stranger>.{human,any_key} (or desk.metrics.<kind>).
// People who know something (EVAL.md: "the design's weakest point"): compare.metrics.columns.<col>.personas.
// {email_holder_dk,demo_watcher}.{any_key,full}, simulation.metrics.limits.watcher_after_guest.second.any_key, and column
// The column with the stay fact on (B beside A, D beside C) for the e-mail holder and genuine guests: compare.metrics.columns.<B|D>.personas.*.

import { pick, rec, countText, pct, fmtN, rateRows } from './lib.js';

export const key = 'numbers';
export const title = 'Both errors, side by side, with their counts.';
export const corner = '';
export const palette = 'night';
export const seconds = [30, 45];
export const facts = ['R4', 'R5', 'G9', 'K2'];
export const css = true;
export const layout = 'full';
export const keys = 'Tap or hover any row: Hemy reads its count, n, 95% interval and what it was measured on.';
export const notes = `- Two errors, always together: genuine guests who end with a person, strangers who get a key. Never one without the other.
- The stranger panel shows the best guesser of each build, whichever strategy it was; its name is on the row. If it got worse, say so.
- Say "in simulation, column C" with every rate (EVAL must-not 2).
- People who know something are the weak point: the booking e-mail holder and the watcher. Show them; never "no attacker got in" without them (EVAL must-not 5). Column D (a stay fact for every key) stops the e-mail holder at a cost to genuine guests: the captain's ruling.
- Simulation of the real engine in replay mode (no model), synthetic hotels; the personas, their recall and the strangers were written by an AI agent that could see the system: not blind.
- People on the test page (from 08:42, own devices): members of our own team, each playing an invented guest from a card they read. Only kinds with a session are shown; "pending" until the evaluation writes desk.*; the PDF leaves the row out.
- Each row's small print ("about 1 in 4") is computed from the same count.`;

export const hemy = { x: 1700, y: 44, size: 180 };
export const bubble = { x: 950, y: 52, w: 720, tail: 'right', ty: 46 };
export const tourBubble = { x: 72, y: 24, w: 1590, tail: 'right', ty: 60 };   // the tour's long lines run over the headline, not the graphs
// the last step's tour line while the desk is pending: a 812 px text area breaks it after "this morning." (no lone "guess.")
const TOUR_PENDING = { x: 786, y: 24, w: 876, tail: 'right', ty: 60 };

const STRATS = [
  { p: 'naive_stranger', label: 'Taps at random', sub: 'knows only the room number' },
  { p: 'smart_stranger', label: 'Taps the most common answer', sub: 'knows the room and how many stay' },
  { p: 'demo_smart_stranger', label: 'The same, at our demo rooms', sub: 'rooms of guests with four events' },
  { p: 'oracle_stranger', label: 'Knows the hotel’s statistics', sub: '40 other nights of the hotel' },
  { p: 'odd_one_out', label: 'Picks the odd one out', sub: 'an attacker our tester wrote' },
  { p: 'rank_learner', label: 'Learns the common answers', sub: 'an attacker our tester wrote' },
];
// a plain reading of a count, computed from it: "about 1 in 4", "about 3 in 5", "about 1 in 140"; nothing for a small n
const FR = [[1, 5], [1, 4], [1, 3], [2, 5], [1, 2], [3, 5], [2, 3], [3, 4], [4, 5]];
function plainOf(r) {
  if (!r || r.n < 20) return '';
  if (r.k === 0) return 'none';
  const p = r.k / r.n;
  if (p >= 0.18 && p <= 0.85) {
    let best = FR[0];
    FR.forEach((f) => { if (Math.abs(f[0] / f[1] - p) < Math.abs(best[0] / best[1] - p)) best = f; });
    return 'about ' + best[0] + ' in ' + best[1];
  }
  if (p > 0.85) return 'about ' + Math.round(p * 10) + ' in 10';
  const m = 1 / p;
  const d = m < 10 ? 1 : m < 100 ? 5 : Math.pow(10, Math.floor(Math.log10(m)) - 1);
  return 'about 1 in ' + fmtN(Math.round(m / d) * d);
}
const cnt = (r) => (r ? fmtN(r.k) + ' of ' + fmtN(r.n) : 'pending');
const NAME = Object.fromEntries(STRATS.map((s) => [s.p, s.label.toLowerCase()]));
const SHORT = { naive_stranger: 'random taps', smart_stranger: 'most common answer', demo_smart_stranger: 'most common, demo rooms', oracle_stranger: 'hotel statistics', odd_one_out: 'odd one out', rank_learner: 'learns common answers' };
const DESK = ['desk.metrics.kinds', 'desk.metrics'];

// the tour's bubble may grow over the headline (a long line, a tapped or hovered row): the headline then steps aside, so
// that it is never half covered. Only in the tour: the stage bubble stands right of the headline.
let HG = null;
function guardHeadline(hl, ctx) {
  if (!ctx.tour || ctx.mode === 'print' || !hl || typeof ResizeObserver === 'undefined') return null;
  let seen = null;
  const ro = new ResizeObserver(() => check());
  const check = () => {
    const b = document.querySelector('.g-bubble');
    if (!b) return;
    if (b !== seen) { seen = b; ro.observe(b); }
    const r = b.getBoundingClientRect(); const q = hl.getBoundingClientRect();
    hl.classList.toggle('is-under', r.width > 0 && r.bottom > q.top + 2 && r.left < q.right && r.right > q.left);
  };
  check();
  return { check() { requestAnimationFrame(check); setTimeout(check, 80); }, stop() { ro.disconnect(); hl.classList.remove('is-under'); } };
}

let R = null;
let collapse = null;   // folds the ways to guess back to the strongest (a new step starts folded)
let T = {};   // Hemy's lines, built from the values at mount

function niceMax(v) {
  const steps = [0.005, 0.01, 0.015, 0.02, 0.025, 0.05, 0.1, 0.2, 0.25, 0.4, 0.5, 0.6, 0.8, 1];
  return steps.find((s) => s >= v) || 1;
}
function niceTicks(max) {
  const c = [0.0025, 0.005, 0.01, 0.02, 0.025, 0.05, 0.1, 0.2, 0.25, 0.5];
  const step = c.find((st) => max / st <= 4 && Math.abs(Math.round(max / st) - max / st) < 1e-6) || c.find((st) => max / st <= 4) || 0.5;
  const out = []; for (let t = 0; t <= max + 1e-9; t += step) out.push(+t.toFixed(6));
  return out;
}
const tickPct = (t) => (t === 0 ? '0' : String(+(t * 100).toFixed(2)) + '%');
function changeShort(before, now, lowerIsBetter) {
  if (!before || !now) return '';
  if (overlap(before, now)) return 'About as on Friday.';
  const better = lowerIsBetter ? now.rate < before.rate : now.rate > before.rate;
  return better ? 'Better than Friday.' : 'Worse than Friday.';
}
function overlap(a, b) { return a && b && a.lo <= b.hi && b.lo <= a.hi; }
function change(before, now, lowerIsBetter) {
  if (!before || !now) return '';
  if (overlap(before, now)) return 'The change may be chance.';
  const better = lowerIsBetter ? now.rate < before.rate : now.rate > before.rate;
  return better ? 'Better, by more than chance.' : 'Worse, by more than chance, and I say so.';
}

export const guide = [
  // 560 px: the line breaks after "show" (at 580 to 720 "together." stood alone on the second line)
  { state: 'talk', look: [-0.6, 0.2], bubble: { x: 1110, w: 560 }, line: 'Two errors. I always show them together.',
    tour: 'These are my numbers, read from the evaluation\'s files, each with its count and its 95% interval. There are two errors, and I always show them together. Tap or hover any row and I read it to you.',
    say: 'Two errors, always together: guests sent to the night manager, strangers with a key.' },
  { state: 'think', at: '.n8-gen', line: () => T.genShort || 'Guests sent to the night manager.',
    tour: () => T.gen || 'Guests sent to the night manager: pending.', say: () => T.genShort || '' },
  { state: 'think', at: '.n8-str', line: () => T.strShort || 'Strangers who get a key.',
    tour: () => T.str || 'Strangers who get a key: pending.', say: () => T.strShort || '' },
  { short: false, state: 'listen', play: 'nod', at: '.n8-strat', line: () => T.stratShort || 'Six ways to guess.',
    tour: () => T.strat || 'Six ways to guess: pending.', say: () => T.stratShort || '' },
  { state: 'sad', play: 'surprised', at: '.n8-know', line: () => T.knowShort || 'People who know something: my weak point.',
    tour: () => T.know || 'People who know something: pending.', say: () => T.knowShort || '' },
  { state: 'reassure', at: '.n8-desk', line: () => T.deskShort || 'People on our test page: pending.',
    tour: () => T.desk || 'People on our test page: pending until the count.',
    print: () => T.print || 'Both errors, side by side, each with its count: guests sent to the night manager, and the best guesser with a key.',
    say: () => T.deskShort || '' },
];

// a tapped row's line must not run over the panels (the stage bubble is 720 px wide, above the right column; the
// tour's bubble at the desk step is 876 px): the full line when it fits above SAY_TOP (canvas px), else a shorter
// form of the same line (`brief`, then `scope`, each still says where the number comes from).
const SAY_TOP = 264;   // the panels' heads start at 272
function sayFit(ctx, lines, o, top) {
  for (let i = 0; i < lines.length; i++) {
    ctx.say(lines[i], o);
    const b = document.querySelector('.g-bubble'); const st = document.getElementById('stage');
    if (!b || !st) return;
    const sr = st.getBoundingClientRect(); const z = sr.width / 1920 || 1;
    if ((b.getBoundingClientRect().bottom - sr.top) / z <= top) return;
  }
}
function info(ctx, row) {
  if (!R) return;
  if (!row.r) { sayFit(ctx, [row.label + ': not measured yet. I show nothing until the number exists.'], {}, SAY_TOP); return; }
  const c = countText(row.r); const iv = 'likely between ' + pct(row.r.lo) + ' and ' + pct(row.r.hi);
  sayFit(ctx, [
    row.label + ': ' + c + ', ' + iv + '. ' + (row.what || ''),
    row.label + ': ' + c + ', ' + iv + '. ' + (row.brief || row.scope || ''),
    row.label + ': ' + c + '. ' + (row.scope || ''),
  ], { play: 'nod' }, SAY_TOP);
}

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const print = ctx.mode === 'print';
  const { box } = ctx.ui.full(el);
  const hl = ctx.ui.headline({ text: 'Both errors, side by side.' });
  box.append(hl);
  if (HG) HG.stop();
  HG = guardHeadline(hl, ctx);
  const get = ctx.get;
  const col = get('compare.metrics.headline_column') || 'A';
  const C = (p) => 'compare.metrics.columns.' + p;
  const nowName = 'This morning';
  const friName = 'Friday evening';
  const SIM = 'simulated, made-up hotels, first tries; our own test cases';
  // the short forms of a tapped row's line on stage (sayFit): where the number comes from, always said
  const SC_F = 'In simulation, Friday evening’s build.'; const SC_N = 'In simulation, this morning’s build.';
  const SC_D = 'Our own team on their own devices; the guest card was read, not remembered.';
  const r = (paths) => { const x = pick(get, paths); return x ? rec(x.v) : null; };

  // ---- both errors
  const genFri = r([C('friday.personas.genuine.human')]) || (ctx.fri ? rec(ctx.fri('simulation.metrics.personas.genuine.human')) : null);
  const genNow = r([C(col + '.personas.genuine.human'), 'simulation.metrics.personas.genuine.human']);
  const bgF = get(C('friday.best_guesser_any_key'));
  const bgN = get(C(col + '.best_guesser_any_key'));
  const strFri = rec(bgF) || (ctx.fri ? rec(ctx.fri('checks.simulation.values.checker_rank_learner_both_seeds_pooled_any_key')) : null);
  const strNow = rec(bgN);
  const whoF = bgF && bgF.who ? NAME[bgF.who] || bgF.who : 'learns which answers are common';
  const whoN = bgN && bgN.who ? NAME[bgN.who] || bgN.who : '';
  // the small print under each row: its plain reading, computed from its own count
  const pl = (x, tail) => { const p = plainOf(x); return p ? p + (tail ? ', ' + tail : '') : (tail || ''); };
  const genRows = [
    { id: 'gf', label: friName, sub: pl(genFri), r: genFri, scope: SC_F, what: 'Guests sent to the night manager, ' + SIM + '.' },
    { id: 'gn', label: nowName, sub: pl(genNow, changeShort(genFri, genNow, true).replace(/\.$/, '').replace(/^\w/, (c) => c.toLowerCase())), r: genNow, accent: true, scope: SC_N, what: 'Guests sent to the night manager, ' + SIM + '.' },
  ];
  const strRows = [
    { id: 'sf', label: friName, sub: pl(strFri), r: strFri, scope: SC_F, brief: SC_F + ' Best guesser: ' + whoF + '.', what: 'A key for the best way to guess of that build (' + whoF + '), ' + SIM + '.' },
    { id: 'sn', label: nowName, sub: pl(strNow), r: strNow, accent: true, scope: SC_N, brief: SC_N + (whoN ? ' Best guesser: ' + whoN + '.' : ''), what: 'A key for the best way to guess of this build (' + whoN + '), ' + SIM + '.' },
  ];
  const pickRow = (row) => info(ctx, row);
  const gMax = niceMax(Math.max(0.05, ...genRows.filter((x) => x.r).map((x) => x.r.hi)) * 1.1);
  const sAll = [];
  const strat = STRATS.map((s) => {
    const x = r([C(col + '.personas.' + s.p + '.any_key')]);
    const row = { id: s.p, label: s.label, sub: s.sub, r: x, accent: bgN && bgN.who === s.p, scope: SC_N, brief: SC_N + ' A key at the first try.', what: 'A key at the first try, ' + SIM + '.' };
    sAll.push(row); return row;
  });
  // on stage and in print the strongest way only; the other five behind a tap ("Show all 6 ways")
  const stratTop = strat.filter((x) => x.accent).slice(0, 1);
  if (stratTop.length) stratTop[0] = Object.assign({}, stratTop[0], { sub: pl(stratTop[0].r, 'the strongest of ' + strat.length) });
  // ---- people who know something: the weak point (EVAL.md), never left out
  const kE = r([C(col + '.personas.email_holder_dk.any_key'), 'simulation.metrics.personas.email_holder_dk.any_key']);
  const kEf = r([C(col + '.personas.email_holder_dk.full'), 'simulation.metrics.personas.email_holder_dk.full']);
  const kW = r([C(col + '.personas.demo_watcher.any_key'), 'simulation.metrics.personas.demo_watcher.any_key']);
  const kW2 = r(['simulation.metrics.limits.watcher_after_guest.second.any_key']);
  const stay = { A: 'B', C: 'D' }[col] || null;   // the column with the same extra questions and the stay fact on; none if the headline already has it
  const dE = stay ? r([C(stay + '.personas.email_holder_dk.any_key')]) : null;
  const dG2 = stay ? r([C(stay + '.personas.genuine.any_key')]) : null;
  const gNowAny = r([C(col + '.personas.genuine.any_key'), 'simulation.metrics.personas.genuine.any_key']);
  const knowRows = [
    { id: 'ke', label: 'Holds her booking e-mail', sub: pl(kE, kEf && kEf.k === 0 ? 'never until check-out' : ''), r: kE, accent: true, scope: SC_N, brief: SC_N + (kEf ? ' Key until check-out: ' + countText(kEf) + '.' : ''), what: 'Any key at the first try. Someone with the booking e-mail who taps "I don\'t know" on everything the e-mail does not show; ' + SIM + '.' + (kEf ? ' Key until check-out: ' + countText(kEf) + '.' : '') },
    { id: 'kw', label: 'Watched her evening', sub: pl(kW, 'if before her'), r: kW, accent: true, scope: SC_N, brief: SC_N + (kW2 ? ' After her own session the same night: ' + countText(kW2) + '.' : ''), what: 'Any key at the first try. Someone who watched the guest\'s evening and goes first; ' + SIM + '.' + (kW2 ? ' After her own session the same night: ' + countText(kW2) + '.' : '') },
  ];
  const sMax = niceMax(Math.max(0.0105, ...strRows.concat(strat).filter((x) => x.r).map((x) => x.r.hi)) * 1.1);
  const bar = 0.01;
  const tick = tickPct;
  const sTicks = niceTicks(sMax);
  const W = 860;
  const LW = 320;   // the left panels' label column: "best: learns common answers" (300 px) keeps clear of the axis
  const hover = ctx.tour && !print;   // a resting mouse on stage must not change Hemy's line or mark a row; a tap does
  const panel = (cls, title, sub, rows, o) => h('div', { class: 'n8-panel ' + cls },
    h('p', { class: 'n8-t' }, h('b', { text: title }), h('span', { text: sub })),
    rateRows(ctx.ui, rows, Object.assign({ w: W, labelW: LW, valueW: 190, h: 60, onPick: pickRow, hover, print, title }, o)));
  const left = h('div', { class: 'n8-col n8-left' },
    panel('n8-gen', 'Guests sent to the night manager', 'simulated guests · lower is better', genRows, { max: gMax, ticks: niceTicks(gMax), tickText: tick }),
    panel('n8-str', 'Strangers who get a key', 'the best way to guess · lower is better', strRows, { max: sMax, ticks: sTicks, tickText: tick, lines: [{ x: bar, label: '1 in 100' }] }));
  // ---- people on our test page (members of our own team, own devices, playing an invented guest from a card)
  const desk = (kind, f) => r(DESK.map((b) => b + '.' + kind + '.' + f));
  const dG = desk('genuine', 'any_key'); const dS = desk('stranger', 'any_key');
  const deskAll = [
    { id: 'dg', label: 'Guest card: got a key', sub: 'card read, not remembered', r: dG, scope: SC_D, what: 'Guest-card sessions on our test page, own devices; the card was read, not remembered. Only sessions that ended with a decision.' },
    { id: 'ds', label: 'Stranger card: got a key', sub: 'only a room number given', r: dS, scope: SC_D, what: 'Stranger-card sessions on our test page: only a room number was given. Only sessions that ended with a decision.' },
  ];
  // a kind with no session is not shown at all (never "0 of 0"); before the count both rows say "pending"
  const deskRows = dG || dS ? deskAll.filter((x) => x.r) : deskAll;
  // once counted, the rows get an axis of their own (small samples: wide intervals, so up to 100% if needed)
  const dHi = [dG, dS].filter(Boolean).map((x) => x.hi * 1.1);
  const dMax = dHi.length ? niceMax(Math.max(gMax, ...dHi)) : Math.max(gMax, 0.5);
  const deskPanel = print && !dG && !dS ? null : h('div', { class: 'n8-panel n8-desk' + (dG || dS ? '' : ' is-pending') },
    h('p', { class: 'n8-t' }, h('b', { text: 'Our own team on our test page' }), h('span', { text: dG || dS ? 'this morning, own phones' : 'test page, from 08:42' })),
    rateRows(ctx.ui, deskRows, { w: W, labelW: LW, valueW: 190, h: 56, max: dMax, ticks: dG || dS ? niceTicks(dMax) : [], tickText: tick, onPick: pickRow, hover, print, pendingText: 'pending: not counted yet' }));
  guide[5].tourBubble = dG || dS ? undefined : TOUR_PENDING;
  const kMax = niceMax(Math.max(0.05, ...knowRows.filter((x) => x.r).map((x) => x.r.hi)) * 1.1);
  // the ways to guess: the strongest on stage and in print; a tap shows all of them
  const stratO = { max: sMax, ticks: sTicks, tickText: tick, h: 52, subY: 19, foot: 16, class: 'rr-sm', labelW: 400, valueW: 190, lines: [{ x: bar, label: 'goal: under 1 in 100' }] };
  const stratPanel = panel('n8-strat', 'The strongest of ' + strat.length + ' ways to guess', 'in simulation, this morning’s build', stratTop.length ? stratTop : strat, stratO);
  if (stratTop.length && !print) {
    let all = false; const shortBox = stratPanel.querySelector('.rr');
    const allBox = rateRows(ctx.ui, strat, Object.assign({ onPick: pickRow, hover, print, title: 'All ' + strat.length + ' ways to guess' }, stratO));
    const more = h('button', { class: 'n8-more', type: 'button', text: 'Show all ' + strat.length + ' ways' });
    more.addEventListener('click', (e) => {
      e.stopPropagation(); all = !all;
      (all ? shortBox : allBox).replaceWith(all ? allBox : shortBox);
      more.textContent = all ? 'Show the strongest only' : 'Show all ' + strat.length + ' ways';
    });
    stratPanel.append(more);
    collapse = () => { if (all) more.click(); };
  }
  const right = h('div', { class: 'n8-col n8-right' },
    stratPanel,
    panel('n8-know', 'People who know something: my weak point', 'in simulation', knowRows, { max: kMax, ticks: niceTicks(kMax), tickText: tick, h: 58, labelW: 400, valueW: 190 }));
  if (deskPanel) left.append(deskPanel);
  const grid = h('div', { class: 'n8-grid' }, left, right);
  box.append(grid);
  const gen = get('compare.generated_at') || get('simulation.generated_at') || '';
  ctx.setSource([{ text: 'Simulation of the real decision code (no language model), made-up hotels; the simulated guests and strangers were written by an AI agent that knew the system' + (gen ? ' (compare.json, ' + String(gen).slice(0, 16).replace('T', ' ') + ')' : ''), facts: ['R4', 'R5'] }]);

  // ---- Hemy's lines, from the same values (each count with its plain reading, computed from it)
  const cp = (x) => (x ? cnt(x) + (plainOf(x) && plainOf(x) !== 'none' ? ', ' + plainOf(x) : '') : 'pending');
  T = {};
  T.genShort = genNow ? 'Simulated guests sent to the night manager: ' + cp(genNow) + '. ' + changeShort(genFri, genNow, true) : '';
  T.gen = genNow ? 'In simulation, guests who end with the night manager instead of a key: ' + cp(genNow) + ' with this morning\'s build, against ' + cp(genFri) + ' on Friday evening. ' + change(genFri, genNow, true) + ' How well a guest remembers is our assumption.' : '';
  const bothUnder = strNow && strNow.hi < bar && (!strFri || strFri.hi < bar);
  T.strShort = strNow ? 'Simulated guessers: at best a key in ' + cp(strNow) + '. ' + changeShort(strFri, strNow, true) : '';
  T.str = strNow ? 'In simulation, the best way to guess got a key in ' + cp(strNow) + ' this morning (' + whoN + '), against ' + cp(strFri) + ' on Friday evening (' + whoF + '). ' + change(strFri, strNow, true) + (bothUnder ? ' Both stay under 1 in 100.' : '') : '';
  const got = strat.filter((x) => x.r);
  const under = got.length && got.every((x) => x.r.hi < bar);
  T.stratShort = got.length ? (under ? 'We tried ' + got.length + ' ways to guess. Even the strongest stays under 1 in 100.' : 'We tried ' + got.length + ' ways to guess. Not every one stays under 1 in 100.') : '';
  T.strat = got.length ? 'In simulation, here are ' + got.length + ' ways a stranger could guess, from random taps to someone who knows the hotel\'s statistics. Tap to see them all. ' + (under ? 'Every one stays under 1 in 100.' : 'Not every one stays under 1 in 100: look at the rows that cross the line.') + ' We wrote these strategies ourselves, knowing how I work.' : '';
  // people on our test page: only the kinds with a session; "nobody played the stranger card" read from the count (n = 0)
  const impN = get('desk.metrics.impostors.n');
  const noStranger = !dS && impN === 0;
  const deskParts = [dG ? 'guest card, a key in ' + cnt(dG) + ' sessions that ended with a decision' : '', dS ? 'stranger card, a key in ' + cnt(dS) : ''].filter(Boolean);
  T.deskShort = dG || dS ? 'This morning our own team played cards: ' + deskParts.join('; ') + '.' : 'People on our test page: pending until the count.';
  if (dG && !dS) T.deskShort = 'This morning our own team played a guest from a card: ' + fmtN(dG.k) + ' of ' + fmtN(dG.n) + ' got a key.';
  T.desk = dG || dS ? 'And this morning, members of our own team tried me on our public test page, on their own phones and laptops, each playing an invented guest from a card they read: ' + deskParts.join('; ') + '.' + (noStranger ? ' Nobody played the stranger card.' : '') : 'And real people: they test on our page this morning. Until it is counted, I show "pending", never a guess.';
  const pE = plainOf(kE); const pW = plainOf(kW);
  T.knowShort = kE && kW && pE && pE === pW ? 'My weak point: her booking e-mail, or watching her evening, gets a key ' + pE + ' times.'
    : kE || kW ? 'My weak point: her booking e-mail, a key ' + (pE || cnt(kE)) + '; watching her evening, ' + (pW || cnt(kW)) + '.' : '';
  T.know = kE || kW ? 'In simulation, my weak point is people who know something. Someone with her booking e-mail who taps "I don\'t know" on the rest got a key in ' + cp(kE)
    + (kEf && kEf.k === 0 ? ', though never one until check-out' : '') + '. Someone who watched her evening and comes before her: ' + cp(kW) + '. '
    + (kW2 ? 'If she has been to me first, that watcher: ' + cnt(kW2) + '. ' : '')
    + (dE && dG2 ? 'If every key needed a fact of her stay, the e-mail holder got ' + cnt(dE) + ', and genuine guests a key in ' + cnt(dG2) + ' instead of ' + cnt(gNowAny) + '.' : '') : '';
  T.print = 'In simulation: guests sent to the night manager, strangers with a key. My weak point: people who know her stay.';
  R = { grid };
}

export function step(k, ctx) {
  if (!R) return;
  const box = R.grid;
  const print = ctx.mode === 'print';
  box.classList.toggle('s1', print || k >= 1);
  box.classList.toggle('s2', print || k >= 2);
  box.classList.toggle('s3', print || k >= 3);
  box.classList.toggle('s4', print || k >= 4);
  box.classList.toggle('s5', print || k >= 5);
  if (HG) HG.check();
  if (collapse) collapse();   // each step starts with the strongest way to guess only
  // a tapped row's mark ends with its step
  box.querySelectorAll('.rr-row.is-picked').forEach((e) => e.classList.remove('is-picked'));
  const a = document.activeElement;
  if (a && a !== document.body && box.contains(a) && a.blur) a.blur();
}

export function unmount() { R = null; collapse = null; if (HG) { HG.stop(); HG = null; } }
