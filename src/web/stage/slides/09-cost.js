// Slide 9 · Back office · One box in the back office: about CHF 1.9 per room a month, estimated.   (privacy-cost builder; final assembly, Fri evening)
// Spec: pitch/STORY.md slide 9. The field draws the minimum deployment, flat: the robot (screen and speaker), one hotel-LAN
// line to one small box, and the five hotel systems Helbling connects on the floor below (the icons of slide 7); the
// hotel wall above, the Swiss-provider slot outside.
// Final assembly: the calculator chart and its rooms slider left the slide (critique: a vendor curve and a ratio that
// invite a comparison we cannot make, N11). The work column now holds the two paths side by side, each one estimated
// number (I3, I4), both of Helbling's sentences with their timestamps (B12, "for the whole product"), and the
// small-hotel sentence. "payment" left the field (Hemy charges nothing).
// Present: C (or a tap on the dashed slot) moves the box out to the Swiss provider in the drawing; the text then leaves
//          the hotel (E14). Next builds: the in-hotel path, the Swiss provider, Helbling's words (Sat night).
// Print:   the box in the back office, both paths, both quotes.
// Numbers: CHF 1.9 (mini PC with RTX 3060) and 1.5 (Mac mini M4) per room a month at 20 rooms (I3, estimate); speeds of
//          those boxes are estimates from COST ("~40-50" and "~15-20" tokens/s); about 42 tokens/s measured on the laptop
//          GPU (G1); CHF 0.001 per room a month at Keera, 21.67 checks a month (I4, estimate). Values are read from a
//          verbatim copy of COST in assets/privacy-cost/cost_per_room.json; the constants below are the same values.

export const key = 'cost';
export const title = 'One box in the back office: about CHF 1.9 per room a month, estimated.';
export const corner = 'Back office';
export const palette = 'night';
export const seconds = [20, 50];
export const facts = ['I3', 'I4', 'B12', 'G1', 'G2', 'N11', 'E14', 'B3', 'B10', 'J9', 'L'];
export const css = true;
export const notes = `- "All of this runs on one small box in the back office: Apertus 8B, open weights. A box in our laptop's speed class costs about CHF 1.90 per room a month for a 20-room hotel, hardware and power over three years. A Mac mini is about 1.50, at half the speed or less. Both are our estimates."
- "Or a Swiss provider, pay per use: about a tenth of a cent per room a month, if we assume five lockouts a week. Then the text leaves the hotel."
- "Helbling told us hotels tolerate two or three euros per room, and for 20 rooms no more than 200 euros a month. That is for their whole product, not our check alone."
- Speed: about 42 tokens a second on our laptop GPU (G1), 39 on a Mac Studio (G2). The boxes themselves were not measured; their speeds are estimates from memory bandwidth (COST: mini PC with RTX 3060 about 40–50 tokens/s, Mac mini M4 about 15–20).
- Small hotels: per room the box costs more: at 10 rooms about CHF 3.8 (mini PC) or 3.0 (Mac mini). The provider route does not depend on the number of rooms. Never state where any of this crosses Helbling's figure: two currencies, no checked rate, unclear unit (N11, B12).
- What Helbling connects: booking, bar till, minibar log, requests and the key-card writer. In our demo all five are mock data, and the key writer is a drawing: "APIs / peripherals are not available for the Hackathon" (J9).
- 7 min adds:
  - We replace only "the step in the middle" (B3, W 14:07).
  - It is "transferable to another place" (B10, W 31:50): it needs a screen, a box and the hotel's records.
  - [Press C.] The box moves out to a Swiss provider: "then the text leaves the hotel" (E14). Keera prices read 4 Dec (I4).
  - Our questions for them (O4): what their systems log, and how often lockouts happen.
- Q&A, likely from the PHOENIQS juror: "Why a box in every hotel and not a sovereign cloud?" Both work; the box keeps the stay data in the building; a Swiss provider suits chains, and then the text leaves the hotel.
- Keys: C Swiss provider on/off in the drawing. Next goes straight on.
- Never say "×N cheaper", "CHF 599", "runs on Hemy" or "offline".`;

