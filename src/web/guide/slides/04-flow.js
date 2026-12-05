// Guided slide 4 · how I decide: one night's flow, from "I lost my key" to a key or a person, as a diagram one can
// explore. Each step of the flow can be tapped: the real robot screen of that step (today's build, Sat 5 Dec 09:40 to
// 09:43, German: assets/screens/ with manifest.json), who does it
// (the screen, the speech model, Apertus, code, her own tap) and what it never sees. Hemy walks the chain step by step.
// Rules named here are the released build's (docs/night/CHANGES.md): up to 6 questions and 2 more in between, a key
// until checkout needs one right answer about the stay, no second key in one night, two tries per room and night.

export const key = 'flow';
export const title = 'How I decide: one night, from “I lost my key” to a key or a person.';
export const corner = '01:08';
export const palette = 'night';
export const seconds = [25, 40];
export const facts = ['H1', 'H2', 'H4', 'B9'];
export const css = true;
export const layout = 'full';
export const keys = 'Tap any step of the flow: its real screen and who does it.';
export const notes = `- One press per step of the flow; Hemy points at each. Tap a step to jump back to it.
- "1 in 1,000" and "1 in 100" are limits we set, not measured: about how often a guesser would get that far, worked out with our own model of a guesser (H2, H7). Never "proven".
- Never "Apertus never sees the true answers" (EVAL must-not 3). Say: Apertus is never told which option is right.`;

export const hemy = { x: 1680, y: 846, size: 200 };
export const bubble = { x: 1000, b: 1040, w: 650, tail: 'right', ty: 40 };
// a two-line stage line gets the width that breaks it between phrases (measured in Chrome), not before one last word;
// the tour's long lines and the print page keep the slide's bubble, unless a step's quote would break over two lines
export const tourBubble = { x: 1000, w: 650 };
export const printBubble = { x: 1000, w: 650 };

const SHOT = 'assets/screens/';   // Sat 5 Dec 09:40 to 09:43, today's build (assets/screens/manifest.json)
// d and never: the tour's recorded text (the voice files are matched to it exactly: do not edit without a new recording).
// s and sn: the plain text the stage and print show under the chain (same facts, fewer words); without them, d and never.
// A string array in s is one short line each.
const NODES = [
  { id: 'lost', picto: 'p-key', t: '“I lost my key”', who: ['her tap or voice'], img: 'kiosk-home.png',
    d: 'She taps “Lost key”, or says it. A spoken sentence becomes text inside the hotel, by an open speech model.',
    s: 'She taps “Lost key”, or says it. Her voice becomes text inside the hotel.',
    never: 'Nothing is recorded: the speech is not kept.' },
  { id: 'room', picto: 'p-lift', t: 'Her room number', who: ['code'], img: 'kiosk-room.png',
    d: 'She types her room. It shows as dots, so nobody behind her reads it. Two tries per room and night; a room that already got a key tonight goes to a person.',
    s: ['She types it. It shows as dots, so nobody behind her can read it.', 'Two tries per room per night.', 'Her room already got a key tonight? The night manager decides.'],
    never: 'A room number is never said aloud or shown.' },
  { id: 'ask', picto: 'p-ask', t: 'A question about her stay', who: ['code lists', 'Apertus writes it'], img: 'kiosk-q1.png',
    d: 'Code lists the questions her stay allows. Apertus picks the next one and words it in her language. Up to five options and “I don’t know”.',
    s: ['Code lists the questions her stay allows.', 'Apertus picks one and asks it in her language.', 'Up to five answers to tap, and “I don’t know”.'],
    never: 'Never asked: health, intimacy, religion, other people.' },
  { id: 'answer', picto: 'p-bell', t: 'She answers', who: ['her tap', 'Apertus reads words'], img: 'kiosk-q1-confirm.png',
    d: 'A tap is final. Typed or spoken words: Apertus maps them to one of the options shown, and she confirms with a tap: “Did you mean …?”',
    s: ['A tap is her answer.', 'Typed or spoken words: Apertus finds the option they mean.', 'She confirms with a tap: “Did you mean …?”'],
    never: 'Apertus is never told which option is right.' },
  { id: 'weigh', picto: 'p-calendar', t: 'Code weighs it', who: ['code', 'Apertus watches for tricks'], img: null,
    d: 'A right answer counts by how few of tonight’s guests could give it. A wrong one counts against her; “I don’t know” counts zero. A pushy or strange message goes to a person.',
    s: ['A right answer moves the meter up: more if few of tonight’s guests could give it.', 'A wrong answer moves it down. “I don’t know” counts zero.', 'Pushy or strange words: the night manager takes over.'],
    never: 'Apertus can only send her to a person; it never adds evidence.',
    sn: 'Apertus never moves the meter up.' },
  { id: 'out', picto: 'p-out', t: 'A key, or a person', who: ['code'], img: 'kiosk-result.png',
    d: 'Past 1 in 1000, with one right answer about the stay: a key until checkout. Past 1 in 100: a key until 07:00 and her ID at breakfast. Otherwise: the night manager.',
    // the bars in plain words: how far a guesser would get, as in the note (design bars, not measurements)
    s: ['Key until check-out: a guesser gets this far about once in 1,000 tries, and one right answer is about her stay.', 'Key until 07:00: about once in 100 tries; her ID at breakfast.', 'Anything less: the night manager.'],
    never: 'I never say no. Only a person can.' },
];

