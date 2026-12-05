// Layout check of the robot page on every screen size (R12, R15; 5 Dec, after the public test).
// For every screen and state of the page (mock data), in each language and window size, it measures the boxes of what
// is visible and reports, one line per defect:
//   overlap     two visible things lie over each other and neither holds the other (buttons, tiles, text, the
//               microphone row, Hemy)
//   text-out    text runs out of its own box (wider or taller than the element that holds it)
//   cut-off     an ancestor that does not scroll cuts a visible thing off
//   outside     a thing lies outside the window and no scrolling brings it in
//   small-tap   on a phone (a side under 500 px or a width under 600 px) a button smaller than 44 px
//   field-overflow  the red field (which holds Hemy, who does not scroll) is taller than the window
// It runs the whole matrix twice: with motion and with reduced motion emulated. On the sleeping screen it also plays a
// tab in the background (the document's animations stand still for 10 s while its timers run on, then go on): the
// greeting must still be one line (T11: four greetings over each other after the tab came back). Exit code 1 on any defect.
//
// Run (a server must serve the page with the test switches on, e.g. a scratch server; docs/RUNBOOK.md):
//   BASE=http://127.0.0.1:8104/ node src/web/kiosk/test/overlap.mjs
// Options (environment):
//   VPS=360x640,...     window sizes (default: the eight below)       LANGS=en,de   (default en,de,fr,it)
//   SCREENS=home,lk-q2  screens (default: all, list below)            MOTION=normal,reduce (default both)
//   STALL=0             skip the background-tab check                  CONC=4  pages at a time
//   SHOTS=/dir          also save a picture of every state there       NIGHT=1 night look (time=night) instead of day
//   OVERRIDE=kiosk.css=/path/a.css,kiosk.js=/path/b.js   serve these files instead of the server's (before/after pictures)
//   ASKVIEW=0           skip the new Ask view's module test page (ask-dev.html: askview, askview-answer, askview-checkin)
//   ALLOW=0             also print the defects the allow list below keeps quiet
// Screens: the mock jumps of mock.js (&screen=NAME), questions built here with 2 to 6 options and long labels, the voice
// states (heard, not heard, voice down; the room heard and not heard), the open question, and the Ask module page.
// A scroller is fine: what lies below the fold of a column that scrolls counts as reachable, not as cut off.
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(process.env.PLAYWRIGHT_DIR || '/home/user/.local/share/mise/installs/playwright/1.65.1/node_modules/');
const { chromium } = require('playwright');

const BASE = (process.env.BASE || 'http://127.0.0.1:8104/').replace(/\/?$/, '/');
const VPS = (process.env.VPS || '360x640,390x844,412x915,844x390,800x1280,1366x768,1280x800,1920x1200').split(',').map((s) => s.split('x').map(Number));
const LANGS = (process.env.LANGS || 'en,de,fr,it').split(',');
const MOTION = (process.env.MOTION || 'normal,reduce').split(',');
const CONC = Math.max(1, Number(process.env.CONC) || 4);
const SHOTS = process.env.SHOTS ? process.env.SHOTS.replace(/\/?$/, '/') : '';
const TIME = process.env.NIGHT ? 'night' : 'day';
const STALL = process.env.STALL !== '0';
const OVERRIDE = (process.env.OVERRIDE || '').split(',').filter(Boolean).map((kv) => kv.split('='));
if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });

