// Slide 7 · 01:45 · Hemy kept no photo, face template, voice recording or transcript of her.   (privacy-cost builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 7. The red field is the building; its right edge is the wall. Inside: the hotel's own systems
// (reads), one box in the back office (Apertus v1.5 8B · the rule · stay data), temi V2's screen (shows), the morning
// report (writes), and the tray of things that never exist. The internet cable runs from the box through the wall into
// the dark column (outside), where temi's cloud and any closed AI are crossed out (FACTS L, allowed claim).
// The field is portrait, so STORY's left / centre / right picture is drawn top to bottom: systems, box, robot and report.
//
// Present: data dots move along the inside links (never along the cable). P, a click on the plug or on "Pull the cable",
//          or the laptop really losing its network pulls the cable: the plug drops, the outside greys out, the dots keep
//          moving. The pill shows navigator.onLine and, with a backend, /api/health every 3 s; "Apertus: local ·
//          answering" appears only when /api/health says llm_ok. No backend: SIMULATION badge.
//          W (or a click on "Why not her face?") swaps the drawing for the two check-ins side by side: with a face check,
//          and with Hemy. T (or a click on "writes") shows one entry of the morning report: from /api/staff/report when a
//          backend answers, else the bundled entry of the recorded demo session. Room masked, never the answers.
//          Next builds (Sat night): 1 "never exists", 2 the outside, 3 why not her face. W and T work at any step.
// Print:   the cable unplugged, all labels, the face sentence; no pill and no buttons (live information only).
// Numbers: none of our own. The trace shows the engine's evidence bits, labelled with where they come from.
// Final assembly (Fri evening): no staged cable pull any more (no button, no P key): the plug drops only when the laptop
//          really loses its network, and print shows it plugged in. The outside reads "Our app sends nothing to temi's
//          cloud or any closed AI". Headline: one entry per try, no photo, no voice, no answers. The fifth source is
//          Hemy's own chat topics (it asks about them); "voice print" is "voice recording" as in the headline; the work
//          column says retention is not decided and where it was tested; the trace adds an unrounded total.

export const key = 'dataflow';
export const title = 'For a lost key, Hemy keeps one entry per try: no photo, no voice, no answers.';
export const corner = '01:45';
export const palette = 'night';
export const seconds = [25, 45];
export const facts = ['E4', 'E1', 'E6', 'E7', 'D11', 'B5', 'L'];
export const css = true;
export const notes = `- "What does Hemy keep of Lena's night? It reads stay data the hotel already has, and the topics she asked Hemy about at check-in. It writes one entry per try: the outcome, which kinds of questions, right or wrong, and the evidence. Never her answers. A photo, a face template, a voice recording, a transcript: none of them is ever stored. A spoken answer becomes text in memory, in the hotel, and is never written down."
- If asked "what do you store?": one entry per try; and, for this event only, the words given to the one open test question (shadow mode, staff only, deleted after the event; docs/night/W2-OPEN.md).
- "Everything runs on one box in the back office. Our app sends nothing to temi's cloud or to any closed AI."
- "Why not just check her face? We wrote that version first, consent text and all, and threw it out. It takes biometric data from every guest, for a lockout that may never happen. And EU guidance says a face check must offer a way in without a face anyway (EDPB 3/2019 para 86, E4). This is that way."
- How long the entry is kept: not decided yet (O3). Helbling wants data minimised "in the sense of time" (B5). Say that, and nothing else.
- Where it ran: on this laptop. The robot's screen was tested as a laptop browser at temi's screen size, never on the robot (plan-temi section 4). Never say "runs on Hemy" or "air-gapped".
- 7 min adds:
  - Helbling asked "what do we have stored or transmitted there?" (B5, W 18:22). Read the arrows one by one.
  - W: the two check-ins side by side. The face check adds a consent with two equal buttons, a face capture and a template kept until checkout, and it still needs the other way. Hemy adds one plain notice.
  - T: one entry of the morning report: question types, right or wrong, evidence, and the unrounded total. Room masked on the beamer; her answers are not in it.
- Keep for Q&A: "No Swiss rule requires a hotel to copy your ID" (E7). For Switzerland, consent must be voluntary: FADP Art. 6(6) (E1). The FDPIC guide says biometrics only where less intrusive means fail (2009, under the old law, E6). The EDPB guidance (E4) does not bind Swiss hotels.
- temi can recognise faces on the robot (D11): never argue it can't. Argue with consent, enrolment and the law.
- Say "local", never "offline" or "Wi-Fi off", until acceptance test 5 passes and FACTS records it. If the laptop really loses its network, the plug drops by itself; that is the only way it moves.
- Keys: W: why not face. T: one report entry. Next goes straight on.
- Never say: "Swiss hotels keep no ID copies", "nothing stored", "compliant", "illegal", "temi can't do faces".`;

