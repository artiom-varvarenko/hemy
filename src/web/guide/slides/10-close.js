// Guided slide 10 · the close. 07:00, day palette. The morning staff read one page (an example, labelled as ours);
// Lena asks the same Hemy about breakfast; at 1:07 she needed nothing of her own. "I can say yes. Only a human can say
// no." (E9: our design rule, HUMAN is never a final no.) What comes next: check-out next to the rest of the stay, a
// test with real guests in a real hotel, and the two questions for Helbling (O4). Tap a line of the report: Hemy says
// what staff do with it. Hemy wakes with the clock, greets, winks at the closing line and says goodbye at the end.

export const key = 'close';
export const title = 'I can say yes. Only a human can say no.';
export const corner = '07:00';
export const palette = 'day';
export const seconds = [20, 30];
export const facts = ['E9', 'B2', 'O4'];
export const css = true;
export const split = 800;
export const keys = 'Tap a line of the report: what the staff do with it.';
export const notes = `- "7:00. The staff read one page Apertus wrote: who got a key, who shows ID at breakfast, who was handed over. Never anyone's answers."
- "At 1:07 she needed nothing of her own: no key, no phone, no ID, no face."
- "The machine can say yes. Only a human can say no." Our design rule (E9). Never "legal" or "compliant".
- The report on this slide is an example written by us (synthetic sessions), labelled so.
- What comes next: check-out; a test with real guests in a real hotel; and the two questions for Helbling: what do your systems log, and how often are guests locked out? (O4)`;

// bubble 580 wide: every stage line breaks into two even lines (at 660, "own." and "no." stood alone on the second line);
// the tour's long lines get 680, four lines at most, so the tail stays clear of Hemy's ring; 30 px under the mark "Hemy"
export const hemy = { x: 96, y: 336, size: 270 };
export const bubble = { x: 72, y: 112, w: 580, tail: 'down', ty: 150 };
export const tourBubble = { x: 72, y: 100, w: 680, tail: 'down', ty: 150 };

const REPORT = [
  { t: 'Room •••: key until check-out.', why: 'Nothing to do. The guest is back in her room, and she got a “Was this you?” notice.' },
  { t: 'Room •••: key until 07:00. Check ID at breakfast.', why: 'Her second try. Staff see her ID at breakfast: the price of a key until 07:00.' },
  { t: 'Room •••: sent to the night manager.', why: 'The night manager already decided in the night. The page only says it happened.' },
  { t: 'No guest answers on this page.', why: 'One entry per try: the outcome and the kinds of questions. Never her answers.' },
];
const ALLDAY = [
  { pg: 'p-suitcase', t: 'Check-in' },
  { pg: 'p-key', t: 'Lost key' },
  { pg: 'p-ask', t: 'Ask Hemy' },
  { pg: 'p-bell', t: 'Requests' },
  { pg: 'p-out', t: 'Check-out', next: true },
];
const NEXT = [
  'Check-out, next to what Hemy already does.',
  'A test with real guests, in a real hotel.',
  'Two questions for you: what do your systems log, and how often are guests locked out?',
];

let R = null;

export const guide = [
  { state: 'wake', line: 'Good morning! At 07:00 the staff read one page.',
    tour: 'Good morning! At 07:00 the staff read one page that Apertus wrote: who got a key, who shows ID at breakfast, who was handed over. Never anyone\'s answers. Tap a line.',
    say: '7:00. One page for staff: who got a key, who shows ID, who went to the night manager.' },
  { short: false, state: 'listen', at: '.c10-needed', line: 'At 1:07 she needed nothing of her own.',
    tour: 'At 1:07, Lena needed nothing of her own: no key, no phone, no ID, no face. Only her evening.',
    say: 'At 1:07 she needed nothing of her own: no key, no phone, no ID, no face.' },
  { short: false, state: 'listen', play: 'happy', at: '.c10-allday', line: 'And by day, I am the same Hemy at the desk.',
    tour: 'In the morning she asks me about breakfast. By day I do check-in, questions and requests, and check-out is next. The more I help during the stay, the more I can ask at night.',
    say: 'By day, the same Hemy helps at the desk. More help by day, more to ask at night.' },
  { state: 'listen', at: '.c10-next', line: 'What comes next.',
    tour: 'What comes next: check-out; a test with real guests in a real hotel; and two questions for you. What do your systems log, and how often are guests locked out?',
    say: 'Two questions for you: what do your systems log, and how often are guests locked out?' },
  { state: 'idle', play: 'wink', at: '.c10-close', ring: { pad: 14 },   // the 60 px closing line needs more air than the default 8 px gap
    line: 'I can say yes. Only a human can say no.',
    tour: 'That is my rule. I can say yes. Only a human can say no. Thank you for walking through the night with me.',
    print: 'I can say yes. Only a human can say no.', printState: 'idle',
    say: 'The machine can say yes. Only a human can say no.' },
];

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);
  const rep = h('div', { class: 'c10-report' },
    h('p', { class: 'c10-rh' }, h('b', { text: 'Night of 4 to 5 December' }), h('span', { text: 'An example we wrote, with simulated guests' })),
    REPORT.map((x) => h('p', { class: 'c10-line', 'data-tap': '', role: 'button', tabindex: '0', text: x.t,
      onclick: (e) => { e.stopPropagation(); R.rep.querySelectorAll('.c10-line').forEach((l) => l.classList.toggle('is-on', l === e.currentTarget)); ctx.say(x.why, { play: 'nod' }); } })));
  const strip = h('div', { class: 'c10-allday' }, ALLDAY.map((a) => h('div', { class: 'c10-day' + (a.next ? ' is-next' : '') }, ctx.ui.picto(a.pg, 48), h('span', { text: a.t + (a.next ? ' (next)' : '') }))));
  field.append(rep);
  work.append(ctx.ui.headline({ text: 'At 1:07 she needed\nnothing of her own.' }));
  const needed = h('div', { class: 'c10-needed' }, ['Key', 'Phone', 'ID', 'Face'].map((t) => h('span', { text: t })));
  work.append(needed, strip);
  const next = h('div', { class: 'c10-next' }, h('p', { class: 'c10-nh', text: 'What comes next' }), h('ul', null, NEXT.map((t) => h('li', { text: t }))));
  const close = h('p', { class: 'c10-close', text: 'I can say yes.\nOnly a human can say no.' });
  work.append(next, close);
  ctx.setSource([{ text: 'Design rule: a person makes every no (GDPR Art.\u00a022(3), FADP Art.\u00a021(2); our legal reading)', facts: ['E9'] }]);
  R = { rep, needed, next, close, strip };
  if (print) step(4, ctx);
}

export function step(k, ctx) {
  if (!R) return;
  const print = ctx.mode === 'print';
  R.rep.querySelectorAll('.c10-line.is-on').forEach((l) => l.classList.remove('is-on'));   // a tapped line keeps no highlight into the next step
  R.needed.classList.toggle('is-struck', print || k >= 1);
  R.strip.classList.toggle('is-shown', print || k >= 2);
  R.next.classList.toggle('is-shown', print || k >= 3);
  R.close.classList.toggle('is-shown', print || k >= 4);
  if (k === 4 && !print) {
    const hm = ctx.hemyApi();
    if (hm && ctx.motion) ctx.after(2600, () => { const h2 = ctx.hemyApi(); if (h2 && R) h2.play('goodbye'); });
  }
}

export function unmount() { R = null; }
