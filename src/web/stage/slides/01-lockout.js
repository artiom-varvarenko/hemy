// Slide 1 · 01:07 · Locked out at 1 a.m., and nobody is at the desk.            (open-close builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 1. The title slide: the dark lobby as Lena sees it. Hemy asleep behind a flat counter,
// the desk bell unlit, her dead key card in her hand; the hotel clock in XL; three facts with their sources.
//
// Present: the clock ticks 01:06 -> 01:07 on entry and the desk bell rings twice, unanswered; Next x3 raises the three lines; the 4th Next plays Hemy's wake
//          (the guest touched the screen) and moves on to slide 2. ?auto=1 raises the lines 2 s apart.
// Print:   the clock at 01:07, Hemy asleep, all three lines.
// Numbers: "5-star", "all night", "reachable by phone or online" (A3). The night porter estimate (I1, CHF 300 per room
//          a month) left the slide at final assembly (Fri evening): small hotels weigh an on-call number, not a porter;
//          it stays in the notes for Q&A.
//          01:07 is a story prop (A1 says only "It is late"), and so is the counter sign "back at 07:00" (the night of I1
//          runs 23:00-07:00; slide 10 opens at 07:00).

export const key = 'lockout';
export const title = 'Locked out at 1 a.m., and nobody is at the desk.';
export const corner = '';   // slide 1 draws the hotel clock itself, in XL
export const palette = 'night';
export const seconds = [20, 25];
export const mark = 'Hemy · a night porter for hotels without one · Team SPARK';
export const facts = ['A1', 'A3', 'B1', 'B2', 'I1'];
export const css = true;
export const notes = `- "It's 1:07. Lena is back from a walk along the Rhine. Her key card doesn't work, her phone and wallet are in the room, and the desk is dark."
- "That's Helbling's own challenge. Under the European star rules, only five-star hotels must staff the desk all night; every other hotel must be reachable by phone or online. So small hotels have an on-call number, and at 1 a.m. that means a phone call she cannot make: her phone is in her room. And it means waking someone up."
- Q&A only (I1, estimate): a night porter would cost a 20-room hotel about CHF 300 per room per month, wages alone (lowest 2026 L-GAV wage, nights 23:00-07:00). Small hotels do not hire one; that is why they use an on-call number.
- How often lockouts happen: we do not know, nobody publishes it (FACTS N2). It is our first question to Helbling.
- 7 min adds:
  - Helbling: "it's interesting for smaller hotels to have something like a digital concierge" (B1, W 03:12).
  - Their slides say: "We can do better" (B2).
- The desk bell rings twice by itself as the slide opens: nobody comes. Let it ring before you speak.
- The sign on the counter says "back at 07:00": the last slide opens at 07:00, when staff read Hemy's one page.
- Keys: Next x2 raises the two lines; the 3rd Next wakes Hemy (the guest touched the screen) and moves on to slide 2.
- Say "European star rules", never "Swiss law" (A3). 01:07 is a story prop (A1).`;

const LINES = [
  { facts: ['A1'], parts: ['“It is late, and no night concierge is available.”'], src: 'Helbling, challenge text' },
  { facts: ['A3'], parts: ['Only ', ['5-star'], ' hotels must staff the desk all night. The rest must be reachable by phone or online, and her phone is in her room.'], src: 'European star rules: Hotelstars Union criteria 2025–2030, nos. 25–29' },
];