export const guide = [
  { state: 'talk', look: [-0.6, -0.4], line: 'This is how I decide. Tap any step.',
    tour: 'Here is one night at my desk as a chain of six steps, from "I lost my key" to a key or a person. Under each step you see who does it. Tap any step to see its real screen.',
    say: 'Here is how Hemy decides, in six steps.' },
  { short: false, state: 'listen', at: '.f4-node[data-id="lost"]', line: 'She taps "Lost key", or says it.',
    tour: NODES[0].d + ' ' + NODES[0].never, say: 'She taps Lost key, or says it.' },
  { short: false, state: 'listen', at: '.f4-node[data-id="room"]', line: 'Her room number shows as dots.',
    tour: NODES[1].d, say: 'She types her room; it shows as dots.' },
  { short: false, state: 'talk', at: '.f4-node[data-id="ask"]', bubble: { x: 1245, w: 405 }, tourBubble: { x: 1050, w: 600 }, line: 'I ask about her stay, in her language.',
    tour: NODES[2].d + ' ' + NODES[2].never, say: 'Code lists the questions her stay allows; Apertus asks one in her language.' },
  { state: 'listen', play: 'nod', at: '.f4-node[data-id="answer"]', bubble: { x: 1140, w: 510 }, tourBubble: { x: 950, w: 700 }, line: 'Apertus reads her words. Her tap confirms.',
    tour: NODES[3].d + ' ' + NODES[3].never, say: 'Apertus understands a messy answer. Her tap confirms it.' },
  { state: 'think', at: '.f4-node[data-id="weigh"]', bubble: { x: 1140, w: 510 }, line: 'Code weighs the answer. Not Apertus.',
    tour: NODES[4].d + ' Apertus can only lower trust, never raise it.', say: 'Code weighs every answer, not Apertus.' },
  { state: 'idle', play: 'celebrate', at: '.f4-node[data-id="out"]', bubble: { x: 1175, w: 475 }, line: 'A key until checkout, until 07:00, or a person.',
    tour: NODES[5].d + ' ' + NODES[5].never,
    print: 'Code decides: a key, or a person.',
    say: 'Code decides: a key until checkout, a key until 07:00, or the night manager.' },
];

let R = null;

