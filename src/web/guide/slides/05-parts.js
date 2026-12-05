// Guided slide 5 · who does what: Apertus understands, code decides, a person says no. An interactive diagram of the
// parts, what each sees and what each never sees, and the line around the hotel: what stays inside, and the two things
// that leave (the alert to the night manager's phone, "Was this you?" to the booking e-mail). Tap a part: the others
// dim and Hemy says what it sees and never sees. "What leaves" shows only the two arrows that cross the line.
// Sources: docs/night/CHANGES.md (voice, night call, notice on every key), EVAL.md C1/C19 wording on what Apertus sees,
// the stage deck's slide 7 (one entry per try; the open-question exception for this test).

export const key = 'parts';
export const title = 'Apertus understands. Code decides. A person says no.';
export const corner = '01:08';
export const palette = 'night';
export const seconds = [25, 40];
export const facts = ['J3', 'D8'];
export const css = true;
export const layout = 'full';
export const keys = 'Tap a part: what it sees and never sees · E = what leaves the hotel (or tap the button)';
export const notes = `- "Nothing leaves the hotel" is true for the answers, the voice and the model calls. Say it exactly: the alert to the night manager's phone and the notice to the guest's e-mail leave.
- In this prototype neither is really sent: the notice is written to an outbox and the alert is a card, both on /staff. If asked, say so (the report's section 5 says the same).
- Never "Apertus never sees the true answers" (EVAL must-not 3). Say: Apertus is never told which option is right, and only the question choice sees anything from the stay record.
- If asked "what do you store?": one entry per try. For this test only, the words given to one extra question, which changes nothing, are kept for staff and deleted after the event.
- The film's and this tour's voices are made with a cloud voice service for the presentation; nothing in the product uses a cloud service.`;

export const hemy = { x: 1680, y: 846, size: 200 };
export const bubble = { x: 960, b: 1040, w: 690, tail: 'right', ty: 40 };
// a two-line stage line gets the width that breaks it between phrases (measured in Chrome), not before one last word
// or inside a quote; the tour's long lines and the print page keep the slide's bubble unless a step says otherwise
export const tourBubble = { x: 960, w: 690 };
export const printBubble = { x: 990, w: 660 };   // keeps "Was this you?" on one line

// The grid (canvas px, 5 Dec 09:50): two rows of parts inside the hotel line, the two that leave in a column outside.
// Every title and sub-line fits its box on one line, or the sub-line on two (measured in Chrome): nothing spills, and
// every connector runs from box to box through the gaps, never across a third box. Lines lie under the boxes.
const COL = { a: 96, b: 318, c: 694, d: 1070, o: 1530 };
const ROW = { r1: 372, r2: 564 };
const BW = 324; const BH = 140;
const PARTS = [
  { id: 'guest', x: COL.a, y: ROW.r1, w: 170, t: 'Lena', s: 'the guest',
    sees: 'the questions and their options', never: 'which option is right; never “right” or “wrong”' },
  { id: 'screen', x: COL.b, y: ROW.r1, t: 'Robot screen', s: 'temi, at the desk',
    sees: 'shows questions and “Did you mean …?”', never: 'right or wrong; the room only as dots; nothing goes to temi’s cloud' },
  { id: 'speech', x: COL.b, y: ROW.r2, t: 'Speech to text', s: 'open, inside the hotel',
    sees: 'her voice, turned into text', never: 'a recording is kept' },
  { id: 'apertus', x: COL.c, y: ROW.r1, t: 'Apertus 8B', s: 'open Swiss model, inside the hotel', accent: true,
    sees: 'her words and the options shown; to choose the next question, which kinds of questions her stay allows', never: 'which option is right; it never decides, and it can only send her to a person' },
  { id: 'code', x: COL.d, y: ROW.r1, t: 'Code', s: 'adds up the answers',
    sees: 'the hotel’s records and her confirmed taps', never: 'a model’s opinion as evidence; it alone gives a key' },
  { id: 'records', x: COL.d, y: ROW.r2, t: 'Hotel records', s: 'booking, bar, minibar, requests',
    sees: 'what the hotel already logged', never: 'anything new about her: no photo, no ID scan' },
  { id: 'log', x: COL.c, y: ROW.r2, t: 'Morning report', s: 'one entry per try',
    sees: 'the outcome, the kinds of questions, the evidence', never: 'her answers, a photo, a voice. For this test only, the words given to one extra question, which changes nothing, are kept for staff and deleted after the event' },
  { id: 'phone', x: COL.o, y: ROW.r1, w: 300, t: 'Night manager', s: 'alert on a phone', out: true,
    sees: 'an alert: a guest needs help, and how many questions she answered', never: 'her answers. The manager can come, or release a key until 07:00' },
  { id: 'mail', x: COL.o, y: ROW.r2, w: 300, t: 'Booking e-mail', s: '“Was this you?”', out: true,
    sees: 'a notice after every key', never: 'her answers' },
];
const WALL = { x: 72, y: 342, r: 1426, b: 726 };
const ELBOW = (WALL.r + COL.o) / 2;   // the alert and the notice leave the hotel together, then part
// connectors: [from, to, leaves the hotel?, the corner it turns at (x)]
const LINKS = [['guest', 'screen'], ['screen', 'speech'], ['screen', 'apertus'], ['apertus', 'code'], ['speech', 'apertus'], ['code', 'records'], ['code', 'log'], ['code', 'phone', true], ['code', 'mail', true, ELBOW]];

