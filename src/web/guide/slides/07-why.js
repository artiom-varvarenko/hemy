// Guided slide 7 · why this approach: the other ways to check a guest at night against what 1 a.m. demands, and,
// fairly, what each of them does better. Tap a column: why the night demands it. Tap a row: what that way does better
// and where it fails at 1 a.m. Tap a cell: the reason. Sources: FACTS A3 (phone reachability), D1 (NIST SP 800-63A-4 on
// knowledge-based verification), D11 (temi's SDK has face recognition), E1/E3/E4 (biometric data; a non-biometric
// alternative is required), Helbling's workshop ("doesn't require extra things"); pitch/story-no-biometrics.md.

import { rec, countText } from './lib.js';

export const key = 'why';
export const title = 'Why questions about her stay, and what the other ways do better.';
export const corner = '';
export const palette = 'night';
export const seconds = [25, 40];
export const facts = ['A3', 'D1', 'D11', 'E1', 'E3', 'E4', 'B5'];
export const css = true;
export const layout = 'full';
export const keys = 'Tap a column (why the night needs it), a row (what that way does better) or a cell (the reason).';
export const notes = `- Fair, not a sales table: the last column says what each other way does better. Say it.
- Never "illegal" for face checks; say: sensitive data, and the hotel must offer a way in without it anyway (E4). Never "temi can't do faces": its SDK can (D11).
- NIST SP 800-63A-4: knowledge-based verification SHALL NOT be used for identity verification (D1). Our answer: the hotel identified her at check-in; Hemy only reconnects her to her own stay, opens only her room, and staff see her ID at breakfast after a key until 07:00.`;

export const hemy = { x: 1700, y: 44, size: 180 };
export const bubble = { x: 950, y: 52, w: 720, tail: 'right', ty: 46 };
export const printBubble = { x: 1010, w: 660 };   // the print line in four lines with no "A" at a line's end (measured in Chrome)
export const tourBubble = { x: 72, y: 24, w: 1590, tail: 'right', ty: 60 };   // the tour's long lines run over the headline, not the graphs

// the night's demands (columns)
const COLS = [
  { id: 'hands', t: 'Empty hands', why: 'At 1 a.m. her phone, card and ID are in the room. A check that needs any of them fails the guest who needs it.' },
  { id: 'memo', t: 'Nothing to memorise', why: 'Nobody remembers a code chosen days ago, and an extra step at check-in burdens every guest for a lockout that may never happen.' },
  { id: 'doc', t: 'No document', why: 'Her ID is in the room, with her phone and her key card.' },
  { id: 'bio', t: 'No biometric data', why: 'A face template is sensitive data, even for a one-to-one check, and the hotel must still offer a way in without it.' },
  { id: 'inside', t: 'Runs inside the hotel', why: 'Her answers and her voice should not leave the building. Only an alert and a notice do.' },
  { id: 'alone', t: 'Nobody at the desk', why: 'Small hotels have nobody at the desk at night. Waking someone for every lockout is what we want to avoid.' },
];
// Y = yes, P = partly, N = no; per column, with the reason
const ROWS = [
  { id: 'id', t: 'ID scan at a kiosk', c: { hands: ['N', 'her ID is in the room'], memo: ['Y', ''], doc: ['N', 'it is the document'], bio: ['Y', 'if it reads only the document'], inside: ['Y', 'a reader can run locally'], alone: ['Y', ''] },
    better: 'Strongest proof of who she is.' },
  { id: 'face', t: 'Face match', c: { hands: ['Y', 'her face is with her'], memo: ['Y', ''], doc: ['P', 'needs her ID photo or a photo taken at check-in'], bio: ['N', 'a face template is sensitive data'], inside: ['Y', 'temi’s own SDK can match faces on the robot'], alone: ['Y', ''] },
    better: 'Fast; the robot can already do it.' },
  { id: 'sms', t: 'Code by SMS or e-mail', c: { hands: ['N', 'her phone is in the room'], memo: ['Y', ''], doc: ['Y', ''], bio: ['Y', ''], inside: ['N', 'goes through an outside service'], alone: ['Y', ''] },
    better: 'Cheap, and every guest knows it.' },
  { id: 'pin', t: 'PIN chosen at check-in', c: { hands: ['Y', ''], memo: ['N', 'chosen days ago, by every guest'], doc: ['Y', ''], bio: ['Y', ''], inside: ['Y', ''], alone: ['Y', ''] },
    better: 'Simple and exact; no AI needed.' },
  { id: 'call', t: 'Call a person, every time', c: { hands: ['P', 'she needs a phone to call'], memo: ['Y', ''], doc: ['P', 'the person may still ask for ID'], bio: ['Y', ''], inside: ['Y', ''], alone: ['N', 'someone is woken up for every lockout'] },
    better: 'A person can handle any odd case.' },
  { id: 'hemy', t: 'Hemy: questions about her stay', me: true, c: { hands: ['Y', 'she needs only her memory'], memo: ['P', 'she recalls her evening; “I don’t know” is always fine'], doc: ['Y', ''], bio: ['Y', 'no photo, no voice print'], inside: ['P', 'all of it, except the alert and the “Was this you?” notice'], alone: ['P', 'genuine guests still reach a person when their answers are not enough'] },
    // "e-⁠mail": a word joiner (invisible) so the line never breaks inside "e-mail"
    better: 'Weaker proof than an ID: someone who saw her evening or her booking e-⁠mail could get in. So I open only her room, and a key until 07:00 means her ID at breakfast.' },
];
const WORD = { Y: 'yes', P: 'partly', N: 'no' };