// ----------------------------------------------------------------------------------------------- geometry (slide px)
// The field is 864 x 1080; the picture runs x 72..792, y 128..1008. The wall is the field's right edge (x 864).
const SYS = [
  { id: 'p-calendar', label: 'booking' },
  { id: 'p-cup', label: 'bar till' },
  { id: 'p-minibar', label: 'minibar log' },
  { id: 'p-bell', label: 'requests' },
  { id: 'p-ask', label: 'chat topics' },
];
const G = {
  capY: 128,
  sysTop: 178, colW: 144,
  busY: 300,
  dropX: 216,
  box: { x: 72, y: 376, w: 600, h: 160 },
  cableY: 456,
  screen: { x: 92, y: 600, w: 160, h: 100 },
  showX: 172,
  writeX: 624, writeY: 572,
  report: { x: 696, y: 604, w: 96, h: 124 },
  trayY: 812,
};
const TRAY = [
  { key: 'photo', label: 'photo' },
  { key: 'face', label: 'face template' },
  { key: 'voice', label: 'voice recording' },
  { key: 'text', label: 'transcript' },
];
const sysX = (i) => 72 + G.colW / 2 + i * G.colW;

function arrowHead(svg, x, y, dir) {
  // a small filled triangle with its tip at (x, y), pointing down, up or right
  const p = dir === 'down' ? [[x - 9, y - 14], [x + 9, y - 14], [x, y]] : dir === 'up' ? [[x - 9, y + 14], [x + 9, y + 14], [x, y]] : [[x - 14, y - 9], [x - 14, y + 9], [x, y]];
  return svg('path', { d: 'M' + p.map((q) => q.join(' ')).join(' L') + ' Z', class: 'pc7-head' });
}

function trayShape(svg, key, x, y) {
  // dashed, empty outlines (124 x 92): nothing is inside, because nothing like it is ever made
  const g = svg('g', { transform: 'translate(' + x + ' ' + y + ')', class: 'pc7-ghost' });
  if (key === 'photo') g.append(svg('rect', { x: 26, y: 0, width: 72, height: 92, rx: 6 }), svg('circle', { cx: 62, cy: 36, r: 14 }), svg('path', { d: 'M38 84 C42 62 82 62 86 84' }));
  if (key === 'face') g.append(svg('ellipse', { cx: 62, cy: 46, rx: 34, ry: 44 }), svg('path', { d: 'M48 40 h4 M72 40 h4 M54 64 h16' }));
  if (key === 'voice') g.append(svg('rect', { x: 8, y: 18, width: 108, height: 56, rx: 28 }), svg('path', { d: 'M30 46 H38 M48 34 V58 M62 26 V66 M76 36 V56 M88 46 H94' }));
  if (key === 'text') g.append(svg('path', { d: 'M28 0 H78 L98 20 V92 H28 Z' }), svg('path', { d: 'M40 40 H86 M40 56 H86 M40 72 H70' }));
  return g;
}