export const guide = [
  { state: 'talk', look: [-0.6, -0.5], bubble: { x: 1110, w: 540 }, line: 'Who does what, and what each part never sees.',
    tour: 'Here are my parts. Everything inside the dashed line runs inside the hotel. Tap any part to see what it sees, and what it never sees.',
    say: 'Here is who does what.' },
  { state: 'listen', at: '.p5-part[data-id="apertus"]', bubble: { x: 1210, w: 440 }, line: 'Apertus understands. It never decides.',
    tour: 'Apertus, the open Swiss model, runs inside the hotel. It words the questions in her language, reads her typed or spoken answers, and notices manipulation. It is never told which option is right, and it can only send her to a person.',
    say: 'Apertus understands her, in her language. It is never told which option is right, and it never decides.' },
  { state: 'think', at: '.p5-part[data-id="code"]', bubble: { x: 1140, w: 510 }, line: 'Code decides, from the hotel\'s own records.',
    tour: 'Code decides. It compares her confirmed taps with the hotel\'s records, adds up the evidence, and alone can give a key. It also limits the tries: no second key for a room in one night.',
    say: 'Code decides, from the hotel\'s records. Code holds the key.' },
  { short: false, state: 'reassure', at: '.p5-part[data-id="phone"]', line: 'And only a person says no.',
    tour: 'I never refuse anyone. When the evidence is not enough, I alert the night manager, who can come down or release a key until 07:00 from a phone.',
    say: 'And only a person says no: the night manager.' },
  // the ring lies exactly on the hotel line (which turns solid), so the line is not drawn twice
  { state: 'listen', play: 'nod', at: '.p5-wall', ring: { pad: -3 }, bubble: { x: 1085, w: 565 }, line: 'Her answers, her voice and every model call stay inside.',
    tour: 'Her answers, her voice and every call to Apertus stay inside the hotel. Our app sends nothing to temi\'s cloud or to any closed AI.',
    say: 'Her answers, her voice and every model call stay in the hotel.' },
  { state: 'talk', at: '.p5-link.is-out, .p5-part.is-out', bubble: { x: 1020, w: 630 }, tourBubble: { x: 980, w: 670 }, line: 'Two things leave: the alert and "Was this you?"',
    tour: 'Two things do leave the hotel: the alert to the night manager\'s phone, and the notice "Was this you?" to the booking e-mail after every key. Neither holds her answers.',
    print: 'Inside the hotel: her answers, her voice, every model call. Two things leave: the alert to the night manager, and "Was this you?" to her e-mail.',
    say: 'Two things leave: the night manager\'s alert and "Was this you?" to her e-mail. Neither holds her answers.' },
];

let R = null;

function center(p) { return [p.x + (p.w || BW) / 2, p.y + BH / 2]; }

function select(ctx, id, speak) {
  if (!R) return;
  R.sel = id;
  const p = PARTS.find((x) => x.id === id);
  R.parts.forEach((e) => { e.classList.toggle('is-sel', e.dataset.id === id); e.classList.toggle('is-dim', !!id && e.dataset.id !== id && !linked(id, e.dataset.id)); });
  R.links.forEach((l) => l.el.classList.toggle('is-dim', !!id && l.a !== id && l.b !== id));
  R.leaves.classList.remove('is-on');
  if (!p) { R.info.hidden = true; return; }
  R.info.hidden = false;
  R.iT.textContent = p.t;
  R.iS.textContent = ctx.ui.noOrphan('Sees: ' + p.sees + '.');   // no single word alone on the last line
  R.iN.textContent = ctx.ui.noOrphan('Never: ' + p.never + '.');
  if (speak) sayFit(ctx, [p.t + ' sees ' + p.sees + '. Never: ' + p.never + '.', p.t + ' sees ' + p.sees + '.', p.t + ': ' + p.s + '.'], { play: 'nod' });
}
// a tapped part's line must not grow the bubble (placed by its bottom, beside Hemy) over the hotel line: the full line
// when its top stays below SAY_TOP (canvas px), else a shorter form; the info box on the left holds the whole text
const SAY_TOP = 738;   // the hotel line ends at 726
function sayFit(ctx, lines, o) {
  for (let i = 0; i < lines.length; i++) {
    ctx.say(lines[i], o);
    const b = document.querySelector('.g-bubble'); const st = document.getElementById('stage');
    if (!b || !st) return;
    const sr = st.getBoundingClientRect(); const z = sr.width / 1920 || 1;
    if ((b.getBoundingClientRect().top - sr.top) / z >= SAY_TOP) return;
  }
}
function linked(a, b) { return LINKS.some(([x, y]) => (x === a && y === b) || (x === b && y === a)); }
function leaves(ctx, on, speak) {
  if (!R) return;
  R.leaves.classList.toggle('is-on', on);
  R.parts.forEach((e) => { e.classList.remove('is-sel'); e.classList.toggle('is-dim', on && !e.classList.contains('is-out') && e.dataset.id !== 'code'); });
  R.links.forEach((l) => l.el.classList.toggle('is-dim', on && !l.out));
  R.info.hidden = true;
  if (speak) sayFit(ctx, on ? ['Two things leave the hotel: the alert to the night manager\'s phone, and "Was this you?" to the booking e-mail. Nothing else.', 'Two things leave the hotel: the alert and "Was this you?". Nothing else.'] : ['Everything else stays inside.'], { play: 'nod' });
}