export const guide = [
  { state: 'talk', look: [-0.5, 0.3], line: 'Why questions? Here are the other ways to check a guest at night.',
    tour: 'Why do I ask about her stay at all? Here are five other ways a hotel could check a guest at night, and mine at the bottom. Tap a column, a row or any cell.',
    say: 'Why questions? Here are the other ways to check a guest at night.' },
  // the ring's bottom edge lies on the head row's rule (no doubled line), and keeps 10 px from "What it does better"
  { short: false, state: 'listen', at: '.w7-col', ring: { pad: [8, 4, -1, 8] }, line: 'This is what 1 a.m. demands.',
    tour: 'These six columns are what the night demands: empty hands, nothing to memorise, no document, no biometric data, nothing leaving the hotel, and nobody at the desk.',
    say: 'This is what 1 a.m. demands.' },
  { short: false, state: 'think', at: '.w7-row:not(.is-me) .w7-cell.is-N', line: 'Each of the usual ways fails at least one.',
    tour: 'Each of the usual ways fails at least one of them. The ID and the phone are in her room, a PIN must be remembered, a face match takes biometric data, and calling a person wakes someone up every time.',
    say: 'Each usual way fails at least one: ID, phone, memory, face data, or waking someone.' },
  { state: 'listen', play: 'nod', at: '.w7-row.is-me', line: 'Mine passes them all, with three "partly". I say them out loud.',
    tour: () => 'Mine passes all six, with three "partly". She must recall her evening, though "I don\'t know" is always fine. Two things leave the hotel: the alert and the notice. And nobody at the desk is only partly true: ' + (ALONE.r ? 'in our simulation, ' + countText(ALONE.r) + ' of simulated guests still ended with the night manager.' : 'some genuine guests still end with the night manager.'),
    say: 'Hemy passes all six, with three "partly": she must recall, two messages leave, some guests need a person.' },
  // the bubble's text area is 638 px: the line breaks after "better." (not "better. I" / "say so.")
  { state: 'reassure', at: '.w7-better', bubble: { x: 968, w: 702 }, line: 'And the others do some things better. I say so.',
    tour: 'To be fair: the others do some things better. A document is stronger proof than answers about an evening. That is why I open only her room, a key until 07:00 means her ID at breakfast, and a person handles every no.',
    print: 'The other ways each fail something 1 a.m. demands. Mine passes, with three "partly". A document is stronger proof: so I open only her room, and a person says no.',
    say: 'An ID is stronger proof. So Hemy opens only her room, and staff see her ID at breakfast.' },
];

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

// a tapped part's line must not run over the table (the stage bubble is 720 px wide, above the table): the full
// line when it fits above `top` (canvas px), else the next, shorter form of the same line. The tour's wide bubble
// fits the full line (the headline steps aside), so there the check only guards.
function sayFit(ctx, lines, o, top) {
  for (let i = 0; i < lines.length; i++) {
    ctx.say(lines[i], o);
    const b = document.querySelector('.g-bubble'); const st = document.getElementById('stage');
    if (!b || !st) return;
    const sr = st.getBoundingClientRect(); const z = sr.width / 1920 || 1;
    if ((b.getBoundingClientRect().bottom - sr.top) / z <= top) return;
  }
}
const SAY_TOP = 280;   // the table starts at 288

let R = null;
let ALONE = { r: null, col: '' };   // genuine guests who end with a person, read from the results (slide 8's key)

