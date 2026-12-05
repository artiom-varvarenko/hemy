// Slide 2 · 01:07 · Hemy asks what she did tonight, not who she is.             (open-close builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 2. Field: a till roll "Lena's stay (illustrative)": one line per thing the hotel's own
// systems logged, a tag for the system, and a black weight bar drawn from the engine's weights (H1: a right answer
// to a 4-5 option question counts about 2.1-2.2 bits, the same scale as slide 6; about five right answers make a key
// until checkout, H2). "TV in the room: yes" is struck: everyone would say yes, so it counts nothing.
// Final assembly (Fri evening): Helbling's "even without your ID" promoted under the headline; "Never asked" moved to
// the field at M size, without "diet" (drinks are answers here); the re-link line moved to the notes.
// Work column: Hemy's real question screen (questions.yaml minibar_drink, the catalog's drinks, i18n labels).
//
// Present: each Next prints one receipt line (the TV line last, then its strike), then the question deals in and
//          rolls de -> fr -> it -> en (the four fixed strings in questions.yaml; no model call). ?auto=1: timed.
// Print:   the whole receipt, the German question with its English gloss, the sources and the small print.
// Numbers: none. The times are props of an illustrative stay, and the strip says so.

export const key = 'evening';
export const title = 'Hemy asks what she did tonight, not who she is.';
export const corner = '01:07';
export const palette = 'night';
export const seconds = [25, 35];
export const facts = ['C2', 'C3', 'B3', 'H1', 'D1'];
export const css = true;
export const notes = `- "Hemy wakes up. It doesn't ask for an ID, a code or her face: she has none of them on her. It asks about her own evening, things the hotel's systems already logged: the minibar, the bar, her wake-up call, even what she asked Hemy at check-in."
- "Each answer counts by how few of tonight's other guests could give it. 'Is there a TV in your room?' would count for nothing, so Hemy never asks it."
- "This starts from what a good night porter does, and we say so: ask what was never said aloud. Name and room number never count. UK hotel guidance calls it 'data only the guest could offer'. And Helbling's own concierge promises a new card 'even without your ID'. This is how."
- "Each right answer counts about the same, so a key until checkout takes about five of them. And Hemy never asks about health, intimacy, religion or other people's names."
- 7 min adds:
  - "One tap per question, in German, French, Italian or English, and 'I don't know' is always there."
  - NIST rules out knowledge questions as proof of identity (D1). The hotel identified her at check-in; Hemy only reconnects her to her own stay, and code limits what that can open. ("You showed your ID at check-in; Hemy only re-links you to your own stay.")
- If asked "you ask what she drank, on a screen in the lobby?": the screen shows the options, never which one is right, and never says right or wrong; one tap per question. A drink from the minibar is a fact of her stay, not about her health or diet. Someone standing behind her sees her taps: that is the watcher of slide 8, our weakest case, and we say so.
- If asked why "I don't know" costs nothing: a wrong tap counts against her, "I don't know" counts zero, so an honest guest is not punished for forgetting. An impostor who skips everything never collects evidence and ends with the night manager.
- Keys: Next x6 prints the receipt (four evening lines, 01:07, then the TV line and its strike); the 7th Next deals in the question, which then rolls through the four languages. The next Next goes to slide 3.
- If asked: the four question texts are written templates (questions.yaml). Apertus phrases from them and code checks the result; never say Apertus "translates the questions".`;

// The receipt: illustrative props (STORY slide 2). bar: the right answer's weight in bits (engine formula, H1; the
// same illustrative weights as slide 6 and the recorded session: 2.17 minibar and requests, 2.14 bar), drawn on a
// scale of 2.5 bits = the full cell. No cap tick: with 4-5 options the 1-in-20 cap never binds.
const BAR_SCALE = 2.5;
const RECEIPT = [
  { time: '18:52', what: 'Asked about breakfast', tag: 'Hemy check-in log, topic only', bar: 2.0 / BAR_SCALE },
  { time: '19:15', what: 'Minibar: Rivella', tag: 'minibar log', bar: 2.17 / BAR_SCALE },
  { time: '21:30', what: 'Wake-up call for 07:30', tag: 'requests', bar: 2.17 / BAR_SCALE },
  { time: '22:40', what: 'Bar: two beers', tag: 'bar till', bar: 2.14 / BAR_SCALE },
  { time: '', what: 'TV in the room: yes', tag: 'everyone would say yes: counts nothing', struck: true },
  { time: '01:07', what: 'Locked out', tag: '', now: true },
];
const PRINT_ORDER = [0, 1, 2, 3, 5, 4];   // the TV line prints last

