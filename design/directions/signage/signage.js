// Hemy kiosk mockup, signage direction. Plain ES module, Chrome 106 safe.
// URL: ?screen=attract|home|checkin-scan|checkin-key|lostkey-room|lostkey-question|lostkey-full|lostkey-human
//      &time=day|night  &lang=en|de  &motion=off (final states, for screenshots)
const q = new URLSearchParams(location.search);
const root = document.documentElement;
let lang = q.get('lang') === 'de' ? 'de' : 'en';
const time = q.get('time') === 'night' ? 'night' : 'day';
const still = q.get('motion') === 'off' || matchMedia('(prefers-reduced-motion: reduce)').matches;
root.classList.toggle('night', time === 'night');
root.classList.toggle('still', still);

// Mechanical easing: fast start, firm stop, like a plate sliding home on a rail.
const RAIL = 'cubic-bezier(.2,.9,.1,1)';
const SOFT = 'cubic-bezier(.2,.8,.2,1)';

const anim = (el, frames, opts) => (still || !el ? null : el.animate(frames, Object.assign({ fill: 'backwards' }, opts)));

// ---------- strings ----------
const en = new WeakMap();
function applyText() {
  root.lang = lang;
  document.querySelectorAll('[data-de]').forEach((el) => {
    if (!en.has(el)) en.set(el, el.textContent);
    // keep child elements (svg) intact: replace only the last text node
    const nodes = [...el.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim());
    const text = lang === 'de' ? el.dataset.de : en.get(el);
    if (nodes.length) nodes[nodes.length - 1].textContent = text.trim(); else el.append(text);
  });
  document.querySelectorAll('[data-' + time + ']').forEach((el) => { el.textContent = el.dataset[time]; });
  document.querySelectorAll('.lang').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
}

// ---------- split-flap numerals ----------
function buildFlaps(el) {
  const text = el.dataset.flap;
  el.textContent = '';
  for (const ch of text) {
    const s = document.createElement('span');
    s.textContent = ch;
    if (/\d/.test(ch)) s.className = 'flap';
    el.appendChild(s);
  }
}
function runFlaps(el, delay) {
  if (still) return;
  [...el.querySelectorAll('.flap')].forEach((s, i) => {
    const final = s.textContent;
    const turns = 5 + i * 2;
    let n = 0;
    s.textContent = String((+final + turns) % 10);
    const step = () => {
      n += 1;
      s.textContent = n >= turns ? final : String((+final + turns - n) % 10);
      s.animate([{ transform: 'rotateX(-88deg)', opacity: 0.35 }, { transform: 'rotateX(0deg)', opacity: 1 }],
        { duration: 84, easing: 'cubic-bezier(.3,.6,.4,1)' });
      if (n < turns) setTimeout(step, 92);
    };
    setTimeout(step, delay + i * 70);
  });
}

