// Guided slide 1 · the night. Lena is locked out at 1:07; nobody is at the desk; her hands are empty.
// Hemy tells it in the first person, then flies into the lobby and wakes up when she touches the screen.
// Facts: A1 (Helbling's words), A3 (Hotelstars Union criteria 2025-2030, nos. 25-29). 01:07 is a story prop.

export const key = 'night';
export const title = 'Locked out at 1 a.m., nobody at the desk.';
export const corner = '';
export const palette = 'night';
export const seconds = [20, 25];
export const mark = 'Hemy · a night porter for hotels without one · Team SPARK';
export const facts = ['A1', 'A3'];
export const css = true;
export const keys = 'Next only.';
export const notes = `- Hemy tells the night; you tell it with him. Five presses.
- Say "European star rules", never "Swiss law" (A3). 01:07 is a story prop (A1 says only "It is late").
- Q&A: how often lockouts happen, nobody publishes it (FACTS N2); it is our first question to Helbling.`;

export const hemy = { x: 1652, y: 838, size: 210 };
export const bubble = { x: 936, b: 1040, w: 680, tail: 'right', ty: 40 };

const FIELD_HEMY = { x: 250, y: 384, size: 360 };
const FIELD_BUBBLE = { x: 72, y: 128, w: 700, tail: 'down', ty: 312 };   // on the 72 px margin, under the mark

export const guide = [
  { state: 'idle', play: 'greet', line: 'I am Hemy. Let me tell you about one night at my desk.',
    tour: 'Hello, I am Hemy, a robot at the reception of a small hotel. I will walk you through one night at my desk, what I can do, and why I am built the way I am. Press Next whenever you are ready.',
    say: 'This is Hemy. Let him tell you about one night.' },
  { state: 'sad', at: '.n1-card', line: '1:07. Lena is back from a walk. Her key card does not work.',
    tour: 'It is 1:07 at night. Lena, a guest, is back from a walk along the Rhine. Her key card no longer opens her door. That happens: cards lose their code, or stay in the room.',
    say: "It's 1:07. Lena is back from a walk along the Rhine. Her key card doesn't work." },
  { state: 'sad', at: '.n1-hands', line: 'Her phone and wallet are in the room. Empty hands.',
    tour: 'Her phone, her wallet and her ID are in the room. She stands in the lobby with empty hands. Whatever I ask of her, she cannot show me a document or open an app.',
    say: 'Her phone and wallet are in the room. Empty hands.' },
  { short: false, state: 'think', at: '.n1-rule', line: 'Small hotels only have to be reachable by phone. Hers is in her room.',
    tour: 'Under the European star rules only five-star hotels must staff the desk all night; the others must be reachable by phone or online. At 1 a.m. that means a call she cannot make, and someone woken up.',
    say: 'Below five stars, a hotel must only be reachable by phone. Her phone is in her room.' },
  { state: 'listen', play: 'wake', hemy: FIELD_HEMY, bubble: FIELD_BUBBLE, line: 'She touches my screen. I wake up.',
    tour: 'So she comes to me. She touches my screen, and I wake up. Now I must answer one question: is this really the guest of that room? Next, I show you how I find out.',
    print: 'She touches my screen. I wake up, and I must find out: is this the guest of that room?',
    say: 'She touches Hemy. And now Hemy has one question to answer.' },
];

function bell(svg) {
  return svg('svg', { class: 'n1-bell', viewBox: '0 0 120 84', 'aria-hidden': 'true' },
    svg('path', { d: 'M14 70 A46 46 0 0 1 106 70 Z' }), svg('path', { d: 'M4 78 H116' }), svg('path', { d: 'M60 24 V12 M48 10 H72' }),
    svg('path', { class: 'n1-ding', d: 'M36 14 L26 5 M30 26 L17 22' }), svg('path', { class: 'n1-ding', d: 'M84 14 L94 5 M90 26 L103 22' }));
}

let refs = null;

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const { field, work } = ctx.ui.split(el);
  const scene = h('div', { class: 'n1-scene' });
  const counter = h('div', { class: 'n1-counter', 'aria-hidden': 'true' }, h('i', { class: 'n1-counter-top' }));
  const bellBox = h('div', { class: 'n1-bellbox' }, bell(svg));
  const sign = h('div', { class: 'n1-sign', 'aria-hidden': 'true' }, h('span', { class: 'n1-sign-k', text: 'Reception' }), h('span', { class: 'n1-sign-t', text: 'back at 07:00' }));
  const card = ctx.ui.keycard({ w: 190, foot: 'Room', dots: 3, class: 'n1-card' });
  const hand = h('div', { class: 'n1-hand' }, card);
  const hands = h('div', { class: 'n1-hands' },
    ['p-phone', 'p-idcard', 'p-passport'].map((id) => h('span', { class: 'n1-gone' }, ctx.ui.picto(id, 64), h('i'))),
    h('span', { class: 'n1-hands-t', text: 'in the room' }));
  scene.append(counter, bellBox, sign, hand, hands);
  field.append(scene);

  const clock = h('div', { class: 'n1-clock t-xl', text: '01:07' });
  work.append(clock, ctx.ui.headline({ text: 'Locked out at 1 a.m.,\nnobody at the desk.' }));
  const rule = h('div', { class: 'n1-rule', dataset: { facts: 'A3' } },
    h('p', { class: 'n1-fact', text: ctx.ui.noOrphan('Only 5-star hotels must staff the desk all night. The rest must be reachable by phone or online.') }),
    h('p', { class: 'n1-src', text: 'European star rules: Hotelstars Union criteria 2025–2030, nos. 25–29' }));
  work.append(rule);
  ctx.setSource([{ text: 'Helbling, challenge text: “It is late, and no night concierge is available.”', facts: ['A1'] }]);
  refs = { card: hand, hands, rule, bellBox };
  // taps: Hemy answers for each part of the scene
  const tap = (e, line, o) => { e.setAttribute('data-tap', ''); e.setAttribute('role', 'button'); e.tabIndex = 0;
    const fire = (ev) => { ev.stopPropagation(); ctx.say(line, o); };
    e.addEventListener('click', fire);
    e.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); fire(ev); } }); };
  tap(bellBox, 'She rings the bell. Nobody comes: the desk is empty until 07:00.', { state: 'sad' });
  tap(hand, 'Her key card. It no longer opens her door, and nothing on it says who she is.', { state: 'sad' });
  tap(hands, 'Phone, ID, passport: all in the room. She cannot show me anything.', { state: 'sad' });
  tap(rule, 'This is why the desk is empty: only five-star hotels must staff it all night.', { state: 'think' });
}

export function step(k, ctx) {
  if (!refs) return;
  refs.card.classList.toggle('is-shown', k >= 1);
  refs.hands.classList.toggle('is-shown', k >= 2);
  refs.rule.classList.toggle('is-shown', k >= 3);
  // she rings the desk bell twice; nobody comes (motion only)
  if (k === 1 && ctx.motion) {
    const ring = () => {
      ctx.animate(refs.bellBox, [{ transform: 'none' }, { transform: 'rotate(-6deg)' }, { transform: 'rotate(5deg)' }, { transform: 'rotate(-3deg)' }, { transform: 'none' }], { duration: 520, easing: 'ease-out' });
      refs.bellBox.querySelectorAll('.n1-ding').forEach((d) => ctx.animate(d, [{ opacity: 0 }, { opacity: 0.9, offset: 0.25 }, { opacity: 0 }], { duration: 900, easing: 'ease-out' }));
    };
    ctx.after(500, ring);
    ctx.after(1900, ring);
  }
}

export function unmount() { refs = null; }