// questions.yaml minibar_drink, the demo catalog's drinks (src/hotel/catalog.yaml) with their i18n.py labels
const LANGS = ['de', 'fr', 'it', 'en'];
const LANG_NAME = { de: 'Deutsch', fr: 'Français', it: 'Italiano', en: 'English' };
const Q = {
  de: 'Welches Getränk haben Sie aus der Minibar genommen?',
  fr: 'Quelle boisson avez-vous prise dans le minibar ?',
  it: 'Quale bevanda ha preso dal minibar?',
  en: 'Which drink did you take from the minibar?',
};
const QN = { de: 'Frage 1', fr: 'Question 1', it: 'Domanda 1', en: 'Question 1' };
const OPTIONS = [
  { de: 'Coca-Cola', fr: 'Coca-Cola', it: 'Coca-Cola', en: 'Coca-Cola' },
  { de: 'Orangensaft', fr: 'Jus d’orange', it: 'Succo d’arancia', en: 'Orange juice' },
  { de: 'Rivella', fr: 'Rivella', it: 'Rivella', en: 'Rivella' },
  { de: 'Bier (Feldschlösschen)', fr: 'Bière (Feldschlösschen)', it: 'Birra (Feldschlösschen)', en: 'Beer (Feldschlösschen)' },
  { de: 'Mineralwasser', fr: 'Eau minérale', it: 'Acqua minerale', en: 'Mineral water' },
  { de: 'Ich weiss es nicht', fr: 'Je ne sais pas', it: 'Non lo so', en: 'I don’t know' },
];