// ----------------------------------------------------------------------------------------------- the data flow (field)
function buildFlow(field, ctx, print) {
  const { h, svg } = ctx.ui;
  const pic = h('div', { class: 'pc7-pic' });
  const art = svg('svg', { class: 'pc7-art', viewBox: '0 0 864 1080', width: 864, height: 1080, 'aria-hidden': 'true' });
  const flow = svg('g', { class: 'pc7-flow' });
  const b = G.box;
  const s = G.screen;
  const r = G.report;
  const rx = r.x + r.w / 2;

  // reads: the hotel's systems -> bus -> the box
  const wires = svg('g', { class: 'pc7-wires' });
  SYS.forEach((x, i) => wires.append(svg('path', { d: 'M' + sysX(i) + ' ' + (G.busY - 26) + ' V' + G.busY })));
  wires.append(svg('path', { d: 'M' + sysX(0) + ' ' + G.busY + ' H' + sysX(SYS.length - 1) }));
  wires.append(svg('path', { d: 'M' + G.dropX + ' ' + G.busY + ' V' + (b.y - 6) }));
  flow.append(wires);
  flow.append(arrowHead(svg, G.dropX, b.y - 2, 'down'));
  // below the box (hidden while one report entry is open): shows, writes, the robot and the report
  const lower = svg('g', { class: 'pc7-lower' });
  const lw = svg('g', { class: 'pc7-wires' });
  lw.append(svg('path', { d: 'M' + G.showX + ' ' + (b.y + b.h + 6) + ' V' + (s.y - 8) }));                                  // shows: box <-> screen
  lw.append(svg('path', { d: 'M' + G.writeX + ' ' + (b.y + b.h) + ' V' + G.writeY + ' H' + rx + ' V' + (r.y - 6) }));      // writes: box -> report
  lower.append(lw);
  lower.append(arrowHead(svg, G.showX, s.y - 4, 'down'), arrowHead(svg, G.showX, b.y + b.h + 2, 'up'));
  lower.append(arrowHead(svg, rx, r.y - 2, 'down'));

  // data dots: CSS moves them with transform only, present mode with motion only, never along the cable
  if (!print) {
    flow.append(svg('g', { class: 'pc7-dots' }, svg('circle', { cx: G.dropX, cy: G.busY, r: 8, class: 'pc7-dot d-read' })));
    lower.append(svg('g', { class: 'pc7-dots' },
      svg('circle', { cx: G.showX, cy: b.y + b.h + 8, r: 8, class: 'pc7-dot d-show' }),
      svg('circle', { cx: G.showX, cy: s.y - 10, r: 8, class: 'pc7-dot d-tap' }),
      svg('circle', { cx: G.writeX, cy: b.y + b.h + 4, r: 8, class: 'pc7-dot d-write' })));
  }

  // the box: one black slab, as the key card, with the red mark
  flow.append(svg('rect', { x: b.x, y: b.y, width: b.w, height: b.h, rx: 18, class: 'pc-black pc-edge' }));
  flow.append(svg('rect', { x: b.x + 28, y: b.y + 87, width: 20, height: 20, class: 'pc-mark' }));

  // temi V2 as STORY draws it: a tablet on a stand, Hemy's face on the screen
  const cx = s.x + s.w / 2;
  lower.append(svg('path', { d: 'M' + (cx - 7) + ' ' + (s.y + s.h - 4) + ' h14 l4 66 h-22 Z', class: 'pc-black' }));
  lower.append(svg('path', { d: 'M' + (cx - 56) + ' ' + (s.y + s.h + 84) + ' C' + (cx - 54) + ' ' + (s.y + s.h + 58) + ' ' + (cx + 54) + ' ' + (s.y + s.h + 58) + ' ' + (cx + 56) + ' ' + (s.y + s.h + 84) + ' Z', class: 'pc-black' }));
  lower.append(svg('g', { transform: 'rotate(-5 ' + cx + ' ' + (s.y + s.h) + ')' },
    svg('rect', { x: s.x, y: s.y, width: s.w, height: s.h, rx: 12, class: 'pc-black' }),
    svg('rect', { x: s.x + 9, y: s.y + 9, width: s.w - 18, height: s.h - 18, rx: 7, class: 'pc-screen' }),
    svg('rect', { x: cx - 33, y: s.y + 22, width: 66, height: 52, rx: 16, class: 'pc-black' }),
    svg('rect', { x: cx - 18, y: s.y + 34, width: 10, height: 18, rx: 5, class: 'pc-eye' }),
    svg('rect', { x: cx + 8, y: s.y + 34, width: 10, height: 18, rx: 5, class: 'pc-eye' }),
    svg('path', { d: 'M' + (cx - 10) + ' ' + (s.y + 60) + ' q10 7 20 0', class: 'pc-smile' })));

  // the morning report: one page
  lower.append(svg('path', { d: 'M' + r.x + ' ' + r.y + ' H' + (r.x + r.w - 24) + ' L' + (r.x + r.w) + ' ' + (r.y + 24) + ' V' + (r.y + r.h) + ' H' + r.x + ' Z', class: 'pc7-page' }));
  [42, 62, 82, 102].forEach((dy, i) => lower.append(svg('path', { d: 'M' + (r.x + 16) + ' ' + (r.y + dy) + ' H' + (r.x + r.w - (i === 3 ? 40 : 16)), class: 'pc7-pageline' })));

  // the internet cable: from the box through the wall. Pulled, it swings down around the box (rotation only).
  flow.append(svg('g', { class: 'pc7-cable' },
    svg('path', { d: 'M' + (b.x + b.w) + ' ' + G.cableY + ' H802', class: 'pc7-cord' }),
    svg('rect', { x: 800, y: G.cableY - 16, width: 40, height: 32, rx: 6, class: 'pc7-plug' }),
    svg('path', { d: 'M840 ' + (G.cableY - 8) + ' h16 M840 ' + (G.cableY + 8) + ' h16', class: 'pc7-pins' })));
  flow.append(svg('rect', { x: 852, y: G.cableY - 28, width: 12, height: 56, class: 'pc7-socket' }));
  flow.append(lower);
  art.append(flow);

  // the tray stays in both views
  const trayW = 720 / TRAY.length;
  const tray = svg('g', { class: 'pc7-tray' });
  TRAY.forEach((t, i) => tray.append(trayShape(svg, t.key, 72 + i * trayW + (trayW - 124) / 2, G.trayY + 50)));
  art.append(tray);
  pic.append(art);

  // ---- labels: HTML on top of the drawing, so they wrap and keep the deck's type
  const L = (cls, style, ...kids) => h('div', { class: 'pc7-l ' + cls, style }, ...kids);
  const fl = [];
  fl.push(L('pc7-fl soft', { left: '72px', top: G.capY + 'px' }, 'the hotel’s own systems'));
  SYS.forEach((x, i) => fl.push(L('pc7-fl pc7-sys', { left: (sysX(i) - G.colW / 2) + 'px', top: G.sysTop + 'px', width: G.colW + 'px' }, ctx.ui.picto(x.id, 44), h('span', { text: x.label }))));
  fl.push(L('pc7-fl pc7-verb', { left: (G.dropX + 22) + 'px', top: (G.busY + 12) + 'px', width: '560px' }, h('b', { text: 'reads: ' }), 'stay data the hotel already holds'));
  // the fifth source is Hemy's own log of what she asked it at check-in: topics only
  fl.push(L('pc7-fl pc7-boxtitle', { left: (b.x + 28) + 'px', top: (b.y + 22) + 'px', width: (b.w - 56) + 'px' }, 'One box in the back office'));
  fl.push(L('pc7-fl pc7-boxparts', { left: (b.x + 62) + 'px', top: (b.y + 80) + 'px', width: (b.w - 90) + 'px' }, 'Apertus v1.5 8B · the rule · stay data'));
  fl.push(L('pc7-fl pc7-boxnote', { left: (b.x + 28) + 'px', top: (b.y + 116) + 'px', width: (b.w - 56) + 'px' }, 'In the demo, the box is this laptop.'));
  fl.push(L('pc7-fl pc7-cablelbl soft', { left: (b.x + b.w + 16) + 'px', top: (G.cableY - 50) + 'px', width: (792 - b.x - b.w - 16) + 'px' }, 'internet'));
  fl.push(L('pc7-fl pc7-low pc7-verb', { left: (G.showX + 24) + 'px', top: (b.y + b.h + 12) + 'px', width: (G.writeX - G.showX - 48) + 'px' }, h('b', { text: 'shows: ' }), 'questions and taps'));
  fl.push(L('pc7-fl pc7-low', { left: '268px', top: (s.y + s.h + 10) + 'px', width: '300px' }, h('b', { class: 'pc7-blk', text: 'temi V2:' }), h('span', { class: 'pc7-blk', text: 'the screen and speaker' })));
  const writesKids = [h('b', { text: 'writes: ' }), 'outcome, question types, evidence; never answers'];
  const writes = print ? L('pc7-fl pc7-low pc7-verb pc7-writes', { left: '288px', top: (G.writeY + 34) + 'px', width: '392px' }, ...writesKids)
    : h('button', { class: 'pc7-l pc7-fl pc7-low pc7-verb pc7-writes', type: 'button', 'aria-label': 'Show one entry of the morning report', style: { left: '288px', top: (G.writeY + 34) + 'px', width: '392px' } }, ...writesKids);
  fl.push(writes);
  fl.push(L('pc7-fl pc7-low pc7-right', { left: '600px', top: (r.y + r.h + 10) + 'px', width: '192px' }, 'morning report'));
  pic.append(...fl);

  pic.append(L('pc7-traytitle', { left: '72px', top: G.trayY + 'px' }, 'never stored'));
  TRAY.forEach((t, i) => pic.append(L('pc7-trayname', { left: (72 + i * trayW) + 'px', top: (G.trayY + 148) + 'px', width: trayW + 'px' }, t.label)));

  field.append(pic);
  return { pic, writes };
}