// ---------- enter choreography per screen ----------
function enter(screen) {
  const name = screen.dataset.screen;
  let i = 0;
  screen.querySelectorAll('[data-enter]').forEach((el) => {
    const kind = el.dataset.enter;
    const d = 60 * i++;
    if (kind === 'right') anim(el, [{ transform: 'translateX(-38%)', opacity: 0 }, { opacity: 1, offset: 0.35 }, { transform: 'translateX(0)', opacity: 1 }], { duration: 560, delay: 120 + d, easing: RAIL });
    else if (kind === 'left') anim(el, [{ transform: 'translateX(38%)', opacity: 0 }, { opacity: 1, offset: 0.35 }, { transform: 'translateX(0)', opacity: 1 }], { duration: 560, delay: 120 + d, easing: RAIL });
    else if (kind === 'plate') anim(el, [{ transform: 'translateX(-112%)' }, { transform: 'translateX(0)' }], { duration: 640, easing: RAIL });
    else if (kind === 'rise') anim(el, [{ transform: 'translateY(2.5rem)', opacity: 0 }, { transform: 'translateY(0)', opacity: 1 }], { duration: 420, delay: 160 + d, easing: SOFT });
  });

  screen.querySelectorAll('[data-flap]').forEach(buildFlaps);

  if (name === 'checkin-key' || name === 'lostkey-full') {
    const card = screen.querySelector('[data-mint]');
    const delay = name === 'checkin-key' ? 350 : 1700;
    anim(card, [{ transform: 'translateY(-112%)' }, { transform: 'translateY(1.5%)', offset: 0.86 }, { transform: 'translateY(0)' }], { duration: 980, delay, easing: 'cubic-bezier(.22,.9,.3,1)' });
    screen.querySelectorAll('[data-flap]').forEach((f) => runFlaps(f, delay + 620));
  }
  if (name === 'lostkey-full') {
    anim(screen.querySelector('[data-led-red]'), [{ opacity: 1 }, { opacity: 0 }], { duration: 120, delay: 520 });
    anim(screen.querySelector('[data-led-green]'), [{ opacity: 0 }, { opacity: 1 }], { duration: 120, delay: 520 });
    anim(screen.querySelector('[data-leaf]'), [{ transform: 'rotateY(0deg)' }, { transform: 'rotateY(70deg)' }], { duration: 1250, delay: 760, easing: 'cubic-bezier(.5,.05,.2,1)' });
    anim(screen.querySelector('[data-light]'), [{ opacity: 0 }, { opacity: 1 }], { duration: 900, delay: 820, easing: 'ease-out' });
  }
  if (name === 'lostkey-human') {
    const bell = screen.querySelector('[data-bell]');
    bell.style.transformBox = 'fill-box'; bell.style.transformOrigin = '50% 100%';
    anim(bell, [{ transform: 'rotate(0)' }, { transform: 'rotate(-9deg)' }, { transform: 'rotate(8deg)' }, { transform: 'rotate(-5deg)' }, { transform: 'rotate(3deg)' }, { transform: 'rotate(0)' }], { duration: 1000, delay: 700, easing: 'ease-in-out' });
  }
}

// ---------- Hemy idles: blinks, glances, status light breathes ----------
let idleTimers = [];
function idle(on) {
  idleTimers.forEach(clearTimeout); idleTimers = [];
  if (!on || still) return;
  const eyes = document.querySelectorAll('.s-attract .eye');
  const group = document.getElementById('eyes');
  const blink = () => {
    eyes.forEach((e) => e.animate([{ transform: 'scaleY(1)' }, { transform: 'scaleY(.08)' }, { transform: 'scaleY(1)' }], { duration: 190, easing: 'ease-in-out' }));
    idleTimers.push(setTimeout(blink, 3200 + Math.random() * 2600));
  };
  const glance = () => {
    const dx = Math.random() < 0.5 ? -9 : 9;
    group.animate([{ transform: 'translateX(0)' }, { transform: `translateX(${dx}px)`, offset: 0.18 }, { transform: `translateX(${dx}px)`, offset: 0.82 }, { transform: 'translateX(0)' }], { duration: 1900, easing: 'ease-in-out' });
    idleTimers.push(setTimeout(glance, 6500 + Math.random() * 3000));
  };
  idleTimers.push(setTimeout(blink, 900), setTimeout(glance, 2600));
  document.querySelector('.s-attract .status').animate([{ opacity: 1 }, { opacity: 0.25 }, { opacity: 1 }], { duration: 2600, iterations: Infinity, easing: 'ease-in-out' });
}

// ---------- navigation ----------
const screens = [...document.querySelectorAll('.screen')];
function show(name) {
  const target = screens.find((s) => s.dataset.screen === name) || screens[0];
  screens.forEach((s) => s.classList.toggle('on', s === target));
  const u = new URL(location.href); u.searchParams.set('screen', target.dataset.screen); history.replaceState(null, '', u);
  idle(target.dataset.screen === 'attract');
  enter(target);
}
document.addEventListener('click', (ev) => {
  const lb = ev.target.closest('.lang');
  if (lb) { lang = lb.dataset.lang === 'de' ? 'de' : 'en'; applyText(); document.querySelectorAll('.lang').forEach((b) => b.setAttribute('aria-pressed', String(b === lb))); return; }
  const go = ev.target.closest('[data-go]');
  if (go) show(go.dataset.go);
});