export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);

  // ---------------------------------------------------------------- field: the till roll
  const zig = (cls) => svg('svg', { class: 'c2-zig ' + cls, viewBox: '0 0 744 16', preserveAspectRatio: 'none', 'aria-hidden': 'true' },
    svg('path', { d: cls === 'top' ? zigPath(744, 16, 24, true) : zigPath(744, 16, 24, false) }));
  const lines = RECEIPT.map((r) => {
    const what = h('div', { class: 'c2-what' }, h('span', { class: 'c2-what-t', text: r.what }));
    if (r.struck) what.append(h('i', { class: 'c2-strike', 'aria-hidden': 'true' }));
    const body = h('div', { class: 'c2-body' }, what);
    if (r.tag) body.append(h('div', { class: 'c2-tag', text: r.tag }));
    const barCell = h('div', { class: 'c2-barcell' });
    if (typeof r.bar === 'number') {
      const bar = h('i', { class: 'c2-bar' });
      bar.style.width = Math.round(r.bar * 100) + '%';
      barCell.append(bar);
    }
    return h('li', { class: 'c2-line' + (r.struck ? ' is-struck' : '') + (r.now ? ' is-now' : '') },
      h('div', { class: 'c2-time n', text: r.time }), body, barCell);
  });
  const legendBar = h('i', { class: 'c2-bar c2-legend-bar' });
  const receipt = h('div', { class: 'c2-receipt' },
    zig('top'),
    h('div', { class: 'c2-paper' },
      h('div', { class: 'c2-head' },
        h('div', { class: 'c2-hotel', text: 'Hotel Apertus Basel' }),
        h('div', { class: 'c2-title' }, h('span', { class: 'c2-title-t', text: 'Lena’s stay' }), h('span', { class: 'c2-ill', text: ' (illustrative)' }))),
      h('div', { class: 'c2-legend' }, legendBar, h('span', { text: 'One right answer counts about the same each time' })),
      h('ol', { class: 'c2-lines' }, lines)),
    zig('bottom'));
  const never = h('p', { class: 'c2-never', text: ctx.ui.noOrphan('Never asked: health, intimacy, religion or other people’s names.') });
  field.append(h('div', { class: 'c2-fieldpic' }, receipt, never));

  // ---------------------------------------------------------------- work column: the claim and Hemy's question screen
  work.append(ctx.ui.headline({ text: 'Hemy asks what she did\ntonight, not who she is.',
    sub: 'Helbling’s concierge already promises a new card “even without your ID”. This is how.' }));
  const qn = h('span', { class: 'c2-qn-t' });
  const pills = LANGS.map((l) => h('span', { class: 'c2-lang', dataset: { lang: l }, text: LANG_NAME[l] }));
  const qText = h('p', { class: 'c2-q-text' });
  const gloss = h('p', { class: 'c2-gloss' });
  const opts = OPTIONS.map(() => h('div', { class: 'c2-opt' }, h('span')));
  const screen = h('div', { class: 'c2-screen', 'aria-label': 'Hemy’s question screen' },
    h('div', { class: 'c2-screen-top' }, h('div', { class: 'c2-qn' }, ctx.ui.picto('p-minibar', 44), qn), h('div', { class: 'c2-langs' }, pills)),
    qText, gloss, h('div', { class: 'c2-opts' }, opts));
  work.append(screen);

  ctx.setSource([
    { text: 'UKHospitality 2026: ask for “data only the guest could offer”', facts: ['C2'] },
    { text: 'Helbling’s concierge demo, workshop 15:09', facts: ['B3'] },
    { text: 'weights: Hemy’s engine (config.py)', facts: ['H1', 'H2'] },
  ]);

  let li = 0;
  function setLang(i) {
    li = i;
    const l = LANGS[i];
    qn.textContent = QN[l];
    qText.textContent = ctx.ui.noOrphan(Q[l]);
    gloss.textContent = l === 'en' ? '' : Q.en;
    gloss.classList.toggle('is-empty', l === 'en');
    opts.forEach((o, k) => { o.firstChild.textContent = OPTIONS[k][l]; });
    pills.forEach((p) => p.classList.toggle('is-on', p.dataset.lang === l));
  }
  setLang(0);

  // ---------------------------------------------------------------- steps
  const order = PRINT_ORDER.map((k) => lines[k]).concat([screen]);
  const sync = (shown, els) => {
    els.forEach((e, i) => { if (e !== screen) e.classList.toggle('is-on', i < shown); });
    const qOn = els.indexOf(screen) < shown;
    never.classList.toggle('is-off', !qOn);
    if (qOn) startRoll(); else stopRoll();
  };
  const rv = ctx.reveal(order, { initial: 0, onChange: sync });
  if (print || ctx.direction < 0) { lines.forEach((e) => e.classList.add('is-on')); }
  else never.classList.add('is-off');
  ctx.steps(rv);

  // the language roll (greet-roll: out 160 ms, in 240 ms), every 2.6 s; stays German with motion off
  let roll = null;
  function startRoll() {
    if (roll || print || !ctx.motion) return;
    roll = ctx.every(2600, () => {
      const parts = [qn, qText, gloss].concat(opts.map((o) => o.firstChild));
      const outs = parts.map((p) => ctx.animate(p, [{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(-10px)' }], { duration: 160, easing: 'ease-in', fill: 'forwards' }));
      ctx.after(170, () => {
        // drop the held "out" state first: a forwards fill would hide the words again once the "in" ends
        outs.forEach((a) => { if (a) a.cancel(); });
        if (!roll) return;   // stopped meanwhile: stopRoll has put German back
        setLang((li + 1) % LANGS.length);
        parts.forEach((p) => ctx.animate(p, [{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.16,1,.3,1)' }));
      });
    });
  }
  function stopRoll() {
    if (roll) { clearInterval(roll); roll = null; }
    setLang(0);
  }
  if (ctx.direction < 0 && !print) startRoll();
  if (ctx.auto && !print) ctx.every(1600, () => rv.next());
}

// a zig-zag (torn till roll) edge: teeth of width `tw` along a strip w x hgt; top = teeth point up
function zigPath(w, hgt, tw, top) {
  const n = Math.round(w / tw);
  const step = w / n;
  let d = top ? `M0 ${hgt}` : 'M0 0';
  for (let i = 0; i < n; i++) {
    const x0 = i * step;
    d += top ? ` L${(x0 + step / 2).toFixed(1)} 0 L${(x0 + step).toFixed(1)} ${hgt}` : ` L${(x0 + step / 2).toFixed(1)} ${hgt} L${(x0 + step).toFixed(1)} 0`;
  }
  return d + ' Z';
}
