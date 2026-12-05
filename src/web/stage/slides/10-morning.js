// Slide 10 · 07:00 · Morning: staff read one page. The guest needed nothing.     (open-close builder, Fri 4 Dec 2026)
// Spec: pitch/STORY.md slide 10 (P1). Day palette. Field (Swiss red): Hemy awake, holding one page, the morning report
// Apertus wrote (rooms masked, never an answer); under it the same Hemy, all day (check-in, lost key, ask Hemy,
// bookings, check-out next) and the flywheel: every helpful thing Hemy does becomes something only you know.
// Work column: the headline, "At 1:07 she needed:" key · phone · ID · face, struck; the closing line (E9).
//
// Present: the corner clock flips 06:59 -> 07:00 and the slide swaps from night to day at once (never an animated
//          colour); Hemy wakes and greets; the report appears line by line. Next strikes the four words, Next again
//          shows the closing line. ?auto=1 runs both by itself.
//          With the backend the page is the real report_text of /api/staff/report (rooms masked), labelled by
//          report_by: "Written by Apertus" only when it says apertus, else "Code summary (Apertus is still
//          writing)"; it is asked for again every 4 s until Apertus has written it. E switches to the example page.
// Print:   day palette, the example report labelled "Example report, synthetic sessions", the struck words, the
//          closing line, the strip and the footer.
// Numbers: none. "5 questions" and "01:40" are props of the labelled example.
// Final assembly (Fri evening): headline "She needed nothing of her own" (she still answered questions); the example
//          matches the recorded session (5 questions) and is labelled "Example, written by us"; outcome codes in a
//          live report read as staff words; "night manager" as on the robot screen; the strip says Requests, not
//          Bookings; the flywheel line says what it means; the repo tag is gone until a public URL exists.

export const key = 'morning';
export const title = 'Morning: staff read one page. She needed nothing of her own.';
export const corner = '07:00';
export const palette = 'day';
export const seconds = [20, 30];
export const facts = ['E9', 'B2', 'H3'];
export const css = true;
export const split = 800;   // a slightly narrower field, so the two-sentence headline keeps two lines
export const notes = `- "7:00. The morning staff come in to one page that Apertus wrote: who got a key, who got one only until 7 and should show ID at breakfast, who was handed over to the night manager. Never anyone's answers."
- "Lena asks the same Hemy about breakfast. That's the hotel assistant: check-in, lost key, questions, requests, and check-out next."
- "The more Hemy helps during the stay, the more it can ask at night: every helpful thing it does becomes something only she knows."
- "The machine can say yes; only a human can say no. And the magic Helbling asked for: she needed nothing of her own. No key, no phone, no ID, no face."
- Keys: the clock flips and the report appears by itself; Next strikes key, phone, ID and face; Next again shows the closing line. E = example page instead of the live report.
- The page label is computed: "Written by Apertus" only when /api/staff/report says report_by apertus; otherwise "Code summary (Apertus is still writing)". Without the backend: "Example, written by us (synthetic sessions)". In a live report the outcome codes read as staff words (FULL = key until checkout, LIMITED = key until 07:00, HUMAN = handed to the night manager).
- A long live report is cut to fit the page and ends with "More on the staff page" (the full text is on /staff). Room numbers are masked.
- "Only a human can say no" is our design rule (HUMAN is never a final no), from GDPR Art. 22(3) and FADP Art. 21(2) as our legal finding reads them (E9). Never say "legal" or "compliant".
- The public repository link is not on the slide: no public URL exists yet. Say "the code is in our submission".`;