// ----------------------------------------------------------------------------------------------- the two check-ins (W)
const ROUTE_FACE = [
  { t: 'booking' },
  { t: 'ID for the police form' },
  { t: 'consent', extra: true, buttons: true, branch: 'No → the other way: still\u00A0required' },
  { t: 'face capture', extra: true },
  { t: 'template kept until checkout', extra: true, kept: true },
  { t: 'room card' },
];
const ROUTE_HEMY = [
  { t: 'booking' },
  { t: 'ID for the police form' },
  { t: 'one plain notice', extra: true },
  { t: 'room card' },
];
function buildRoutes(field, ctx) {
  const { h } = ctx.ui;
  const wrap = h('div', { class: 'pc7-routes', 'aria-hidden': 'true' });
  const col = (title, stops, foot) => {
    const c = h('div', { class: 'pc7-route' }, h('div', { class: 'pc7-rtitle', text: title }));
    const list = h('ol', { class: 'pc7-stops' });
    stops.forEach((s) => {
      const li = h('li', { class: 'pc7-stop' + (s.extra ? ' is-extra' : '') + (s.kept ? ' is-kept' : '') }, h('i'), h('span', { class: 'pc7-st', text: s.t }));
      if (s.buttons) li.append(h('span', { class: 'pc7-btns' }, h('b', { text: 'Yes' }), h('b', { text: 'No' })));
      if (s.branch) li.append(h('span', { class: 'pc7-branch', text: s.branch }));
      list.append(li);
    });
    c.append(list);
    if (foot) c.append(h('p', { class: 'pc7-rfoot', text: foot }));
    return c;
  };
  wrap.append(h('div', { class: 'pc7-rhead', text: 'Check-in, for every guest' }),
    h('div', { class: 'pc7-rcols' },
      col('with a face check', ROUTE_FACE, null),
      col('with Hemy', ROUTE_HEMY, 'Questions come only if a guest is locked out.')));
  field.append(wrap);
  return wrap;
}