// ------------------------------------------------------------------------------------------------ test data
const DK = ['I don’t know', 'Ich weiss es nicht', 'Je ne sais pas', 'Non lo so'];
const LI = { en: 0, de: 1, fr: 2, it: 3 };
// long option texts: the longest a question of the porter writes (questions.py labels plus the night pass's own)
const LONG_OPTS = [
  ['A glass of red wine from the Ticino', 'Ein Glas Rotwein aus dem Tessin', 'Un verre de vin rouge du Tessin', 'Un bicchiere di vino rosso del Ticino'],
  ['Hot chocolate with whipped cream', 'Heisse Schokolade mit Schlagrahm', 'Chocolat chaud avec crème fouettée', 'Cioccolata calda con panna montata'],
  ['Sparkling mineral water (Valser)', 'Mineralwasser mit Kohlensäure (Valser)', 'Eau minérale gazeuse (Valser)', 'Acqua minerale frizzante (Valser)'],
  ['Late check-out until 13:00', 'Späteres Auschecken bis 13:00', 'Départ tardif jusqu’à 13:00', 'Check-out posticipato fino alle 13:00'],
  ['Monday, 7 December, before 15:00', 'Montag, 7. Dezember, vor 15:00', 'Lundi 7 décembre, avant 15:00', 'Lunedì 7 dicembre, prima delle 15:00'],
];
const LONG_Q = ['When you checked in yesterday evening, which of these did you ask our reception to bring to your room?',
  'Als Sie gestern Abend eingecheckt haben: Worum haben Sie unsere Rezeption für Ihr Zimmer gebeten?',
  'Lors de votre arrivée hier soir, qu’avez-vous demandé à notre réception d’apporter dans votre chambre ?',
  'Quando ha fatto il check-in ieri sera, che cosa ha chiesto alla nostra reception di portarLe in camera?'];
const SHORT_Q = ['Which of these did you take from the minibar?', 'Was davon haben Sie aus der Minibar genommen?', 'Qu’avez-vous pris dans le minibar ?', 'Che cosa ha preso dal minibar?'];
const SHORT_OPTS = [['Toblerone'], ['Rivella'], ['Beer', 'Bier', 'Bière', 'Birra'], ['Mineral water', 'Mineralwasser', 'Eau minérale', 'Acqua minerale'], ['Salted peanuts', 'Gesalzene Erdnüsse', 'Cacahuètes salées', 'Arachidi salate']];
const OPEN_Q = ['One last question: what did you have at our bar this evening? Say it in your own words.', 'Eine letzte Frage: Was hatten Sie heute Abend an unserer Bar? Sagen Sie es mit Ihren eigenen Worten.',
  'Une dernière question : qu’avez-vous pris à notre bar ce soir ? Dites-le avec vos propres mots.', 'Un’ultima domanda: che cosa ha preso al nostro bar stasera? Lo dica con parole Sue.'];
const pick = (row, lang) => row[LI[lang]] || row[0];

// a question with n options (the last one "I don't know"), long or short texts
function question(n, long, lang) {
  const src = long ? LONG_OPTS : SHORT_OPTS;
  const options = [];
  for (let i = 0; i < n - 1; i++) options.push({ id: 'abcdef'[i], label: pick(src[i % src.length], lang) });
  options.push({ id: 'x', label: DK[LI[lang]] });
  return { qid: 'qT' + n + (long ? 'L' : ''), n: 2, max: 6, family: long ? 'requests' : 'minibar', text: pick(long ? LONG_Q : SHORT_Q, lang), options };
}
async function showQuestion(page, n, long, lang) {
  await page.evaluate((q) => {
    const H = window.__hemy;
    H.st.lk = { room: '215', sid: 'sOverlap', greeting: '', max: 6, n: 1 };
    return H.show('lk-question', { q });
  }, question(n, long, lang));
}
async function clickMic(page, sel, ms) {
  await page.locator(sel).first().click({ timeout: 4000 });
  await page.waitForTimeout(ms);
}