// STORY slide 10: the example page (illustrative; rooms masked; the report never quotes a remark)
const EXAMPLE = {
  head: 'Night of 4 to 5 December',
  lines: [
    'Room •••: key until checkout after 5 questions.',
    'Room •••, second try at 01:40: key until 07:00, guest notified; please check ID at breakfast.',
    'Room •••: handed to the night manager after a remark.',
    'No answers in this report.',
  ],
  label: 'Example, written by us (synthetic sessions)',
};
const ALLDAY = [
  { pg: 'p-suitcase', t: 'Check-in' },
  { pg: 'p-key', t: 'Lost key' },
  { pg: 'p-ask', t: 'Ask Hemy' },
  { pg: 'p-bell', t: 'Requests' },
  { pg: 'p-out', t: 'Check-out', next: true },
];
const NEEDED = ['Key', 'Phone', 'ID', 'Face'];
// The public repo is not created yet (docs/report/06-reproducibility.md: "TO FILL"). Put its URL here once it exists.
const REPO_URL = '';
const MAX_LINES = 7;

// Outcome codes read as staff words on the beamer (the report is for the morning staff, not engineers).
function staffWords(s) {
  return String(s || '')
    .replace(/\bFULL\b/g, 'key until checkout')
    .replace(/\bLIMITED\b/g, 'key until 07:00')
    .replace(/\bHUMAN\b/g, 'handed to the night manager')
    .replace(/\bhandover\(s\) to the night manager\b/g, 'handed to the night manager');
}
// The beamer never shows a room number: mask rooms and any lone three-digit number in report text.
function maskText(s) {
  return String(s == null ? '' : s)
    .replace(/\b(Room|room|Rooms|rooms|Zimmer|chambre|camera)\s+([0-9][0-9•]*)/g, '$1 •••')
    .replace(/\b\d••/g, '•••')
    .replace(/(^|[^\d:./,-])([1-9]\d{2})(?![\d:.])/g, '$1•••');
}

// "2026-12-04" -> "Night of 4 to 5 December" (the hotel night starts on that evening)
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
function nightOf(day) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(day);
  if (!m) return 'Night of ' + day;
  const a = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  const b = new Date(a.getTime() + 86400000);
  return a.getUTCMonth() === b.getUTCMonth()
    ? 'Night of ' + a.getUTCDate() + ' to ' + b.getUTCDate() + ' ' + MONTHS[a.getUTCMonth()]
    : 'Night of ' + a.getUTCDate() + ' ' + MONTHS[a.getUTCMonth()] + ' to ' + b.getUTCDate() + ' ' + MONTHS[b.getUTCMonth()];
}

export function onKey(e, ctx) { return !!(ctx && ctx.__c10 && ctx.__c10.onKey(e)); }