// ----------------------------------------------------------------------------------------------- data (COST, I3, I4)
const FALLBACK = {
  boxes: [
    { id: 'mac', name: 'Mac mini M4', perMonth: 29.76 },              // COST option_B_onprem_box.mac_mini_m4_16gb.chf_per_month
    { id: 'rtx', name: 'mini PC with RTX 3060', perMonth: 38.30 },     // COST option_B_onprem_box.mini_pc_plus_rtx3060_12gb.chf_per_month
  ],
  cloudFixed: { name: 'PHOENIQS base plan', perMonth: 50 },            // COST option_A_swiss_api.phoeniqs_..._base_plan (fixed fee, READ)
  cloudUse: { name: 'Keera, Apertus v1.5 8B', perRoom20: 0.0013 },     // COST option_A_swiss_api.keera_stepping_stone_apertus_v1.5_8b
};
function fromCost(c) {
  try {
    const b = c.option_B_onprem_box;
    const a = c.option_A_swiss_api;
    const mac = b.mac_mini_m4_16gb.chf_per_month;
    const rtx = b.mini_pc_plus_rtx3060_12gb.chf_per_month;
    const fixed = a.phoeniqs_apertus_v1_5_70b_base_plan || a['phoeniqs_apertus_v1.5_70b_base_plan'];
    const use = a['keera_stepping_stone_apertus_v1.5_8b'];
    if (![mac, rtx].every((v) => typeof v === 'number' && v > 0)) return FALLBACK;
    return {
      boxes: [{ id: 'mac', name: 'Mac mini M4', perMonth: mac }, { id: 'rtx', name: 'mini PC with RTX 3060', perMonth: rtx }],
      cloudFixed: { name: 'PHOENIQS base plan', perMonth: fixed && fixed.chf_per_month_incl_checkin_memory > 0 ? fixed.chf_per_month_incl_checkin_memory : 50 },
      cloudUse: { name: 'Keera, Apertus v1.5 8B', perRoom20: use && use.chf_per_room_per_month > 0 ? use.chf_per_room_per_month : 0.0013 },
    };
  } catch (e) { return FALLBACK; }
}

const fmt1 = (v) => (Math.round(v * 10) / 10).toFixed(1);

// ----------------------------------------------------------------------------------------------- the drawing (field)
// Field coordinates: the field is 864 x 1080; the picture area runs x 72..792, y 136..1008.
const G = {
  wallY: 268,
  slot: { x: 452, y: 146, w: 248, h: 100 },          // the Swiss-cloud slot, outside the wall
  box: { x: 452, y: 500, w: 248, h: 100 },           // the box in the back office
  robot: { x: 96, y: 330, k: 0.8 },                  // top-left of the robot's tablet; the local drawing is 210 x 490, scaled by k
  lanY: 550,
  lanX: 196,                                         // the robot's stem
  busY: 856,
  chips: [
    { id: 'p-calendar', label: 'booking', x: 144 },
    { id: 'p-cup', label: 'bar till', x: 288 },
    { id: 'p-minibar', label: 'minibar log', x: 432 },
    { id: 'p-bell', label: 'requests', x: 576 },
    { id: 'p-key', label: 'key writer', x: 720 },
  ],
};

function drawRobot(svg, x, y, k) {
  // temi V2, flat: tablet head on a hinge, a slim stem, a round base. The screen shows Hemy's face panel.
  const g = svg('g', { class: 'pc9-robot', transform: 'translate(' + x + ' ' + y + ') scale(' + (k || 1) + ')' });
  const head = svg('g', { transform: 'rotate(-6 105 128)' },
    svg('rect', { x: 0, y: 0, width: 210, height: 132, rx: 16, class: 'pc-black' }),
    svg('rect', { x: 11, y: 11, width: 188, height: 110, rx: 9, class: 'pc-screen' }),
    svg('rect', { x: 62, y: 30, width: 86, height: 66, rx: 20, class: 'pc-black' }),
    svg('rect', { x: 82, y: 46, width: 13, height: 24, rx: 6.5, class: 'pc-eye' }),
    svg('rect', { x: 115, y: 46, width: 13, height: 24, rx: 6.5, class: 'pc-eye' }),
    svg('path', { d: 'M96 80 Q105 86 114 80', class: 'pc-smile' }));
  g.append(
    svg('rect', { x: 95, y: 126, width: 20, height: 30, class: 'pc-black' }),
    svg('path', { d: 'M92 154 H118 L124 392 H86 Z', class: 'pc-black' }),
    svg('path', { d: 'M18 490 V452 Q18 396 105 392 Q192 396 192 452 V490 Z', class: 'pc-black' }),
    svg('path', { d: 'M44 462 H166', class: 'pc-grille' }),
    head);
  return g;
}