// name -> { s: mock screen, q: extra query, act(page, lang), wait: ms after the jump (motion), waitR: (reduced) }
const SCREEN_DEFS = {
  attract: { s: 'attract' },
  home: { s: 'home' },
  'home-novoice': { s: 'home', q: { novoice: '1' } },
  // R8: Hemy's voice on (the health says speak "on"): the speaker button beside the microphone
  'home-speak': { s: 'home', q: { speak: '1' }, wait: 2600, waitR: 1800 },
  'lk-room': { s: 'lk-room' },
  'lk-room-heard': { s: 'lk-room', q: { mockvoice: '214' }, act: (p) => clickMic(p, '.work .vx-row .mic', 2300) },
  'lk-room-failed': { s: 'lk-room', q: { mockvoice: 'silence' }, act: (p) => clickMic(p, '.work .vx-row .mic', 2300) },
  'lk-wait': { s: 'home', act: (p) => p.evaluate(() => { const H = window.__hemy; H.st.lk = { room: '215', sid: null, n: 0, max: 6, busy: true }; return H.show('lk-question', {}); }) },
  'lk-q1': { s: 'lk-q1' },
  'lk-q2': { s: 'home', act: (p, l) => showQuestion(p, 2, false, l) },
  'lk-q3-long': { s: 'home', act: (p, l) => showQuestion(p, 3, true, l) },
  'lk-q4-long': { s: 'home', act: (p, l) => showQuestion(p, 4, true, l) },
  'lk-q5-long': { s: 'home', act: (p, l) => showQuestion(p, 5, true, l) },
  'lk-q6': { s: 'home', act: (p, l) => showQuestion(p, 6, false, l) },
  'lk-q6-long': { s: 'home', act: (p, l) => showQuestion(p, 6, true, l) },
  'lk-retry': { s: 'lk-retry' },
  'lk-type': { s: 'lk-type' },
  'lk-say': { s: 'lk-say' },
  'lk-confirm': { s: 'lk-confirm' },
  'lk-heard': { s: 'lk-q1', q: { mockvoice: 'Toblerone' }, act: (p) => clickMic(p, '.qblock .mic', 2300) },
  'lk-heard-none': { s: 'lk-q1', q: { mockvoice: 'something else' }, act: (p) => clickMic(p, '.qblock .mic', 2300) },
  'lk-voice-down': { s: 'lk-q1', q: { mockvoice: 'offline' }, act: (p) => clickMic(p, '.qblock .mic', 2300) },
  'lk-open': { s: 'home', q: { open: '1' }, act: (p, l) => p.evaluate((text) => {
    const H = window.__hemy;
    H.st.lk = { room: '215', sid: 'sX', n: 6, max: 6, done: true };
    return H.show('lk-open', { o: { oid: 'o1', kind: 'bar', text, max_chars: 300, wait_s: 30 }, res: { done: true, outcome: 'LIMITED', title: 'x', message: 'x', key: { valid_until: '2026-12-05T07:00:00+01:00' } } });
  }, pick(OPEN_Q, l)) },
  'lk-full': { s: 'lk-full', wait: 4800, waitR: 1200 },
  'lk-limited': { s: 'lk-limited', wait: 4800, waitR: 1200 },
  'lk-human': { s: 'lk-human' },
  'desk-help': { s: 'desk-help' },
  'lk-call': { s: 'lk-call' },
  'lk-call-seen': { s: 'lk-call-seen', wait: 3000, waitR: 3000 },
  'lk-call-coming': { s: 'lk-call-coming', wait: 3400, waitR: 3400 },
  'lk-call-fallback': { s: 'lk-call-fallback', wait: 6800, waitR: 6800 },
  'lk-call-key': { s: 'lk-call-key', wait: 6400, waitR: 6000 },
  'ci-find': { s: 'ci-find' },
  'ci-find-results': { s: 'ci-find-results' },
  'ci-find-none': { s: 'ci-find-none' },
  'ci-walkin': { s: 'ci-walkin' },
  'ci-doc': { s: 'ci-doc' },
  'ci-doc-read': { s: 'ci-doc-read' },
  'ci-form': { s: 'ci-form' },
  'ci-notice': { s: 'ci-notice' },
  'ci-privacy': { s: 'ci-privacy', wait: 3400, waitR: 2400 },
  'ci-key': { s: 'ci-key', wait: 4800, waitR: 1200 },
  ask: { s: 'ask' },
  // addendum B2/B3: the two ways with their buttons in Ask (the mock's offer), and the two-ways line inside the check
  'ask-two-ways': { s: 'home', act: async (p) => { await p.evaluate(() => { const H = window.__hemy; H.st.ask = { context: 'lobby', room: null, preset: 'I lost my key, is there another way?' }; return H.show('ask'); }); await p.waitForTimeout(2600); } },
  'lk-two-ways': { s: 'lk-say', act: async (p) => { await p.waitForTimeout(600); await p.locator('.sheet .input').fill('I don\'t want to answer'); await p.locator('.sheet .btn.primary').first().click(); await p.waitForTimeout(1500); } },
  'ask-answer': { s: 'ask-answer', wait: 2600 },
  'ask-action': { s: 'ask-action', wait: 2600 },
  book: { s: 'book' },
  'book-time': { s: 'book-time' },
  'book-room': { s: 'book-room' },
  'book-done': { s: 'book-done', wait: 4600, waitR: 1200 },
  checkout: { s: 'checkout', wait: 2800 },
  breakfast: { s: 'breakfast' },
  // the new Ask view (ask.js, ask.css) on its own module test page, until kiosk.js mounts it (then 'ask' covers it)
  'askview': { url: 'static/kiosk/ask-dev.html', q: {} },
  'askview-answer': { url: 'static/kiosk/ask-dev.html', q: { first: 'When and where is breakfast? And is there a lift to the second floor?' }, wait: 3000, waitR: 2500 },
  'askview-checkin': { url: 'static/kiosk/ask-dev.html', q: { ctx: 'checkin', room: '204', first: 'Can I order a taxi to the airport for tomorrow at 06:15?' }, wait: 3000, waitR: 2500 },
};
const DEFAULT_SCREENS = Object.keys(SCREEN_DEFS).filter((s) => !SCREEN_DEFS[s].url || process.env.ASKVIEW !== '0');
const SCREENS = (process.env.SCREENS || DEFAULT_SCREENS.join(',')).split(',').filter((s) => SCREEN_DEFS[s]);