export function mount(el, ctx) {
  const { h } = ctx.ui;
  const print = ctx.mode === 'print';
  const { field, work } = ctx.ui.split(el);
  const night = !print && ctx.motion && ctx.direction >= 0;   // play 06:59 -> 07:00 on the way in

  // ---------------------------------------------------------------------------------------------- field: Hemy and the page
  const pageLabel = h('p', { class: 'c10-label' });
  const pageHead = h('p', { class: 'c10-head' });
  const pageList = h('ul', { class: 'c10-lines' });
  const page = h('div', { class: 'c10-page' },
    h('p', { class: 'c10-kicker', text: 'Morning report · front desk' }), pageHead, pageList, pageLabel);
  const hemyHost = h('div', { class: 'c10-hemy' });
  const strip = h('div', { class: 'c10-allday' },
    h('p', { class: 'c10-fly' }, 'The more Hemy helps during the stay,', h('br'), ctx.ui.noOrphan('the more it can ask at night.')),
    h('ul', { class: 'c10-tiles' }, ALLDAY.map((x) => h('li', { class: 'c10-tile' + (x.next ? ' is-next' : '') },
      ctx.ui.picto(x.pg, 52), h('span', { class: 'c10-tile-t', text: x.t }), x.next ? h('span', { class: 'c10-tile-n', text: 'next' }) : null))));
  field.append(h('div', { class: 'c10-scene' }, page, hemyHost), strip);

  // ---------------------------------------------------------------------------------------------- work column
  work.append(ctx.ui.headline({ text: 'Morning: staff read one page.\nShe needed nothing\nof her own.' }));
  const words = NEEDED.map((w) => h('li', { class: 'c10-word' }, h('span', { text: w }), h('i', { class: 'c10-strike', 'aria-hidden': 'true' })));
  const needed = h('div', { class: 'c10-needed' }, h('p', { class: 'c10-needed-k', text: 'At 1:07 she needed:' }), h('ul', { class: 'c10-words' }, words));
  const closing = h('p', { class: 'c10-closing', dataset: { facts: 'E9' } });
  closing.append(document.createTextNode('The machine can say yes.'), h('br'), document.createTextNode(ctx.ui.noOrphan('Only a human can say no.')));
  work.append(needed, closing);

  // footer: team, repo, event
  const foot = h('p', { class: 'c10-foot' }, h('b', { text: 'Team SPARK' }), document.createTextNode(' · Helbling challenge · Hack Apertus Basel 2026 · '));
  if (REPO_URL) foot.append(h('span', { class: 'c10-repo', text: REPO_URL }));
  else foot.lastChild.textContent = ' · Helbling challenge · Hack Apertus Basel 2026';   // no public URL yet: no tag
  ctx.setSource(foot);

  // ---------------------------------------------------------------------------------------------- the page text
  let showing = 'example';   // 'live' | 'example'
  let useExample = false;
  let lastLive = null;       // the last live report, so the 07:00 flip can type it out again
  let shownSig = '';
  const sigOf = (r) => r.label + '|' + r.head + '|' + r.lines.join('\n');
  function setPage(report, animate) {
    shownSig = sigOf(report);
    pageList.textContent = '';
    pageHead.textContent = report.head;
    const lines = report.lines.slice(0, MAX_LINES);
    if (report.lines.length > MAX_LINES) lines[MAX_LINES - 1] = '…';
    // "(Figures checked by code:)" and the like: a small divider, not a bullet
    const items = lines.map((t) => (/^\(.{2,60}\)$/.test(t) ? h('li', { class: 'c10-sub', text: t.replace(/^\(|:?\)$/g, '') })
      : h('li', { class: 'c10-line', text: t })));
    items.forEach((li) => pageList.append(li));
    pageLabel.textContent = report.label;
    // a long live report must not run into the strip below: drop lines from the end and say so
    const room = 760 - page.offsetTop;
    let more = null;
    while (page.offsetHeight > room && pageList.querySelectorAll('.c10-line').length > 2) {
      if (more) more.remove();
      const drop = (x) => { x.remove(); items.splice(items.indexOf(x), 1); };
      drop(pageList.lastElementChild);
      const tail = pageList.lastElementChild;
      if (tail && tail.classList.contains('c10-sub')) drop(tail);
      if (!more) { more = h('li', { class: 'c10-sub c10-more', text: 'More on the staff page' }); items.push(more); }
      pageList.append(more);
    }
    if (animate && ctx.motion) {
      items.forEach((li, i) => ctx.animate(li, [{ opacity: 0 }, { opacity: 1 }], { duration: 420, delay: 260 + i * 380, easing: 'ease-out', fill: 'backwards' }));
      ctx.animate(pageLabel, [{ opacity: 0 }, { opacity: 1 }], { duration: 420, delay: 260 + items.length * 380, fill: 'backwards' });
    }
  }
  function fromLive(d) {
    const raw = maskText(d && d.report_text).split('\n').map((x) => staffWords(x.replace(/^\s*[-•*]\s*/, '').trim())).filter(Boolean);
    if (!raw.length) return null;
    const by = String((d && d.report_by) || '');
    return {
      head: d && d.hotel_night ? nightOf(String(d.hotel_night)) : EXAMPLE.head,
      lines: raw,
      label: by === 'apertus' ? 'Written by Apertus' : 'Code summary (Apertus is still writing)',
      byApertus: by === 'apertus',
    };
  }
  setPage(EXAMPLE, false);

  let poll = null;
  let flipped = false;       // the 07:00 flip has happened (or there is none)
  function askLive(animate) {
    return ctx.api('/api/staff/report', undefined, { timeoutMs: 6000 }).then((d) => {
      const r = fromLive(d);
      if (!r) return;
      lastLive = r;
      if (r.byApertus && poll) { clearInterval(poll); poll = null; }
      if (useExample) return;
      showing = 'live';
      if (sigOf(r) !== shownSig) setPage(r, animate && flipped);
    }).catch(() => { /* no backend, or the staff route needs a token: keep the example page */ });
  }
  if (!print && ctx.live) {
    askLive(false);
    poll = ctx.every(4000, () => askLive(true));
    ctx.after(90000, () => { if (poll) { clearInterval(poll); poll = null; } });
  }

  // ---------------------------------------------------------------------------------------------- Hemy
  let hm = null;
  let want = print || !ctx.motion ? 'idle' : (night ? 'sleep' : 'greet');
  ctx.hemy(hemyHost, { state: want, placement: 'hero' }).then((x) => {
    hm = x;
    if (hm.setNight) hm.setNight(night);
    const rig = hemyHost.querySelector('svg');
    if (rig && (print || !ctx.motion)) rig.classList.add('hm-reduced');
    hemyHost.classList.toggle('is-card', !!(hm.aspect && hm.aspect < 0.8));
    if (hm.state !== want && hm.setState) hm.setState(want);
  });
  const hemySet = (s) => { want = s; if (hm && hm.setState) { try { hm.setState(s); } catch (e) { /* missing state */ } } };

  // ---------------------------------------------------------------------------------------------- 06:59 -> 07:00
  if (night) {
    el.classList.add('c10-is-night');
    ctx.setPalette('night');
    ctx.setCorner('06:59');
    ctx.after(1100, () => {
      ctx.setCorner('07:00');
      const corner = ctx.section.querySelector('.chrome-corner');
      if (corner) ctx.animate(corner, [{ transform: 'scale(1.12)' }, { transform: 'none' }], { duration: 240, easing: 'cubic-bezier(.16,1,.3,1)' });
      ctx.setPalette('day');                       // instant (STORY section 3, DECISION section 3.4)
      if (hm && hm.setNight) hm.setNight(false);
      el.classList.remove('c10-is-night');
      el.classList.add('c10-is-morning');
      flipped = true;
      hemySet('wake');
      setPage(showing === 'live' && lastLive && !useExample ? lastLive : EXAMPLE, true);
    });
  } else flipped = true;

  // ---------------------------------------------------------------------------------------------- steps: strike, then the closing line
  let stepN = print || ctx.direction < 0 ? 2 : 0;
  function apply(animate) {
    needed.classList.toggle('is-struck', stepN >= 1);
    closing.classList.toggle('is-shown', stepN >= 2);
    if (!animate) { needed.classList.add('no-anim'); closing.classList.add('no-anim'); void needed.offsetWidth; needed.classList.remove('no-anim'); closing.classList.remove('no-anim'); }
  }
  apply(false);
  ctx.steps({
    next() { if (stepN >= 2) return false; stepN++; apply(true); return true; },
    prev() { if (stepN <= 0) return false; stepN--; apply(true); return true; },
  });
  if (ctx.auto && !print) {
    ctx.after(6500, () => { if (stepN < 1) { stepN = 1; apply(true); } });
    ctx.after(10000, () => { if (stepN < 2) { stepN = 2; apply(true); } });
  }

  ctx.__c10 = {
    onKey(e) {
      if (e.key === 'e' || e.key === 'E') {
        useExample = !useExample;
        if (useExample) { showing = 'example'; setPage(EXAMPLE, true); }
        else if (lastLive) { showing = 'live'; setPage(lastLive, true); }
        else if (ctx.live) askLive(true);
        return true;
      }
      return false;
    },
  };
}