export function onKey(e, ctx) {
  if (e.key === 'e' || e.key === 'E') { leaves(ctx, !(R && R.leaves.classList.contains('is-on')), true); return true; }
  return false;
}

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const { box } = ctx.ui.full(el);
  box.append(ctx.ui.headline({ text: 'Apertus understands. Code decides.\nA person says no.' }));
  const dia = h('div', { class: 'p5-dia' });
  const wall = h('div', { class: 'p5-wall', style: { left: WALL.x + 'px', top: WALL.y + 'px', width: (WALL.r - WALL.x) + 'px', height: (WALL.b - WALL.y) + 'px' } },
    h('span', { class: 'p5-wall-t', text: 'Inside the hotel' }));
  const lines = svg('svg', { class: 'p5-lines', viewBox: '0 0 1920 1080', width: 1920, height: 1080 });
  const links = LINKS.map(([a, b, out, turn]) => {
    const pa = PARTS.find((p) => p.id === a); const pb = PARTS.find((p) => p.id === b);
    const [x1, y1] = center(pa); const [x2, y2] = center(pb);
    const d = turn != null ? 'M' + x1 + ' ' + y1 + ' H' + turn + ' V' + y2 + ' H' + x2 : 'M' + x1 + ' ' + y1 + ' L' + x2 + ' ' + y2;
    const ln = svg('path', { class: 'p5-link' + (out ? ' is-out' : ''), d });
    lines.append(ln);
    return { a, b, out: !!out, el: ln };
  });
  dia.append(wall, lines);
  const parts = PARTS.map((p) => {
    const e = h('div', { class: 'p5-part' + (p.out ? ' is-out' : '') + (p.accent ? ' is-accent' : ''), 'data-tap': '', role: 'button', tabindex: '0', dataset: { id: p.id },
      style: { left: p.x + 'px', top: p.y + 'px', width: (p.w || BW) + 'px', height: BH + 'px' },
      onclick: (ev) => { ev.stopPropagation(); select(ctx, R && R.sel === p.id ? null : p.id, true); },
      onkeydown: (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); ev.stopPropagation(); select(ctx, p.id, true); } } },
    h('b', { text: p.t }), h('span', { text: p.s }));
    dia.append(e);
    return e;
  });
  const leavesBtn = h('button', { class: 'p5-leaves', type: 'button', onclick: (ev) => { ev.stopPropagation(); leaves(ctx, !leavesBtn.classList.contains('is-on'), true); } },
    h('i'), h('span', { text: 'What leaves the hotel' }));
  dia.append(leavesBtn);
  const iT = h('b'); const iS = h('p'); const iN = h('p', { class: 'p5-never' });
  const info = h('div', { class: 'p5-info', hidden: true }, iT, iS, iN);
  dia.append(info);
  box.append(dia);
  ctx.setSource(['Our version of Sat 5 Dec; demo hotel records are made up']);
  R = { parts, links, wall, info, iT, iS, iN, leaves: leavesBtn, sel: null };
}

export function step(k, ctx) {
  if (!R) return;
  R.sel = null;
  if (k === 1) select(ctx, 'apertus', false);
  else if (k === 2) select(ctx, 'code', false);
  else if (k === 3) select(ctx, 'phone', false);
  else if (k === 5) leaves(ctx, true, false);
  else { select(ctx, null, false); leaves(ctx, false, false); }
  R.wall.classList.toggle('is-lit', k === 4);
  if (ctx.mode === 'print') { leaves(ctx, true, false); R.parts.forEach((e) => e.classList.remove('is-dim')); R.links.forEach((l) => l.el.classList.remove('is-dim')); }
}

export function unmount() { R = null; }
