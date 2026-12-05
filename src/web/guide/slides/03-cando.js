// Guided slide 3 · what I can do: the lost-key check by tap or voice in four languages, check-in, questions about the
// hotel, the call to the night manager, the morning report. Each capability can be tapped: the robot screen beside it
// shows the real screen (screenshots of today's kiosk build, Sat 5 Dec 09:40 to 09:43, German: assets/screens/, with
// manifest.json; every mark below is a box measured there) and Hemy says what it does.
// The hand-over to the live demo reuses the stage deck's slide 3 mechanics: H = the live robot screen (the kiosk at /,
// with the backend), V = the newest recorded run (../stage/assets/demo-run/run.webm, copied there by
// pitch/tools/sync_stage_run.sh), else the recorded screens. Escape comes back. In the tour a button plays V.
// The live demo view (present mode): the stage deck's own slide 3 (../../stage/slides/03-live.js, unchanged) mounted
// over the whole canvas, with its meter that follows the robot through the backend's event stream, its recorded
// session without a backend, and its keys (H robot screen, A audience view, V recorded run, P recorded session, S seal,
// C clear). It opens by itself at the last step (D opens it any time); Next then drives it exactly as on the stage
// deck, and moves on to slide 4 when it is done; Escape returns to this slide. Hemy steps aside while it shows.

import * as Live from '../../stage/slides/03-live.js';

export const key = 'cando';
export const title = 'What I can do at night, and by day.';
export const corner = '01:08';
export const palette = 'night';
export const seconds = [60, 75];
export const facts = ['B3', 'B9', 'G1'];
export const css = true;
export const split = 980;
export const keys = 'D = the live demo view (the stage deck\'s meter; then its keys H, A, V, P, S, C) · H = the robot screen · V = the recorded run · Escape = back · tap a capability';
export const notes = `- Hemy lists what it does; at the last step hand over to the robot: "Let's see it on the robot."
- At the last press the live demo view opens by itself: the stage deck's slide 3 (the meter follows the robot; without the backend Next plays the recorded session). Its keys work as on the stage deck. Next after the demo goes on to slide 4; Escape comes back here. D opens it again.
- H shows the live kiosk inside the frame (needs the backend). V plays the newest recorded run (labelled). Escape returns.
- Voice: say "she answers by voice" only if the voice path passed this morning's test. A spoken answer is turned into text in the hotel, Apertus maps it to an option, and the guest confirms it: it counts exactly as a tap.
- Four languages on the screen: German, French, Italian, English. Never "works in nine languages" (EVAL must-not 11).`;

export const hemy = { x: 1680, y: 846, size: 200 };
export const bubble = { x: 1052, b: 1040, w: 600, tail: 'right', ty: 40 };
// the tour's long lines: from the field's edge to Hemy, so that the longest stays at five lines (under the list) and no
// last line holds one word
export const tourBubble = { x: 980, w: 672 };

const SHOT = 'assets/screens/';   // Sat 5 Dec 09:40 to 09:43, today's build (assets/screens/manifest.json)
const REPORT_CAP = 'Not the robot: the page the staff read at 07:00.';
const SOURCE = ['Robot screen: our app in a laptop browser, shaped like temi’s screen; no card writer or robot connected'];
const CAPS = [
  { id: 'lost', picto: 'p-key', t: 'Lost key', s: 'tap it or say it; German, French, Italian, English', img: 'kiosk-home.png', ring: [44, 17.92, 25.5, 24.16],   // manifest: tile_lost_key
    say: 'Tap "Lost key" or just say "I lost my key". Then I ask a few questions about the stay, one at a time.' },
  { id: 'voice', picto: 'p-ask', t: 'Answers by voice', s: 'I show what I understood; she confirms', img: 'kiosk-q1-confirm.png', ring: [41.81, 3.58, 42.63, 18.67],   // manifest: confirmation_line [44, 6.4, 52, 13.44] is the headline's block box (no padding, it runs to 96%); its text spans px 848..1576 x 87..223, and the mark stands about 1% of the picture's width and 1.5% of its height further out than the measured 7 px (5 Dec check), so it does not read as a text highlight
    say: 'She may say her answer. Speech becomes text inside the hotel, I show what I understood, and she confirms with a tap.' },
  { id: 'checkin', picto: 'p-suitcase', t: 'Check-in', s: 'by day, when the desk is busy', img: 'kiosk-home.png', ring: [70.5, 17.92, 25.5, 24.16],   // manifest: tile_checkin
    say: 'By day I check guests in. Everything I learn during the stay is what I can ask about at night.' },
  { id: 'ask', picto: 'p-wifi', t: 'Questions about the hotel', s: 'Wi-Fi, breakfast, the city', img: 'kiosk-home.png', ring: [44, 43.68, 25.5, 24.16],   // manifest: tile_ask_hemy
    say: 'Guests ask me about the Wi-Fi, breakfast or the city. Apertus answers from the hotel\'s own information.' },
  { id: 'manager', picto: 'p-phone', t: 'The night manager', s: 'one tap away, on every question', img: 'kiosk-q1.png', ring: [63.1, 82.56, 31.17, 11.04],   // manifest: button_night_manager
    say: 'A person is always one tap away. When I cannot say yes, I alert the night manager, who can release a key from a phone.' },
  { id: 'report', picto: 'p-calendar', t: 'The morning report', s: 'one page for the staff at 07:00', img: null,
    say: 'At 07:00 the staff read one page: who got a key, who shows ID at breakfast, who was handed over. Never anyone\'s answers.' },
];