// ------------------------------------------------------------------------------------------------ the measurement (in the page)
function measure(opts) {
  const W = innerWidth, H = innerHeight;
  const phone = W < 600 || H < 500;
  const out = [];
  const stage = document.getElementById('stage');
  const act = stage && stage.lastElementChild;
  if (!act) return ['no screen'];
  const label = (el) => {
    const cls = String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '').trim().split(/\s+/).filter(Boolean).slice(0, 3).join('.');
    const txt = (el.textContent || el.value || el.placeholder || '').replace(/\s+/g, ' ').trim().slice(0, 26);
    return `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${cls ? '.' + cls : ''}${txt ? ' "' + txt + '"' : ''}`;
  };
  const csOf = new Map();
  const cs = (el) => { let c = csOf.get(el); if (!c) { c = getComputedStyle(el); csOf.set(el, c); } return c; };
  // seen at all: no display none or visibility hidden, opacity of the element and every ancestor above 5%
  const visible = (el) => {
    if (cs(el).visibility !== 'visible') return false;
    let op = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const c = cs(e);
      if (c.display === 'none') return false;
      op *= parseFloat(c.opacity);
      if (op < 0.05) return false;
    }
    return true;
  };
  const scrolls = (e) => {
    const c = cs(e);
    const y = (c.overflowY === 'auto' || c.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 1;
    const x = (c.overflowX === 'auto' || c.overflowX === 'scroll') && e.scrollWidth > e.clientWidth + 1;
    return { x, y };
  };
  // the clip of the ancestors that do not scroll (overflow hidden or clip), and the nearest scrolling ancestor
  const clipOf = (el) => {
    let r = { left: -1e6, top: -1e6, right: 1e6, bottom: 1e6 };
    let by = null;
    let scroller = null;
    let seen = null;   // the part of the clip that is on view now (a scroller shows only its own box)
    const own = el.getBoundingClientRect();
    for (let e = el.parentElement; e && e !== document.documentElement && e !== document.body; e = e.parentElement) {
      const c = cs(e);
      if (c.overflowX === 'visible' && c.overflowY === 'visible') continue;
      const s = scrolls(e);
      if (s.x || s.y) {   // what lies inside a scroller can be scrolled to: the clips beyond hold the scroller
        scroller = e;
        const b = e.getBoundingClientRect();
        seen = { left: Math.max(r.left, b.left), top: Math.max(r.top, b.top), right: Math.min(r.right, b.right), bottom: Math.min(r.bottom, b.bottom) };
        break;
      }
      if (c.overflowY === 'auto' || c.overflowY === 'scroll') continue;   // could scroll, does not need to: not a clip
      const b = e.getBoundingClientRect();
      r = { left: Math.max(r.left, b.left), top: Math.max(r.top, b.top), right: Math.min(r.right, b.right), bottom: Math.min(r.bottom, b.bottom) };
      if (!by && (own.left < b.left - 2 || own.top < b.top - 2 || own.right > b.right + 2 || own.bottom > b.bottom + 2)) by = e;   // the first that cuts it
    }
    return { r, by, scroller, seen: seen || r };
  };
  const isect = (a, b) => ({ left: Math.max(a.left, b.left), top: Math.max(a.top, b.top), right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom) });
  const area = (a) => Math.max(0, a.right - a.left) * Math.max(0, a.bottom - a.top);
  // the sheets that cover the work column or the screen on purpose: what lies under them is not seen
  const covers = Array.from(act.querySelectorAll('.sheet, .pv-sheet')).filter(visible).map((s) => ({ el: s, r: s.getBoundingClientRect() }));
  const covered = (el, r) => covers.some((c) => !c.el.contains(el) && !el.contains(c.el)
    && r.left >= c.r.left - 1 && r.right <= c.r.right + 1 && r.top >= c.r.top - 1 && r.bottom <= c.r.bottom + 1);

  const SEL = 'button, input, textarea, h1, h2, h3, p, dt, dd, li, .t-xl, .mark, .card, .doc, .dots, .ticks, .stop, .tile-title, .tile-detail, .mic-label, .vx-hint, .room-big, .phone-num, .beacon, '
    + '.card-label, .card-num, .card-sub, .card-name, .card-dates, .card-foot .v, [data-overlap-check]';
  const atoms = [];
  for (const el of act.querySelectorAll(SEL)) {
    if (el.closest('svg')) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || !visible(el)) continue;
    if (covered(el, r)) continue;
    const clip = clipOf(el);
    const vr = isect(r, clip.seen);
    if (area(isect(r, clip.r)) < 1) continue;   // fully clipped (a closed panel): not seen
    atoms.push({ el, r, vr, clip });
  }
  // Hemy: the drawing's box, a little inside the element's box (the drawing has clear margins)
  const hemy = document.getElementById('hemy');
  if (hemy && visible(hemy)) {
    const hr = hemy.getBoundingClientRect();
    if (hr.width > 4 && hr.height > 4) {
      const ix = hr.width * 0.1, iy = hr.height * 0.06;
      const r = { left: hr.left + ix, right: hr.right - ix, top: hr.top + iy, bottom: hr.bottom - iy };
      atoms.push({ el: hemy, r, vr: r, clip: { r: { left: -1e6, top: -1e6, right: 1e6, bottom: 1e6 }, by: null, scroller: null }, hemy: true });
    }
  }

  // the box of the element's own text (its text nodes only: a pictogram beside the words is not text)
  // text only for screen readers (a 1 px box with its overflow hidden, or clip: rect(0 0 0 0)) is not on view
  const srOnly = (e) => {
    for (let x = e; x && x !== document.body; x = x.parentElement) {
      const c = cs(x);
      if (c.clip && c.clip !== 'auto' && /rect\(0(px)?,? 0(px)?,? 0(px)?,? 0(px)?\)/.test(c.clip)) return true;
      if (c.overflow === 'hidden' && x.offsetWidth <= 2 && x.offsetHeight <= 2) return true;
    }
    return false;
  };
  const textRect = (el) => {
    const rs = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (!n.nodeValue.trim() || !visible(n.parentElement) || srOnly(n.parentElement)) continue;
      const rg = document.createRange();
      rg.selectNodeContents(n);
      // glyph boxes are taller than a tight line (line-height under 1.3): that much is not running out
      const pc = cs(n.parentElement), fz = parseFloat(pc.fontSize) || 16, lh = parseFloat(pc.lineHeight) || fz * 1.3;
      const t = Math.max(0, (1.3 * fz - lh) / 2);
      for (const x of rg.getClientRects()) if (x.width > 0.5 && x.height > 0.5) rs.push({ left: x.left, right: x.right, top: x.top + t, bottom: x.bottom - t });
    }
    if (!rs.length) return null;
    return rs.reduce((a, x) => ({ left: Math.min(a.left, x.left), top: Math.min(a.top, x.top), right: Math.max(a.right, x.right), bottom: Math.max(a.bottom, x.bottom) }),
      { left: 1e6, top: 1e6, right: -1e6, bottom: -1e6 });
  };
  const hasText = (el) => (el.textContent || '').trim().length > 0;
  const px = (n) => Math.round(n);

  for (const a of atoms) {
    if (a.hemy) continue;
    const el = a.el, r = a.r;
    // outside the window, and no scrolling brings it in
    // the key card rises out of (or sinks into) its slot: what the slot hides is hidden on purpose
    const inSlot = a.clip.by && a.clip.by.classList.contains('mint');
    const outX = r.left < -1 || r.right > W + 1, outY = r.top < -1 || r.bottom > H + 1;
    if ((outX || outY) && !inSlot) {
      const sc = a.clip.scroller;
      let reach = false;
      if (sc) {
        const s = scrolls(sc), b = sc.getBoundingClientRect();
        const inView = b.left >= -1 && b.right <= W + 1 && b.top >= -1 && b.bottom <= H + 1;
        reach = inView && (!outX || s.x) && (!outY || s.y);
      }
      if (!reach) { out.push(`outside: ${label(el)} at ${px(r.left)},${px(r.top)}-${px(r.right)},${px(r.bottom)} (window ${W}x${H})`); continue; }
    }
    // cut off by an ancestor that does not scroll
    if (a.clip.by && !inSlot && (r.left < a.clip.r.left - 2 || r.right > a.clip.r.right + 2 || r.top < a.clip.r.top - 2 || r.bottom > a.clip.r.bottom + 2)) {
      out.push(`cut-off: ${label(el)} by ${label(a.clip.by).slice(0, 40)} (${px(r.left)},${px(r.top)}-${px(r.right)},${px(r.bottom)} in ${px(a.clip.r.left)},${px(a.clip.r.top)}-${px(a.clip.r.right)},${px(a.clip.r.bottom)})`);
      continue;
    }
    // text that runs out of its box
    if (hasText(el) && el.tagName !== 'INPUT' && el.tagName !== 'TEXTAREA' && !srOnly(el)) {
      const tr = textRect(el);
      const tolY = 2;
      if (tr && (tr.right > r.right + 2 || tr.left < r.left - 2 || tr.bottom > r.bottom + tolY || tr.top < r.top - tolY)) {
        out.push(`text-out: ${label(el)} text ${px(tr.right - tr.left)}x${px(tr.bottom - tr.top)} in box ${px(r.width)}x${px(r.height)}`);
      } else if (cs(el).overflowX !== 'visible' && el.scrollWidth > el.clientWidth + 2) {
        out.push(`text-out: ${label(el)} cut inside its own box (${el.scrollWidth} > ${el.clientWidth})`);
      }
      if (tr && a.clip.by && !inSlot && (tr.right > a.clip.r.right + 2 || tr.bottom > a.clip.r.bottom + tolY || tr.left < a.clip.r.left - 2 || tr.top < a.clip.r.top - tolY)) {
        out.push(`cut-off: text of ${label(el)} by ${label(a.clip.by).slice(0, 40)}`);
      }
    }
    // a small button on a phone
    if (phone && (el.tagName === 'BUTTON' || el.tagName === 'INPUT') && (r.height < 44 || r.width < 44)) out.push(`small-tap: ${label(el)} ${px(r.width)}x${px(r.height)} px`);
  }
  // overlap: two things that do not hold each other
  for (let i = 0; i < atoms.length; i++) for (let j = i + 1; j < atoms.length; j++) {
    const A = atoms[i], B = atoms[j];
    if (A.el.contains(B.el) || B.el.contains(A.el)) continue;
    const ov = isect(A.vr, B.vr);
    const w = ov.right - ov.left, h = ov.bottom - ov.top;
    if (w > 2 && h > 2) {
      // a text block over a button that holds nothing but this text is the same thing (a label inside a tile)
      out.push(`overlap: ${label(A.el)} x ${label(B.el)} (${px(w)}x${px(h)} px)`);
    }
  }
  // the red field holds Hemy, who does not scroll: the field must fit its window
  for (const f of act.querySelectorAll(':scope > .field')) {
    if (f.scrollHeight > f.clientHeight + 2 && visible(f)) out.push(`field-overflow: the field needs ${f.scrollHeight} px of ${f.clientHeight} (Hemy would not scroll with it)`);
  }
  if (opts && opts.want && !document.querySelector(opts.want)) out.push(`missing: ${opts.want}`);
  return out;
}