function mark(svg, v) {
  const s = svg('svg', { class: 'w7-mk', viewBox: '0 0 32 32', 'aria-hidden': 'true' });
  if (v === 'Y') s.append(svg('circle', { cx: 16, cy: 16, r: 11 }));
  else if (v === 'P') { s.append(svg('circle', { cx: 16, cy: 16, r: 10, class: 'ring' })); s.append(svg('path', { d: 'M16 6 A10 10 0 0 1 16 26 Z' })); }
  else s.append(svg('path', { d: 'M7 16 H25', class: 'dash' }));
  return s;
}

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const { box } = ctx.ui.full(el);
  const hl = ctx.ui.headline({ text: 'Why I ask about her stay.' });
  box.append(hl);
  if (HG) HG.stop();
  HG = guardHeadline(hl, ctx);
  const col = ctx.get('compare.metrics.headline_column') || '';
  const gr = rec(ctx.get('compare.metrics.columns.' + col + '.personas.genuine.human') || ctx.get('simulation.metrics.personas.genuine.human'));
  ALONE = { r: gr, col };
  const me = ROWS.find((x) => x.me);
  if (me && gr) me.c.alone = ['P', 'in our simulation, ' + countText(gr) + ' of simulated guests still end with the night manager'];
  const table = h('div', { class: 'w7-table', role: 'table' });
  const head = h('div', { class: 'w7-row w7-head', role: 'row' }, h('div', { class: 'w7-way', text: 'What 1 a.m. needs:' }));
  const cols = COLS.map((c) => {
    const e = h('div', { class: 'w7-col', role: 'columnheader', 'data-tap': '', tabindex: '0', dataset: { id: c.id },
      onclick: (ev) => { ev.stopPropagation(); focusCol(ctx, c.id, true); } }, c.t);
    head.append(e);
    return e;
  });
  head.append(h('div', { class: 'w7-better w7-bhead', text: 'What it does better' }));
  table.append(head);
  const rows = ROWS.map((r) => {
    const row = h('div', { class: 'w7-row' + (r.me ? ' is-me' : ''), role: 'row', dataset: { id: r.id } });
    row.append(h('div', { class: 'w7-way', 'data-tap': '', tabindex: '0', onclick: (ev) => { ev.stopPropagation(); focusCol(ctx, null, false); row.classList.add('is-picked'); sayFit(ctx, [r.t + '. Better: ' + r.better + ' At 1 a.m.: ' + fails(r) + '.', r.t + '. At 1 a.m.: ' + fails(r) + '.'], { play: 'nod' }, SAY_TOP); } }, r.t));
    COLS.forEach((c) => {
      const [v, why] = r.c[c.id];
      row.append(h('div', { class: 'w7-cell is-' + v, role: 'cell', 'data-tap': '', dataset: { col: c.id }, 'aria-label': WORD[v],
        onclick: (ev) => { ev.stopPropagation(); focusCol(ctx, null, false); sayFit(ctx, [r.t + ', ' + c.t.toLowerCase() + ': ' + WORD[v] + (why ? ', ' + why : '') + '.', c.t + ': ' + WORD[v] + (why ? ', ' + why : '') + '.'], {}, SAY_TOP); } }, mark(svg, v), h('span', { text: WORD[v] })));
    });
    row.append(h('div', { class: 'w7-better', text: r.better }));
    table.append(row);
    return row;
  });
  box.append(table);
  ctx.setSource([{ text: 'NIST SP 800-63A-4; EDPB Guidelines 3/2019 ¶86; Swiss FADP Art. 5; temi SDK; Helbling workshop', facts: ['D1', 'E4', 'E1', 'D11'] }]);
  R = { table, head, cols, rows };
}
function fails(r) {
  const f = COLS.filter((c) => r.c[c.id][0] !== 'Y').map((c) => c.t.toLowerCase() + ' (' + WORD[r.c[c.id][0]] + ')');
  return f.length ? f.join(', ') : 'passes every column';
}
// a tapped column or row stays marked until the next tap or the next step; nothing is marked by a resting mouse
function focusCol(ctx, id, speak) {
  if (!R) return;
  R.rows.forEach((e) => e.classList.remove('is-picked'));
  R.table.querySelectorAll('[data-col], .w7-col').forEach((e) => e.classList.toggle('is-colon', (e.dataset.col || e.dataset.id) === id));
  const c = COLS.find((x) => x.id === id);
  if (speak && c) sayFit(ctx, [c.t + ': ' + c.why, c.why], { play: 'nod' }, SAY_TOP);
}

export function step(k, ctx) {
  if (!R) return;
  const print = ctx.mode === 'print';
  R.table.classList.toggle('s-cols', print || k >= 1);
  R.table.classList.toggle('s-cells', print || k >= 2);
  R.table.classList.toggle('s-me', print || k >= 3);
  R.table.classList.toggle('s-better', print || k >= 4);
  focusCol(ctx, null, false);
  if (HG) HG.check();
  const a = document.activeElement;
  if (a && a !== document.body && R.table.contains(a) && a.blur) a.blur();   // a tapped row's focus mark ends with its step
}

export function unmount() { R = null; if (HG) { HG.stop(); HG = null; } }