export const guide = [
  { state: 'talk', at: '.g3-cap[data-id="lost"]', ring: { pad: 2 }, line: 'At night I help locked-out guests. Tap it or say it.',
    tour: 'At night my main job is the lost key. A guest taps "Lost key", or simply says "I lost my key", in German, French, Italian or English. Tap any line on the right to see the real screen.',
    say: 'At night, the lost key: tap it or say it, in four languages.' },
  { state: 'listen', at: '.g3-cap[data-id="voice"]', line: 'She may answer by voice. I show what I understood.',
    tour: 'She can answer by tapping or by speaking. Her speech becomes text inside the hotel; I show what I understood, and she confirms with a tap. It then counts exactly like a tap.',
    say: 'She can answer by voice; Hemy shows what it understood, and she confirms.' },
  { state: 'idle', play: 'greet', at: '.g3-cap[data-id="checkin"], .g3-cap[data-id="ask"]', line: 'By day I check guests in and answer questions.',
    tour: 'By day I do the ordinary desk work: check-in when the desk is busy, and questions about the Wi-Fi, breakfast or the city. The more I help during the stay, the more I can ask about at night.',
    say: 'By day: check-in and questions. The more Hemy helps by day, the more it can ask at night.' },
  { state: 'reassure', at: '.g3-cap[data-id="manager"]', line: 'When I cannot say yes, I call the night manager.',
    tour: 'I never say no by myself. When the answers are not enough, I alert the night manager, who can come down or release a key until 07:00 from a phone. The guest is asked to wait, and sees the reception number.',
    say: 'Hemy never says no: it alerts the night manager, who can release a key until 07:00 by phone.' },
  { state: 'work', at: '.g3-cap[data-id="report"]', line: 'At 07:00 the staff read one page from me.',
    tour: 'In the morning the staff read one page: who got a key, who must show an ID at breakfast, who was handed over. It never holds anyone\'s answers.',
    say: 'At 7, the staff read one page. Never anyone\'s answers.' },
  { state: 'listen', play: 'point', at: '.g3-frame', line: 'Now let me show you, on the real robot.',
    tour: 'Now see it for yourself. Press "Play the recorded run" under the screen: a teammate plays Lena on the robot\'s screen, says "I lost my key" and answers.',
    print: 'Live on the robot: she says "I lost my key", answers by tap or voice, and gets a key or a person.',
    say: 'Let\'s see it live on the robot. [H for the live robot screen, V for the recorded run]', keys: 'H live · V recorded' },
];

let R = null;

// the marks on the robot screen: one per box ([x, y, w, h] in % of the picture), made as many as needed
function setMarks(boxes) {
  while (R.marks.length < boxes.length) {
    const m = R.mk();
    R.screen.insertBefore(m, R.report);
    R.marks.push(m);
  }
  R.marks.forEach((m, i) => {
    const b = boxes[i];
    m.hidden = !b;
    if (b) Object.assign(m.style, { left: b[0] + '%', top: b[1] + '%', width: b[2] + '%', height: b[3] + '%' });
  });
}