function pick(ctx, id, speak) {
  if (!R) return;
  const n = NODES.find((x) => x.id === id) || NODES[0];
  R.nodes.forEach((e) => e.classList.toggle('is-on', e.dataset.id === n.id));
  R.dt.textContent = n.t.replace(/[“”]/g, '');
  // a short quote ("Did you mean …?", "I don't know") is never broken over two lines, and a one-letter word ("A")
  // never ends a line
  // the stage's plain text (s; a list is one short line per idea), else the tour's text d
  R.dd.textContent = [].concat(n.s || n.d).map((x) => ctx.ui.noOrphan(x.replace(/“[^”]{1,24}”/g, (q) => q.replace(/ /g, ' ')).replace(/(^|\s)([AaI]) /g, '$1$2 ').replace(/\b1 in 1000\b/g, '1 in 1,000'))).join('\n');
  R.dn.textContent = n.sn || n.never;
  R.who.textContent = '';
  n.who.forEach((w) => R.who.append(ctx.ui.h('span', { class: 'gd-chip', text: w })));
  if (n.img) { R.img.src = SHOT + n.img; R.img.hidden = false; R.meter.hidden = true; } else { R.img.hidden = true; R.meter.hidden = false; }
  // stage: the detail paragraph under the chain already shows the full text, so the bubble says the step's short line (the
  // full text would grow the bubble over that paragraph); the tour hides the paragraph and reads the full text
  if (speak) ctx.say(ctx.tour ? n.d : (guide[NODES.indexOf(n) + 1] || {}).line || n.d, { play: 'nod' });
}

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const { box } = ctx.ui.full(el);
  box.append(ctx.ui.headline({ text: 'How I decide, one night.' }));
  const chain = h('ol', { class: 'f4-chain' });
  const nodes = NODES.map((n, i) => {
    const li = h('li', { class: 'f4-node', 'data-tap': '', role: 'button', tabindex: '0', dataset: { id: n.id },
      onclick: (e) => { e.stopPropagation(); pick(ctx, n.id, true); },
      onkeydown: (e) => { if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); pick(ctx, n.id, true); } } },
    ctx.ui.picto(n.picto, 48), h('b', { text: n.t }), h('span', { class: 'f4-who', text: n.who.join(' · ') }));
    chain.append(li);
    if (i < NODES.length - 1) chain.append(h('li', { class: 'f4-arrow', 'aria-hidden': 'true' }, svg('svg', { viewBox: '0 0 40 24' }, svg('path', { d: 'M2 12 H34 M26 4 L36 12 L26 20' }))));
    return li;
  });
  box.append(chain);
  // the detail: the step's screen (or the meter), who does it, what it never sees
  const img = h('img', { class: 'f4-img', alt: 'The robot screen at this step', src: SHOT + 'kiosk-home.png' });
  const meter = h('div', { class: 'f4-meter', hidden: true },
    h('div', { class: 'f4-m-bar' }, h('i', { class: 'f4-m-fill' }), h('i', { class: 'f4-m-l is-full' }), h('i', { class: 'f4-m-l is-lim' }), h('i', { class: 'f4-m-l is-start' })),
    h('div', { class: 'f4-m-tx' }, h('span', { text: '1 in 1,000 · key until check-out' }), h('span', { text: '1 in 100 · key until 07:00' }), h('span', { text: 'start' }), h('span', { text: 'night manager' })));
  const dt = h('h2', { class: 'f4-dt' });
  const who = h('div', { class: 'f4-whochips' });
  const dd = h('p', { class: 'f4-dd' });
  const dn = h('p', { class: 'f4-dn' });
  box.append(h('div', { class: 'f4-detail' }, h('div', { class: 'f4-shot' }, img, meter), h('div', { class: 'f4-text' }, dt, who, dd, dn)));
  ctx.setSource(['Screens: our robot app, today 09:40–09:43, German. 1\u00a0in\u00a0100 and 1\u00a0in\u00a01,000: limits we set, from our model of a guesser']);
  R = { nodes, img, meter, dt, dd, dn, who };
  pick(ctx, 'lost', false);
}

export function step(k, ctx) {
  if (!R) return;
  R.nodes.forEach((e, i) => e.classList.toggle('is-past', ctx.mode === 'print' || i < k));
  if (k >= 1) pick(ctx, NODES[k - 1].id, false);
  else pick(ctx, 'lost', false);
  if (ctx.mode === 'print') pick(ctx, 'out', false);
}

export function unmount() { R = null; }