// ----------------------------------------------------------------------------------------------- one report entry (T)
const OUTCOME = { FULL: 'key until checkout', LIMITED: 'key until 07:00', HUMAN: 'handed to a person' };
const RESULT = { right: 'right', wrong: 'wrong', dont_know: 'don’t know' };
function bitsText(v) {
  const n = Number(v);
  if (!isFinite(n)) return '';
  if (Math.abs(n) < 0.05) return '0';
  return (n > 0 ? '+' : '−') + Math.abs(n).toFixed(1);
}
function buildTrace(ctx) {
  const { h } = ctx.ui;
  const card = h('div', { class: 'pc7-trace', 'aria-live': 'polite' });
  card.hidden = true;
  return { card, fill(entry, kind, note) {
    card.textContent = '';
    const head = h('div', { class: 'pc7-thead' }, h('span', { class: 'pc7-ttitle', text: 'One entry of the morning report' }), ctx.ui.badge(kind));
    const tr = Array.isArray(entry.trace) ? entry.trace.slice(0, 6) : [];
    const meta = h('div', { class: 'pc7-tmeta' });
    meta.textContent = 'Room ••• · ' + (OUTCOME[entry.outcome] || String(entry.outcome || 'open')) + ' · ' + (entry.n_questions || tr.length) + ' questions';
    const rows = h('div', { class: 'pc7-trows' }, h('div', { class: 'pc7-trow is-head' }, h('span', { text: 'question type' }), h('span', { text: 'answer was' }), h('span', { text: 'evidence, bits' })));
    tr.forEach((x) => rows.append(h('div', { class: 'pc7-trow' },
      h('span', { text: String(x.family || '').replace(/_/g, ' ') }), h('span', { text: RESULT[x.result] || String(x.result || '') }), h('span', { class: 'n', text: bitsText(x.delta_bits) }))));
    // the total unrounded, as the engine summed it (the rows above are rounded to one decimal)
    const tot = tr.reduce((a, x) => a + (isFinite(Number(x.delta_bits)) ? Number(x.delta_bits) : 0), 0);
    if (tr.length) rows.append(h('div', { class: 'pc7-trow is-total' }, h('span', { text: 'total' }), h('span'), h('span', { class: 'n', text: tot.toFixed(2) })));
    card.append(head, meta, rows, h('p', { class: 'pc7-tnote', text: note }));
  } };
}