// show one or more capabilities at once: their rows lit, the last one's picture, and a mark on each of them that the
// picture shows (a step that names two things marks both, e.g. check-in and questions on the home screen)
function showCaps(ctx, ids, speak) {
  if (!R) return;
  const list = ids.map((id) => CAPS.find((x) => x.id === id)).filter(Boolean);
  const c = list[list.length - 1];
  if (!c) return;
  R.caps.forEach((e) => e.classList.toggle('is-on', ids.indexOf(e.dataset.id) >= 0));
  if (c.img) {
    R.img.src = SHOT + c.img; R.img.hidden = false; R.report.hidden = true;
    const boxes = [];   // a capability's ring is one box, or a list of boxes
    list.forEach((x) => { if (x.img === c.img && Array.isArray(x.ring)) (Array.isArray(x.ring[0]) ? x.ring : [x.ring]).forEach((b) => boxes.push(b)); });
    setMarks(boxes);
  } else { R.img.hidden = true; setMarks([]); R.report.hidden = false; }
  // the caption names what the frame shows: the robot screen, or the staff's morning page (not the robot)
  if (!R.over) R.cap.textContent = c.img ? R.capText : REPORT_CAP;
  if (speak) ctx.say(c.say, { play: 'nod' });
}

function closeOver() {
  if (!R || !R.over) return;
  R.over.remove(); R.over = null;
  R.screen.hidden = false;
}
function openOver(ctx, mode) {
  const { h } = ctx.ui;
  closeOver();
  R.screen.hidden = true;
  let node;
  if (mode === 'live') {
    node = h('iframe', { class: 'g3-live', src: '/', title: 'The robot screen (kiosk), live', allow: 'microphone' });
    R.cap.textContent = 'The robot screen, live, at ' + location.host + '. Escape goes back.';
  } else {
    node = h('video', { class: 'g3-video', src: ctx.url('../stage/assets/demo-run/run.webm'), playsinline: true, preload: 'auto', controls: true });
    node.addEventListener('error', () => { R.cap.textContent = 'The recorded run is not on this machine (pitch/tools/sync_stage_run.sh copies it). Escape goes back.'; });
    R.cap.textContent = 'Recorded run on the robot screen\'s page, Sat 02:54, server in replay mode. A teammate plays Lena. Escape goes back.';
    node.play().catch(() => {});
  }
  R.over = h('div', { class: 'g3-over', 'data-noswipe': '' }, node);
  R.frame.append(R.over);
}