// The unlit desk bell: outline only, the counter's own dim ink (DECISION signage grid, square caps).
function bell(svg) {
  return svg('svg', { class: 'c1-bell', viewBox: '0 0 120 84', 'aria-hidden': 'true' },
    svg('path', { d: 'M14 70 A46 46 0 0 1 106 70 Z' }),
    svg('path', { d: 'M4 78 H116' }),
    svg('path', { d: 'M60 24 V12 M48 10 H72' }),
    svg('path', { class: 'c1-ding', d: 'M36 14 L26 5 M30 26 L17 22' }),
    svg('path', { class: 'c1-ding', d: 'M84 14 L94 5 M90 26 L103 22' }));
}

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const print = ctx.mode === 'print';
  const back = ctx.direction < 0;
  const { field, work } = ctx.ui.split(el);

  // ---------------------------------------------------------------- field: the dark lobby
  const scene = h('div', { class: 'c1-scene' });
  const hemyHost = h('div', { class: 'c1-hemy' });
  const counter = h('div', { class: 'c1-counter', 'aria-hidden': 'true' }, h('i', { class: 'c1-counter-top' }), h('i', { class: 'c1-counter-body' }));
  const bellBox = h('div', { class: 'c1-bellbox' }, bell(svg));
  const card = ctx.ui.keycard({ w: 252, foot: 'Room', dots: 3, class: 'c1-card' });
  const hand = h('div', { class: 'c1-hand' }, card);
  // the desk's paper sign: back at 07:00 (slide 10 opens at 07:00)
  const sign = h('div', { class: 'c1-sign', 'aria-hidden': 'true' },
    h('span', { class: 'c1-sign-k', text: 'Reception' }), h('span', { class: 'c1-sign-t', text: 'back at 07:00' }));
  scene.append(hemyHost, counter, bellBox, sign, hand);
  field.append(scene);

  // Hemy asleep. The host is sized from the art's own aspect: the adapter's placeholder is a key card (1:1.585),
  // the final rig is a square canvas. Either way its lower part hides behind the counter.
  ctx.hemy(hemyHost, { state: 'sleep', placement: 'hero' }).then((hm) => {
    const a = hm && hm.aspect ? hm.aspect : 1;
    const tall = a < 0.8;
    const hgt = tall ? 470 : 560;
    hemyHost.style.width = Math.round(hgt * a) + 'px';
    hemyHost.style.height = hgt + 'px';
    hemyHost.classList.toggle('is-card', tall);
    if (hm.setNight) hm.setNight(true);
    const rig = hemyHost.querySelector('svg');
    if (rig && (print || !ctx.motion)) rig.classList.add('hm-reduced');   // the rig's static sleep pose, with fixed z's
    scene._hm = hm;
  });

  // ---------------------------------------------------------------- work column: clock, claim, three facts
  const clock = h('div', { class: 'c1-clock t-xl', 'aria-label': '01:07' });
  const minute = h('span', { class: 'c1-min' });
  clock.append(document.createTextNode('01:0'), minute);
  const startAt = print || back || !ctx.motion ? '7' : '6';
  minute.textContent = startAt;
  work.append(clock);
  work.append(ctx.ui.headline({ text: 'Locked out at 1 a.m., and\nnobody is at the desk.' }));
  // fix pass, Sat 03:00: the submitted PDF has no narrator, so its first page names the answer too (print only)
  if (print) work.append(h('p', { class: 'c1-printsub', text: 'Our answer, Hemy: Apertus asks about her stay, code decides, and only a person says no.' }));

  const list = h('ul', { class: 'c1-facts' });
  const items = LINES.map((ln) => {
    const p = h('p', { class: 'c1-fact' });
    ln.parts.forEach((x, i) => {
      const last = i === ln.parts.length - 1;
      p.append(Array.isArray(x) ? h('span', { class: 'n', text: x[0] }) : document.createTextNode(last ? ctx.ui.noOrphan(x) : x));
    });
    const li = h('li', { dataset: { facts: ln.facts.join(' ') } }, p, h('p', { class: 'c1-src', text: ln.src }));
    list.append(li);
    return li;
  });
  work.append(list);

  // the clock ticks to 01:07 (DECISION clock-tick: the changed digit, scale 1.12 -> 1, 240 ms)
  if (startAt === '6') {
    ctx.after(900, () => {
      minute.textContent = '7';
      ctx.animate(minute, [{ transform: 'scale(1.12)' }, { transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.16,1,.3,1)' });
    });
  }

  // she rings the desk bell, twice; nobody comes, and Hemy sleeps on (present with motion only; print shows it still)
  if (!print && !back && ctx.motion) {
    const ring = () => {
      ctx.animate(bellBox, [{ transform: 'none' }, { transform: 'rotate(-6deg)' }, { transform: 'rotate(5deg)' }, { transform: 'rotate(-3deg)' }, { transform: 'none' }],
        { duration: 520, easing: 'ease-out' });
      bellBox.querySelectorAll('.c1-ding').forEach((d) => ctx.animate(d,
        [{ opacity: 0, transform: 'scale(.7)' }, { opacity: .9, transform: 'scale(1)', offset: .25 }, { opacity: 0, transform: 'scale(1.25)' }],
        { duration: 900, easing: 'ease-out' }));
    };
    ctx.after(1700, ring);
    ctx.after(4300, ring);
  }

  // ---------------------------------------------------------------- steps: three lines, then Hemy wakes
  const rv = ctx.reveal(items, { initial: 0 });
  let woke = false;
  ctx.steps({
    next() {
      if (rv.next()) return true;
      if (woke) return false;
      woke = true;
      const hm = scene._hm;
      if (hm && hm.setState) hm.setState('wake');      // the guest has touched the screen (wake -> greet -> listen)
      ctx.after(ctx.motion ? 1500 : 200, () => ctx.nav.next());
      return true;
    },
    prev() {
      if (woke) { woke = false; const hm = scene._hm; if (hm && hm.setState) hm.setState('sleep'); return true; }
      return rv.prev();
    },
  });
  if (ctx.auto && !print) ctx.every(2000, () => rv.next());
}