// ------------------------------------------------------------------------------------------------ the run
// Known and accepted, with the reason (ALLOW=0 prints them too). Keep this list short.
const ALLOWED = [
];
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--no-sandbox', '--disable-gpu'] });
const jobs = [];
for (const motion of MOTION) for (const vp of VPS) for (const lang of LANGS) for (const s of SCREENS) jobs.push({ motion, vp, lang, s });
if (STALL && MOTION.includes('normal')) for (const vp of VPS) for (const lang of LANGS) if (SCREENS.includes('attract')) jobs.push({ motion: 'background', vp, lang, s: 'attract' });

const defects = [];
let done = 0;
const t0 = Date.now();
async function runJob(j) {
  const def = SCREEN_DEFS[j.s];
  const ctx = await browser.newContext({ viewport: { width: j.vp[0], height: j.vp[1] }, reducedMotion: j.motion === 'reduce' ? 'reduce' : 'no-preference',
    hasTouch: j.vp[0] < 1000, isMobile: false });
  const page = await ctx.newPage();
  for (const [suffix, file] of OVERRIDE) {
    await page.route((u) => u.pathname.endsWith('/' + suffix), (route) => route.fulfill({ body: fs.readFileSync(file), contentType: suffix.endsWith('.css') ? 'text/css' : 'text/javascript' }));
  }
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e).slice(0, 160)));
  const q = def.url ? new URLSearchParams(Object.assign({ time: TIME, lang: j.lang }, def.q || {}))
    : new URLSearchParams(Object.assign({ mock: '1', fast: '1', noidle: '1', screen: def.s, time: TIME, lang: j.lang }, def.q || {}));
  const name = `${j.s}-${j.vp[0]}x${j.vp[1]}-${j.lang}-${j.motion}`;
  let found = [];
  try {
    await page.goto(`${BASE}${def.url || ''}?${q}`, { waitUntil: 'load', timeout: 20000 });
    await page.waitForFunction((dev) => (dev ? window.__ready : window.__hemy) && document.querySelector('#stage .screen'), !!def.url, { timeout: 15000 });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(def.act ? 700 : 0);
    if (def.act) await def.act(page, j.lang);
    const settle = j.motion === 'reduce' ? (def.waitR || (def.act ? 500 : 900)) : (def.wait || (def.act ? 1500 : 1800));
    await page.waitForTimeout(settle);
    if (j.motion === 'background') {
      // a tab in the background: Chrome draws nothing and the document's animations stand still, its timers run on
      const cdp = await ctx.newCDPSession(page);
      await cdp.send('Animation.enable');
      await cdp.send('Animation.setPlaybackRate', { playbackRate: 0 });
      await page.waitForTimeout(10500);
      await cdp.send('Animation.setPlaybackRate', { playbackRate: 1 });
      await page.waitForTimeout(1500);
    }
    found = await page.evaluate(measure, {});
    if (SHOTS) await page.screenshot({ path: `${SHOTS}${name}.png` });
  } catch (e) {
    found = [`run: ${String(e.message || e).split('\n')[0].slice(0, 160)}`];
  }
  for (const e of errors) found.push(`page error: ${e}`);
  await ctx.close();
  for (const f of found) {
    const line = `${j.motion} ${j.vp[0]}x${j.vp[1]} ${j.lang} ${j.s}: ${f}`;
    const allowed = ALLOWED.find((a) => a.re.test(line));
    if (allowed && process.env.ALLOW !== '0') continue;
    defects.push(line);
    console.log(line);
  }
  done++;
  if (done % 50 === 0) console.error(`.. ${done}/${jobs.length} states, ${defects.length} defects, ${Math.round((Date.now() - t0) / 1000)} s`);
}
const queue = jobs.slice();
await Promise.all(Array.from({ length: Math.min(CONC, queue.length) }, async () => { while (queue.length) await runJob(queue.shift()); }));
await browser.close();
console.log(`${jobs.length} states (${SCREENS.length} screens x ${LANGS.length} languages x ${VPS.length} sizes x ${MOTION.join('+')}${STALL && MOTION.includes('normal') && SCREENS.includes('attract') ? ', + background tab on the sleeping screen' : ''}), ${defects.length} defects, ${Math.round((Date.now() - t0) / 1000)} s`);
process.exit(defects.length ? 1 : 0);