// ---------- room keypad: digits become dots ----------
const dots = document.getElementById('dots');
let digits = 3; // the mockup opens with three digits typed
function drawDots(popLast) {
  dots.textContent = '';
  const slots = Math.max(3, Math.min(4, digits + (digits < 4 ? 1 : 0)));
  for (let k = 0; k < slots; k++) {
    const d = document.createElement('i');
    if (k >= digits) d.className = 'empty';
    dots.appendChild(d);
    if (popLast && k === digits - 1) anim(d, [{ transform: 'scale(0)' }, { transform: 'scale(1)' }], { duration: 200, easing: 'cubic-bezier(.3,1.7,.5,1)' });
  }
}
document.querySelector('.keypad').addEventListener('click', (ev) => {
  const k = ev.target.closest('[data-d],[data-del]');
  if (!k) return;
  if (k.hasAttribute('data-del')) { digits = Math.max(0, digits - 1); drawDots(false); }
  else if (digits < 4) { digits += 1; drawDots(true); }
});

// ---------- question loop: progress moves on every answer, never with correctness ----------
const QS = [
  null, // question 2 is in the HTML (minibar)
  { pg: '#p-cup', cap: { en: 'Bar', de: 'Bar' }, en: 'What did you order at the bar this evening?', de: 'Was haben Sie heute Abend an der Bar bestellt?',
    opts: { en: ['Beer', 'Gin tonic', 'Aperol Spritz', 'Glass of red wine', 'Hot chocolate'], de: ['Bier', 'Gin Tonic', 'Aperol Spritz', 'Glas Rotwein', 'Heisse Schokolade'] } },
  { pg: '#p-ask', cap: { en: 'Check-in chat', de: 'Check-in-Gespräch' }, en: 'What did you ask me about when you checked in?', de: 'Wonach haben Sie mich beim Einchecken gefragt?',
    opts: { en: ['Breakfast', 'Wi-Fi', 'Parking', 'Taxi', 'Sightseeing'], de: ['Frühstück', 'WLAN', 'Parkplatz', 'Taxi', 'Sehenswürdigkeiten'] } },
];
let qi = 0;
let qn = 2;
document.getElementById('options').addEventListener('click', (ev) => {
  const b = ev.target.closest('.opt');
  if (!b) return;
  qi += 1;
  if (qi >= QS.length) { show('lostkey-full'); return; }
  const scr = document.querySelector('.s-lostkey-question');
  const moving = [...scr.querySelectorAll('.opt, #qtext')];
  const swap = () => {
    const nq = QS[qi];
    const t = document.getElementById('qtext'); t.textContent = nq[lang]; t.dataset.de = nq.de;
    document.querySelector('#qpg use').setAttribute('href', nq.pg);
    document.getElementById('qcap').textContent = nq.cap[lang];
    [...scr.querySelectorAll('.opt:not(.dk)')].forEach((o, k) => { o.textContent = nq.opts[lang][k]; o.dataset.de = nq.opts.de[k]; });
    qn += 1;
    const c = document.getElementById('qcount');
    c.textContent = lang === 'de' ? `Frage ${qn} von höchstens 6` : `Question ${qn} of up to 6`;
    c.dataset.de = `Frage ${qn} von höchstens 6`;
    const tick = document.querySelectorAll('#ticks i')[qn - 1];
    tick.className = 'asked';
    anim(tick, [{ transform: 'rotateX(-90deg)' }, { transform: 'rotateX(0)' }], { duration: 260, easing: SOFT });
    moving.forEach((el, k) => anim(el, [{ transform: 'translateX(30%)', opacity: 0 }, { transform: 'translateX(0)', opacity: 1 }], { duration: 460, delay: 40 * k, easing: RAIL }));
  };
  if (still) { swap(); return; }
  // every answer looks the same: plates slide away left, the next question slides in from the right
  const outs = moving.map((el, k) => el.animate([{ transform: 'translateX(0)', opacity: 1 }, { transform: 'translateX(-24%)', opacity: 0 }], { duration: 240, delay: 25 * k, easing: 'cubic-bezier(.5,0,.9,.4)', fill: 'forwards' }));
  outs[outs.length - 1].finished.then(() => { swap(); outs.forEach((a) => a.cancel()); });
});

applyText();
drawDots(false);
show(q.get('screen') || 'attract');