function drawBox(svg, o) {
  // The back-office box: a small black slab with the Apertus mark, as on the key card.
  const g = svg('g', { class: 'pc9-box' });
  g.append(
    svg('rect', { x: 0, y: 0, width: o.w, height: o.h, rx: 16, class: 'pc-black pc-edge' }),
    svg('rect', { x: 26, y: 30, width: 22, height: 22, class: 'pc-mark' }),
    svg('text', { x: 60, y: 50, class: 'pc-brand' }, 'Apertus'),
    svg('path', { d: 'M26 76 H' + (o.w - 70), class: 'pc-slit' }),
    svg('circle', { cx: o.w - 34, cy: 76, r: 6, class: 'pc-led' }));
  return g;
}

function buildField(field, ctx) {
  const { h, svg } = ctx.ui;
  const pic = h('div', { class: 'pc9-pic' });
  const art = svg('svg', { class: 'pc9-art', viewBox: '0 0 864 1080', width: 864, height: 1080, 'aria-hidden': 'true' });

  // outside / the hotel wall
  art.append(svg('path', { d: 'M72 ' + G.wallY + ' H792', class: 'pc9-wall' }));

  // the empty Swiss-cloud slot (dashed: nothing is there unless the presenter moves the box out)
  const s = G.slot;
  art.append(svg('rect', { x: s.x, y: s.y, width: s.w, height: s.h, rx: 16, class: 'pc9-slot' }));
  const riseX = 404;                                  // where the robot's link rises through the wall in the cloud state

  // local wiring: robot -> LAN -> box -> down to the bus -> four drops to the hotel's systems
  const bx = G.box;
  const local = svg('g', { class: 'pc9-local' });
  local.append(
    svg('path', { d: 'M' + G.lanX + ' ' + G.lanY + ' H' + bx.x, class: 'pc9-wire' }),
    svg('path', { d: 'M' + (bx.x + bx.w / 2) + ' ' + (bx.y + bx.h) + ' V' + G.busY, class: 'pc9-wire' }),
    svg('path', { d: 'M' + G.chips[0].x + ' ' + G.busY + ' H' + G.chips[G.chips.length - 1].x, class: 'pc9-wire' }));
  G.chips.forEach((c) => local.append(svg('path', { d: 'M' + c.x + ' ' + G.busY + ' V' + (G.busY + 22), class: 'pc9-wire' })));
  art.append(local);

  // cloud wiring (shown only with the Swiss-cloud toggle): the same two links, now through the wall
  const cloud = svg('g', { class: 'pc9-cloudwires' });
  const mid = s.x + s.w / 2;
  cloud.append(
    svg('path', { d: 'M' + G.lanX + ' ' + G.lanY + ' H' + riseX + ' V' + (s.y + s.h / 2) + ' H' + s.x, class: 'pc9-wire' }),
    svg('path', { d: 'M' + mid + ' ' + G.busY + ' V' + (s.y + s.h), class: 'pc9-wire' }),
    svg('path', { d: 'M' + G.chips[0].x + ' ' + G.busY + ' H' + G.chips[G.chips.length - 1].x, class: 'pc9-wire' }),
    svg('circle', { cx: riseX, cy: G.wallY, r: 10, class: 'pc9-cross' }),
    svg('circle', { cx: mid, cy: G.wallY, r: 10, class: 'pc9-cross' }));
  G.chips.forEach((c) => cloud.append(svg('path', { d: 'M' + c.x + ' ' + G.busY + ' V' + (G.busY + 22), class: 'pc9-wire' })));
  art.append(cloud);

  // the robot and the box
  art.append(drawRobot(svg, G.robot.x, G.robot.y, G.robot.k));
  const boxG = svg('g', { class: 'pc9-boxmove', transform: 'translate(' + bx.x + ' ' + bx.y + ')' });
  boxG.append(drawBox(svg, bx));
  art.append(boxG);
  pic.append(art);

  // labels (HTML on top of the drawing, so they wrap and keep the deck's type)
  const L = (cls, style, ...kids) => h('div', { class: 'pc9-l ' + cls, style }, ...kids);
  const lblOut = L('pc9-zone pc9-out soft', { left: '72px', top: (G.wallY - 44) + 'px' }, 'outside');
  const lblIn = L('pc9-zone soft', { left: '72px', top: (G.wallY + 12) + 'px' }, 'in the hotel');
  const slotTxt = L('pc9-slottxt', { left: s.x + 'px', top: s.y + 'px', width: s.w + 'px', height: s.h + 'px' }, 'Swiss provider: not\u00A0used');
  const lan = L('pc9-lan', { left: '226px', top: (G.lanY - 46) + 'px' }, 'hotel LAN');
  const boxLbl = L('pc9-boxlbl', { left: '420px', top: '292px', width: '372px' },
    h('div', { class: 'pc9-boxname', text: 'Apertus v1.5 8B' }),
    h('div', { class: 'pc9-boxsub', text: 'open weights, Apache-2.0' }),
    h('div', { class: 'pc9-boxsub' }, h('span', { class: 'n', text: 'about 42 tokens/s' }), ', measured on our laptop GPU (RX 7700S)'));
  const api = L('pc9-api', { left: (bx.x + bx.w / 2 + 22) + 'px', top: (bx.y + bx.h + 52) + 'px', width: (792 - bx.x - bx.w / 2 - 22) + 'px' },
    'What Helbling', h('br'), 'connects:', h('br'), 'mocked here');
  const robotLbl = L('pc9-robotlbl', { left: '72px', top: Math.round(G.robot.y + 490 * G.robot.k + 14) + 'px', width: '340px' }, 'Screen and speaker: a web page for temi V2, tested in a laptop browser');
  const chips = G.chips.map((c) => L('pc9-chip', { left: (c.x - 72) + 'px', top: (G.busY + 26) + 'px', width: '144px' },
    ctx.ui.picto(c.id, 52), h('span', { text: c.label })));
  // the Swiss-cloud labels (hidden until the toggle)
  const cloudLbl = L('pc9-cloudlbl', { left: '72px', top: '140px', width: (riseX - 72 - 28) + 'px' },
    h('div', { class: 'pc9-boxname', text: 'Swiss provider' }),
    h('div', { class: 'pc9-boxsub' }, 'per use: about CHF\u00A00.001', h('br'), 'per room a month'));
  const leaves = L('pc9-leaves', { left: (riseX + 16) + 'px', top: (G.wallY + 16) + 'px', width: (s.x + s.w / 2 - riseX - 30) + 'px' }, 'then the text leaves the hotel');
  pic.append(lblOut, lblIn, slotTxt, lan, boxLbl, api, robotLbl, ...chips, cloudLbl, leaves);

  // the slot is the Swiss-cloud button (present mode only)
  const slotBtn = h('button', { class: 'pc9-slotbtn', type: 'button', 'aria-pressed': 'false', 'aria-label': 'Swiss cloud instead',
    style: { left: (s.x - 12) + 'px', top: (s.y - 12) + 'px', width: (s.w + 24) + 'px', height: (s.h + 24) + 'px' } });
  pic.append(slotBtn);

  field.append(pic);
  return { pic, art, boxG, slotBtn, slotTxt };
}

