// Guided slide 2 · the question behind it: is this the room's guest? What she does not have, what a hotel must not
// ask for at night, and what she does carry: her evening, already in the hotel's records (an illustrative stay).
// Every item can be tapped: Hemy says why. Facts: C2, C3 (UKHospitality, staff practice), E1, E4 (biometrics),
// SCRIPT 7:00 line "Never asked: health, intimacy, religion or other people's names". The stay is a story prop.

export const key = 'question';
export const title = 'One question: is this the guest of that room?';
export const corner = '01:07';
export const palette = 'night';
export const seconds = [20, 30];
export const facts = ['C2', 'C3', 'E1', 'E4', 'H1'];
export const css = true;
export const layout = 'full';
export const keys = 'Tap any item: Hemy says why.';
export const notes = `- Hemy names the question; you add the why.
- If asked "you ask what she drank, on a screen in the lobby?": the screen shows the options, never which one is right, and never says right or wrong.
- NIST rules out knowledge questions as proof of identity (D1). The hotel identified her at check-in; Hemy only reconnects her to her own stay, and code limits what that can open.`;

export const hemy = { x: 1652, y: 838, size: 210 };
export const bubble = { x: 936, b: 1040, w: 680, tail: 'right', ty: 40 };
export const tourBubble = { x: 956, w: 660 };   // the tour's long lines: no last line of one word at this width

export const guide = [
  { state: 'think', look: [-0.4, -0.5], line: 'First I must answer one question: is this the guest of that room?',
    tour: 'Before I hand out any key, I must answer one question: is the person in front of me really the guest of that room? A stranger who knows a room number must not get in.',
    say: 'Hemy has one question to answer: is this the guest of that room?' },
  { short: false, state: 'sad', at: '.q2-col.is-a', line: 'She has no ID, no phone and no booking code on her.',
    tour: 'The usual answers do not work at 1 a.m. Her ID, her phone and her booking code are in the room. A check that needs any of them fails exactly the guest who needs help.',
    say: 'The usual proofs are in her room: no ID, no phone, no booking code.' },
  { short: false, state: 'reassure', at: '.q2-col.is-b', line: 'And I must not ask for her face, or for private things.',
    tour: 'And some things a hotel should not ask for. A face check creates sensitive biometric data, and the hotel must still offer a way in without it. I never ask about health, intimacy, religion or other people.',
    say: 'And Hemy must not ask for her face, or for anything private.' },
  { state: 'listen', play: 'nod', at: '.q2-col.is-c', line: 'But she carries her evening. The hotel already logged it.',
    tour: 'But she carries something: her own evening. The minibar, the bar, her wake-up call, what she asked me at check-in. The hotel already logged all of it, and a stranger does not know it.',
    say: 'But she carries her evening, and the hotel already logged it. A good night porter asks exactly that.' },
  { state: 'think', at: '.q2-tv .q2-strike', line: 'An answer counts more if few of tonight\'s guests could give it.',
    tour: 'Not every answer is worth the same. "A TV in my room" is true for everyone, so it counts nothing. An answer counts by how few of tonight\'s other guests could give it. You will see the rule on the meter later.',
    print: 'She carries her evening, and the hotel logged it. An answer counts more if few of tonight\'s guests could give it.',
    say: 'The rarer the answer among tonight\'s guests, the more it counts. A TV in the room counts nothing.' },
];

const WHY = {
  id: 'Her ID is in the room. A document check fails the guest who is locked out.',
  phone: 'Her phone is in the room. A code by SMS or a call to her cannot reach her.',
  code: 'A booking code is in an e-mail, on her phone, in the room.',
  face: 'A face check creates sensitive biometric data, and the hotel must offer a way in without it anyway (EDPB 3/2019, para 86).',
  private: 'I never ask about health, intimacy, religion or other people\'s names.',
  doc: 'I do not ask her to show or scan anything. She has nothing to show.',
  hemy: 'At check-in she asked me about breakfast. I keep only the topic.',
  minibar: 'The minibar log knows what she took. Few guests took the same.',
  wake: 'She asked for a wake-up call. The request is in the hotel\'s log.',
  bar: 'The bar till knows her order. A stranger would have to guess it.',
  tv: 'Everyone has a TV. An answer anyone can give counts nothing, so I never ask it.',
};

let R = null;

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const { box } = ctx.ui.full(el);
  box.append(ctx.ui.headline({ text: 'One question: is this\nthe guest of that room?' }));
  const item = (id, picto, text, struck) => h('li', { class: 'q2-item' + (struck ? ' is-struck' : ''), 'data-tap': '', role: 'button', tabindex: '0', dataset: { id },
    onclick: (e) => { e.stopPropagation(); ctx.say(WHY[id], { play: 'nod' }); } },
  picto ? ctx.ui.picto(picto, 48) : null, h('span', { text }));
  const colA = h('div', { class: 'q2-col is-a gd-rv' }, h('h2', { class: 'q2-k', text: 'She has none of these' }),
    h('ul', null, item('id', 'p-idcard', 'ID or passport', true), item('phone', 'p-phone', 'Phone', true), item('code', 'p-ask', 'Booking code', true)));
  const colB = h('div', { class: 'q2-col is-b gd-rv' }, h('h2', { class: 'q2-k', text: 'I must not ask for' }),
    h('ul', null, item('face', 'p-passport', 'Her face: biometric data'), item('private', 'p-bell', ctx.ui.noOrphan('Health, intimacy, religion, other people')), item('doc', 'p-idcard', 'Anything to show or scan')));
  const roll = h('ul', { class: 'q2-roll' },
    [['hemy', '18:52', 'Asked me about breakfast'], ['minibar', '19:15', 'Minibar: Rivella'], ['wake', '21:30', 'Wake-up call for 07:30'], ['bar', '22:40', 'Bar: two beers']].map(([id, t, w]) =>
      h('li', { class: 'q2-line', 'data-tap': '', role: 'button', tabindex: '0', onclick: (e) => { e.stopPropagation(); ctx.say(WHY[id], { play: 'nod' }); } }, h('span', { class: 'q2-t n', text: t }), h('span', { text: w }))));
  const tv = h('li', { class: 'q2-line q2-tv', 'data-tap': '', role: 'button', tabindex: '0', onclick: (e) => { e.stopPropagation(); ctx.say(WHY.tv, { state: 'think' }); } },
    h('span', { class: 'q2-t n', text: '' }), h('span', { class: 'q2-strike', text: 'TV in the room: yes' }));
  roll.append(tv);
  const colC = h('div', { class: 'q2-col is-c gd-rv' }, h('h2', { class: 'q2-k', text: 'What she does carry: her evening' }), roll,
    h('p', { class: 'q2-note', text: 'A made-up example of what the hotel logs' }));
  box.append(h('div', { class: 'q2-cols' }, colA, colB, colC));
  ctx.setSource([{ text: 'UKHospitality 2026: ask for “data only the guest could offer”; EDPB Guidelines 3/2019 ¶86', facts: ['C2', 'E4'] }]);
  R = { colA, colB, colC, tv };
}

export function step(k) {
  const r = R;
  if (!r) return;
  r.colA.classList.toggle('is-shown', k >= 1);
  r.colB.classList.toggle('is-shown', k >= 2);
  r.colC.classList.toggle('is-shown', k >= 3);
  r.tv.classList.toggle('is-on', k >= 4);
}

export function unmount() { R = null; }