// ----------------------------------------------------------------------------------------------- mount
export function mount(el, ctx) {
  const { h, svg } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);
  const sec = ctx.section || el.closest('.slide');

  const flow = buildFlow(field, ctx, print);
  const routes = buildRoutes(field, ctx);
  const trace = buildTrace(ctx);
  field.append(trace.card);

  // ---- work column: headline, the outside, the face sentence, the live pill
  work.append(ctx.ui.headline({ text: 'For a lost key, Hemy keeps\none entry per try: no photo,\nno voice, no answers.' }));

  const cloud = svg('svg', { class: 'pc7-cloud', viewBox: '0 0 150 96', width: 150, height: 96, 'aria-hidden': 'true' },
    svg('path', { d: 'M38 82 H114 A26 26 0 0 0 112 30 A36 36 0 0 0 46 24 A30 30 0 0 0 38 82 Z', class: 'pc7-cloudline' }),
    svg('path', { d: 'M16 90 L134 8', class: 'pc7-strike' }));
  const outside = h('div', { class: 'pc7-outside' },
    h('i', { class: 'pc7-outcord' }),
    h('span', { class: 'pc7-netlbl', text: 'outside the building' }),
    cloud,
    h('div', { class: 'pc7-notused' }, h('span', { class: 'pc7-nu1' }, 'Our app sends nothing', h('br'), 'to temi’s cloud or', h('br'), 'any closed AI.')));
  work.append(outside);

  const faceLead = print ? h('b', { class: 'pc7-facelead', text: 'Why not her face?' })
    : h('button', { class: 'pc7-facelead', type: 'button', text: 'Why not her face?', 'aria-pressed': 'false' });
  const face = h('p', { class: 'pc7-face' }, faceLead, ' It takes biometric data from every guest, for a lockout that may never happen.');
  face.dataset.facts = 'E4 E6';
  work.append(face);
  work.append(h('div', { class: 'pc7-facts' },
    // fix pass, Sat 03:00: tonight's build keeps the words of the one open test question (shadow mode, staff only,
    // docs/night/W2-OPEN.md, WAVE2.md 8); spoken answers are text in memory only (docs/voice/VOICE.md 548)
    h('p', { class: 'pc7-except', text: 'One exception, for this test only: the words given to one extra question, which changes nothing, are kept for staff and deleted after the event.' }),
    h('p', { text: 'How long an entry is kept: not decided yet.' }),
    h('p', { text: 'Tested on this laptop; temi’s screen as a browser at its size, not on the robot.' })));

  const pill = h('div', { class: 'pc7-pill' });
  if (!print) work.append(h('div', { class: 'pc7-pillrow' }, pill));

  ctx.setSource([
    { text: 'what Hemy reads and writes: its engine and morning report (engine.py, staff report)', facts: ['L'] },
  ]);

  // ---- state
  let pulled = false;   // print: plugged in. Present: only the real network event pulls it.
  let showFace = false;
  let showTrace = false;
  let health = ctx.health;

  function renderPill() {
    pill.textContent = '';
    const online = navigator.onLine !== false;
    let txt;
    if (ctx.live) {
      const answering = !!(health && health.ok && health.llm_ok === true);
      pill.append(ctx.ui.badge('auto'));
      // fix pass: 'network on' under "sends nothing" invited the wrong question; the pill names the network only when it is gone
      txt = (online ? '' : 'no network · ') + (answering ? 'Apertus: local, on this laptop · answering' : 'Apertus: not answering');
    } else {
      pill.append(ctx.ui.badge('simulation'));
      txt = (online ? '' : 'no network · ') + 'demo laptop, no backend here';
    }
    pill.append(h('span', { class: 'pc7-pilltxt', text: txt }));
  }
  function render() {
    sec.classList.toggle('pc7-is-pulled', pulled);
    sec.classList.toggle('pc7-is-face', showFace);
    sec.classList.toggle('pc7-is-trace', showTrace && !showFace);
    trace.card.hidden = !(showTrace && !showFace);
    routes.setAttribute('aria-hidden', showFace ? 'false' : 'true');
    if (print) return;
    faceLead.setAttribute('aria-pressed', showFace ? 'true' : 'false');
    renderPill();
  }
  render();
  if (print) return;

  // one report entry: the newest session with a trace from the backend, else the bundled recorded one
  let traceSeq = 0;
  function loadTrace() {
    const seq = ++traceSeq;
    const bundled = () => ctx.fetchJSON('assets/privacy-cost/trace-sample.json').then((d) => {
      if (seq !== traceSeq) return;
      trace.fill(d, ctx.live ? 'recorded' : 'simulation', d.label || 'Recorded demo session (replay). Not a measurement.');
    }).catch(() => { if (seq === traceSeq) trace.fill({ trace: [], outcome: '' }, 'simulation', 'No entry to show.'); });
    if (!ctx.live) return bundled();
    return ctx.api('/api/staff/report', undefined, { timeoutMs: 2500 }).then((d) => {
      if (seq !== traceSeq) return;
      const list = (d && Array.isArray(d.sessions) ? d.sessions : []).filter((x) => Array.isArray(x.trace) && x.trace.length);
      if (!list.length) return bundled();
      list.sort((a, b2) => String(b2.ended || b2.started || '').localeCompare(String(a.ended || a.started || '')));
      trace.fill(list[0], 'auto', 'The newest entry tonight. Her answers are not in the report; the room is masked on this screen.');
    }).catch(() => bundled());
  }

  function setPulled(on) { pulled = on == null ? !pulled : !!on; render(); }
  function setFace(on) { showFace = on == null ? !showFace : !!on; if (showFace) showTrace = false; render(); }
  function setTrace(on) { showTrace = on == null ? !showTrace : !!on; if (showTrace) { showFace = false; loadTrace(); } render(); }

  sec.classList.toggle('pc7-is-moving', !!ctx.motion);
  ctx.listen(faceLead, 'click', () => setFace());
  ctx.listen(flow.writes, 'click', () => setTrace());
  ctx.listen(trace.card, 'click', () => setTrace(false));
  // the real network, and only it: losing it pulls the cable, getting it back plugs it in again
  ctx.listen(window, 'offline', () => setPulled(true));
  ctx.listen(window, 'online', () => setPulled(false));
  if (ctx.live) {
    const poll = () => ctx.api('/api/health', undefined, { timeoutMs: 1500 }).then((d) => { health = d; renderPill(); }).catch(() => { health = null; renderPill(); });
    poll();
    ctx.every(3000, poll);
  }
  // Builds (live deck, Sat night): the flow with its moving dots stands first (data stays inside the building); then
  // "never exists", then the outside crossed out, then why not her face. Entered backwards: all of it.
  const trayEls = Array.prototype.slice.call(field.querySelectorAll('.pc7-tray, .pc7-traytitle, .pc7-trayname'));
  // fix pass, Sat 03:00: the small print (with the one exception to "no answers") stands from the start, next to the headline
  ctx.steps(ctx.reveal([trayEls, outside, face], { initial: 0 }));
  sec._pc7 = { setPulled, setFace, setTrace, get pulled() { return pulled; }, get face() { return showFace; }, get trace() { return showTrace; } };
}

export function onKey(e, ctx) {
  const api = ctx && ctx.section && ctx.section._pc7;
  if (!api) return false;
  const k = e.key;
  if (k === 'w' || k === 'W') { api.setFace(); return true; }   // F is the deck's full screen
  if (k === 't' || k === 'T') { api.setTrace(); return true; }
  return false;
}