// ----------------------------------------------------------------------------------------------- the two paths (work)
const chf = (v) => (v < 0.01 ? (Math.round(v * 1000) / 1000).toFixed(3) : fmt1(v));

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);
  const sec = el.closest('.slide');
  let data = FALLBACK;
  let cloud = false;

  const F = buildField(field, ctx);

  work.append(ctx.ui.headline({ text: 'One box in the back office:\nabout CHF 1.9 per room\na month, estimated.' }));

  // ---- the two paths, side by side: each one estimated number
  const boxBig = h('span', { class: 'n' });
  const boxSub = h('p', { class: 'pc9-p-sub' });
  const useBig = h('span', { class: 'n' });
  const pathBox = h('div', { class: 'pc9-path', dataset: { facts: 'I3 G1' } },
    h('p', { class: 'pc9-p-k', text: 'In the hotel: one box' }),
    h('div', { class: 'pc9-p-big' }, h('span', { class: 'pc9-cur', text: 'CHF ' }), boxBig),
    h('p', { class: 'pc9-p-per', text: 'per room a month · estimate' }),
    boxSub);
  const pathUse = h('div', { class: 'pc9-path', dataset: { facts: 'I4 E14' } },
    h('p', { class: 'pc9-p-k', text: 'A Swiss provider, per use' }),
    h('div', { class: 'pc9-p-big' }, h('span', { class: 'pc9-cur', text: 'CHF ' }), useBig),
    h('p', { class: 'pc9-p-per', text: 'per room a month · estimate' }),
    h('p', { class: 'pc9-p-sub', text: '5 lockouts a week assumed; Apertus 8B at Keera. Then the text leaves the hotel.' }));
  work.append(h('div', { class: 'pc9-paths' }, pathBox, pathUse));

  // ---- Helbling's tolerance: both sentences, with their timestamps; never a ratio (N11)
  work.append(h('figure', { class: 'pc9-quote', dataset: { facts: 'B12' } },
    h('blockquote', null, h('b', { text: 'Helbling: ' }), 'hotels tolerate “two or three euros per room” (41:26). “If it has 20 rooms, you cannot charge more than 200 euros per month” (41:35).'),
    h('figcaption', { text: 'That is for their whole product, not our check alone.' })));
  const small = h('p', { class: 'pc9-small', dataset: { facts: 'I3' } });
  work.append(small);

  ctx.setSource([
    { text: 'our estimate: prices read 4 Dec, box speeds not measured', facts: ['I3', 'I4', 'N11'] },
    { text: 'Helbling workshop', facts: ['B12'] },
    { text: '42 tokens/s: laptop GPU, median of 52 calls', facts: ['G1'] },
  ]);

  function render() {
    const mac = data.boxes.find((b) => b.id === 'mac') || data.boxes[0];
    const rtx = data.boxes.find((b) => b.id === 'rtx') || data.boxes[1];
    boxBig.textContent = fmt1(rtx.perMonth / 20);
    boxSub.textContent = '20 rooms; hardware and power over 3 years; a mini PC in our laptop’s speed class.';
    useBig.textContent = chf(data.cloudUse.perRoom20);
    small.textContent = 'A Mac mini: about CHF ' + fmt1(mac.perMonth / 20) + ', at half the speed or less. Smaller hotels pay more per room: at 10 rooms, about CHF ' + fmt1(rtx.perMonth / 10) + '.';
    sec.classList.toggle('pc9-is-cloud', cloud);
    F.slotBtn.setAttribute('aria-pressed', cloud ? 'true' : 'false');
    F.slotTxt.textContent = cloud ? '' : 'Swiss provider: not\u00A0used';
  }
  function setCloud(on) { cloud = on == null ? !cloud : !!on; render(); }
  render();

  // the bundled copy of COST (the constants above hold the same values)
  const loaded = ctx.fetchJSON('assets/privacy-cost/cost_per_room.json', 3000).then((c) => { data = fromCost(c); render(); }).catch(() => {});
  ctx.wait(loaded);

  if (print) return;
  // Builds (live deck, Sat night): the box and its headline first; 1 the in-hotel path, 2 the Swiss provider, 3 Helbling.
  ctx.steps(ctx.reveal([pathBox, pathUse, [work.querySelector('.pc9-quote'), small]], { initial: 0 }));
  F.slotBtn.dataset.tap = '';
  ctx.listen(F.slotBtn, 'click', () => setCloud());
  sec._pc9 = { setCloud, get cloud() { return cloud; } };
}

export function onKey(e, ctx) {
  const api = ctx && ctx.section && ctx.section._pc9;
  if (!api) return false;
  const k = e.key;
  if (k === 'c' || k === 'C') { api.setCloud(); return true; }
  return false;
}