// ---- the live demo view: the stage's slide 3, mounted once per visit over the canvas
let L = null;   // { wrap, ctx, stepper, open }
function liveCtx(ctx) {
  const map = (p) => (typeof p === 'string' && /^(assets|data)\//.test(p) ? '../stage/' + p : p);
  const l = Object.create(ctx);
  l.url = (p) => ctx.url(map(p));
  l.fetchJSON = (p, ms) => ctx.fetchJSON(map(p), ms);
  l.steps = (c) => { if (L) L.stepper = c; return c; };
  l.wait = () => {};
  l.direction = 1;
  l.auto = false;
  // the live view's own source line (its marks), kept and shown only while the view is open; this slide's line returns
  l.setSource = (items, o) => { if (!L) return; L.src = [items, o]; if (L.open) liveSource(ctx); };
  return l;
}
function liveSource(ctx) {
  if (L && L.src) ctx.setSource(L.src[0], L.src[1]); else ctx.setSource(null);
}
function openLive(ctx) {
  if (!R || ctx.mode === 'print') return false;
  if (!L) {
    const wrap = ctx.ui.h('div', { class: 'g3-livewrap', 'data-noswipe': '', dataset: { slide: '03-live' } });
    R.el.append(wrap);
    L = { wrap, ctx: liveCtx(ctx), stepper: null, open: false };
    if (!document.querySelector('link[data-g3-live]')) {
      const ln = document.createElement('link');
      ln.rel = 'stylesheet'; ln.href = ctx.url('../stage/slides/03-live.css'); ln.dataset.g3Live = '1';
      document.head.append(ln);
    }
    try { Live.mount(wrap, L.ctx); } catch (e) { console.error(e); wrap.remove(); L = null; openOver(ctx, 'run'); return true; }
  }
  L.wrap.hidden = false; L.open = true;
  if (ctx.section) ctx.section.classList.add('g3-is-live');
  liveSource(ctx);
  ctx.guideAway(true);
  ctx.presenter('Live demo view (the stage deck\'s slide 3). Next drives it; Escape returns to Hemy\'s slide.');
  return true;
}
function closeLive(ctx) {
  if (!L || !L.open) return false;
  L.wrap.hidden = true; L.open = false;
  if (ctx.section) ctx.section.classList.remove('g3-is-live');
  ctx.setSource(SOURCE);
  ctx.guideAway(false);
  ctx.presenter('');
  // the step's ring was measured while the demo view lay over the slide (its texts counted as neighbours, so the ring
  // went inside the frame): measure it again now that the slide shows (guide.js redraws its rings on resize)
  requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  return true;
}
export function guideNext(ctx) {
  if (!L || !L.open) return false;
  if (L.stepper && typeof L.stepper.next === 'function' && L.stepper.next() === true) return true;
  return false;   // the demo is done: the deck goes on to slide 4
}
export function guidePrev(ctx) {
  if (!L || !L.open) return false;
  if (L.stepper && typeof L.stepper.prev === 'function' && L.stepper.prev() === true) return true;
  return closeLive(ctx);
}

export function onKey(e, ctx) {
  const k = e.key;
  if (L && L.open) {
    if (Live.onKey(e, L.ctx)) return true;
    if (k === 'Escape' || k === 'd' || k === 'D') return closeLive(ctx);
    return false;
  }
  if ((k === 'd' || k === 'D') && !ctx.tour) return openLive(ctx);
  if (k === 'h' || k === 'H') { openOver(ctx, ctx.live ? 'live' : 'run'); return true; }
  if (k === 'v' || k === 'V') { openOver(ctx, 'run'); return true; }
  if (k === 'Escape' && R && R.over) { closeOver(); R.cap.textContent = R.report.hidden ? R.capText : REPORT_CAP; return true; }
  return false;
}

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const { field, work } = ctx.ui.split(el);
  const img = h('img', { class: 'g3-img', alt: 'The robot screen', src: SHOT + 'kiosk-home.png' });
  const report = h('div', { class: 'g3-report', hidden: true },
    h('p', { class: 'g3-rep-h', text: 'Night of 4 to 5 December · one entry per try' }),
    h('p', { text: '01:12 · lost key · key until checkout' }),
    h('p', { text: '02:40 · lost key · key until 07:00 · ID at breakfast' }),
    h('p', { text: '03:05 · lost key · handed to the night manager' }),
    h('p', { class: 'g3-rep-f', text: 'Example, written by us. No answers in this report.' }));
  const screen = h('div', { class: 'g3-screen' }, img, report);
  const frame = h('div', { class: 'g3-frame' }, screen);
  const capText = 'The robot screen (temi), in German. Taken today, 09:40–09:43.';   // one line; 16:10 is in the source line
  const cap = h('p', { class: 'g3-capt', text: capText });
  const runBtn = ctx.tour && ctx.mode !== 'print' ? h('button', { class: 'g3-run', type: 'button', text: 'Play the recorded run', onclick: (e) => { e.stopPropagation(); openOver(ctx, 'run'); } }) : null;
  field.append(h('div', { class: 'g3-fieldbox' }, frame, cap, runBtn));
  work.append(ctx.ui.headline({ text: 'What I can do.' }));
  const list = h('ul', { class: 'g3-caps' });
  const caps = CAPS.map((c) => {
    const li = h('li', { class: 'g3-cap gd-rv', 'data-tap': '', role: 'button', tabindex: '0', dataset: { id: c.id },
      onclick: (e) => { e.stopPropagation(); showCaps(ctx, [c.id], true); } },
    ctx.ui.picto(c.picto, 52), h('span', { class: 'g3-cap-tx' }, h('b', { text: c.t }), h('span', { text: c.s })));
    list.append(li);
    return li;
  });
  work.append(list);
  ctx.setSource(SOURCE);
  R = { el, caps, img, report, screen, frame, cap, capText, over: null, marks: [], mk: () => h('i', { class: 'g3-ring' }) };
  showCaps(ctx, ['lost'], false);
}

const STEP_CAPS = [['lost'], ['lost', 'voice'], ['lost', 'voice', 'checkin', 'ask'], ['lost', 'voice', 'checkin', 'ask', 'manager'], ['lost', 'voice', 'checkin', 'ask', 'manager', 'report']];
// what each step is about: its rows are lit and marked on the robot screen (the last step: the lost key, live)
const STEP_FOCUS = [['lost'], ['voice'], ['checkin', 'ask'], ['manager'], ['report'], ['lost']];
export function step(k, ctx) {
  if (!R) return;
  const on = STEP_CAPS[Math.min(k, STEP_CAPS.length - 1)];
  R.caps.forEach((e) => e.classList.toggle('is-shown', on.indexOf(e.dataset.id) >= 0 || ctx.mode === 'print'));
  showCaps(ctx, STEP_FOCUS[Math.min(k, STEP_FOCUS.length - 1)], false);
  if (k < 5) closeOver();
  if (k < 5) closeLive(ctx);
  if (k === 5 && ctx.mode !== 'print' && !ctx.tour && R && !R.backDone) {
    R.backDone = true;
    if (ctx.direction < 0) return;   // entered backwards: the slide's end, the demo stays closed (D opens it)
    ctx.after(ctx.motion ? 1600 : 200, () => { if (R) openLive(ctx); });
  }
}

export function unmount() { L = null; R = null; }
