// Hemy key card direction: clickable mockup. ?screen=NAME&time=day|night&lang=en|de&nav=1
const P = new URLSearchParams(location.search);
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
let lang = P.get('lang') === 'de' ? 'de' : 'en';
let time = 'day';

// fixed UI strings (German proves the type fits; fr/it come from the kiosk string table later)
const DE = {
  'attract.h': 'Guten Abend, ich bin Hemy.',
  'attract.p': 'Tippen Sie auf den Bildschirm.',
  'home.h': 'Wie kann ich helfen?',
  'home.p': 'Ich bin Hemy, der Assistent des Hotels.',
  'home.ci': 'Einchecken', 'home.ci2': 'Ihr Schlüssel in zwei Minuten',
  'home.lk': 'Schlüssel verloren', 'home.lk2': 'Zurück ins Zimmer',
  'home.co': 'Auschecken', 'home.co2': 'Jederzeit bis 11:00',
  'home.bf': 'Frühstück', 'home.bf2': '06:30 bis 10:30 im Salon',
  'home.bk': 'Buchen', 'home.bk2': 'Tisch, Spa oder Taxi',
  'home.ask': 'Hemy fragen', 'home.ask2': 'WLAN, Parken, Basel',
  'key.room': 'Zimmer', 'key.valid': 'Gültig bis', 'key.until': 'So 6. Dez, 11:00',
  'key.h1': 'Willkommen, Lena.', 'key.h2': 'Ihr Zimmer ist bereit.',
  'key.r': 'Zimmer', 'key.r2': 'zweiter Stock. Der Lift ist links.',
  'key.w': 'WLAN', 'key.w2': 'Passwort',
  'key.b': 'Frühstück', 'key.b2': 'Inbegriffen. 06:30 bis 10:30 im Salon, Erdgeschoss.',
  'key.c': 'Check-out', 'key.c2': 'Sonntag, 6. Dezember, bis 11:00',
  'key.k': 'Ihr Schlüssel', 'key.k2': 'Ans Schloss halten, bis das Licht grün wird.',
  'key.ask': 'Hemy etwas fragen', 'key.done': 'Fertig',
  'q.note': 'Zu Ihrem Aufenthalt, nie zu Ihrer Person.',
  'q.human': 'Lieber mit dem Nachtmanager sprechen',
};

// three stay questions for the click-through (texts would come from Apertus via the API)
const QUESTIONS = {
  en: [
    { text: 'What did you order at the bar this evening?', options: ['Aperol Spritz', 'Glass of red wine', 'Gin tonic', 'Beer', 'Hot chocolate'] },
    { text: 'What did you take from the minibar tonight?', options: ['Toblerone', 'Rivella', 'Salted peanuts', 'Beer (Feldschlösschen)', 'Mineral water'] },
    { text: 'When you checked in, what did you ask me about?', options: ['Breakfast', 'Parking', 'Wi-Fi', 'Late check-out', 'The gym and spa'] },
  ],
  de: [
    { text: 'Was haben Sie heute Abend an der Bar bestellt?', options: ['Aperol Spritz', 'Glas Rotwein', 'Gin Tonic', 'Bier', 'Heisse Schokolade'] },
    { text: 'Was haben Sie heute Abend aus der Minibar genommen?', options: ['Toblerone', 'Rivella', 'Gesalzene Erdnüsse', 'Bier (Feldschlösschen)', 'Mineralwasser'] },
    { text: 'Wonach haben Sie mich beim Einchecken gefragt?', options: ['Frühstück', 'Parkplatz', 'WLAN', 'Später Check-out', 'Fitness und Spa'] },
  ],
};
const DONT_KNOW = { en: 'I don’t know', de: 'Ich weiss es nicht' };
const QWORD = { en: 'Question', de: 'Frage' };
const MAXQ = 6;

function applyLang() {
  document.documentElement.lang = lang;
  $$('[data-t]').forEach((el) => {
    if (!el.dataset.en) el.dataset.en = el.textContent;
    el.textContent = lang === 'de' && DE[el.dataset.t] ? DE[el.dataset.t] : el.dataset.en;
  });
  $$('.lang').forEach((b) => b.classList.toggle('on', b.dataset.lang === lang));
}

function setTime(t) {
  time = t === 'night' ? 'night' : 'day';
  document.body.className = time + (P.get('nav') ? ' nav-on' : '');
  const night = time === 'night';
  $$('.js-clock').forEach((el) => { el.textContent = night ? '23:41' : '17:42'; });
  const h = $('[data-t="attract.h"]');
  if (h && lang === 'en') h.textContent = night ? 'Good evening, I’m Hemy.' : 'Hello, I’m Hemy.';
  const p = $('[data-t="attract.p"]');
  if (p && lang === 'en') p.textContent = night ? 'Locked out, or need anything? Tap the screen.' : 'Tap the screen to start.';
}

const enter = {
  'lostkey-room': () => { digits = P.get('screen') === 'lostkey-room' && first ? ['2', '1', '4'] : []; drawDots(false); },
  'lostkey-question': () => { qi = first ? 1 : 0; drawQuestion(false); },
};

let first = true;
function show(name, t) {
  const el = document.getElementById(name) || document.getElementById('attract');
  $$('.screen').forEach((s) => s.classList.toggle('active', s === el));
  setTime(t || el.dataset.time);
  applyLang();
  setTime(time);
  if (enter[el.id]) enter[el.id]();
  first = false;
}

// ---------- keypad ----------
let digits = [];
function drawDots(popLast) {
  const box = $('.dots');
  box.textContent = '';
  digits.forEach((d, i) => {
    const s = document.createElement('i');
    s.className = 'dot' + (popLast && i === digits.length - 1 ? ' pop' : '');
    box.appendChild(s);
  });
  if (digits.length < 4) { const c = document.createElement('i'); c.className = 'caret'; box.appendChild(c); }
}
$$('.key[data-d]').forEach((k) => k.addEventListener('click', () => {
  if (digits.length >= 4) return;
  digits.push(k.dataset.d);
  drawDots(true);
}));
$('[data-clear]').addEventListener('click', () => { digits = []; drawDots(false); });

// ---------- questions ----------
let qi = 0;
function drawQuestion(animate) {
  const set = QUESTIONS[lang];
  const q = set[qi % set.length];
  $('.js-qtext').textContent = q.text;
  const box = $('.js-options');
  box.textContent = '';
  q.options.concat([DONT_KNOW[lang]]).forEach((label) => {
    const b = document.createElement('button');
    b.className = 'opt';
    b.textContent = label;
    b.addEventListener('click', () => answer(b));
    box.appendChild(b);
  });
  const n = qi + 1;
  $('.js-qn').textContent = QWORD[lang] + ' ' + n;
  const ticks = $('.js-ticks');
  ticks.textContent = '';
  for (let i = 1; i <= MAXQ; i++) {
    const t = document.createElement('i');
    t.className = 'tick' + (i <= n ? ' on' : '') + (animate && i === n ? ' fill' : '');
    ticks.appendChild(t);
  }
  const card = $('.qcard');
  card.classList.remove('deal', 'away');
  void card.offsetWidth;
  card.classList.add('deal');
}
function answer(btn) {
  // the screen never says right or wrong: every answer looks the same and progress only counts questions
  btn.classList.add('picked');
  const card = $('.qcard');
  const next = () => {
    qi += 1;
    if (qi >= 3) { show('lostkey-full', time); return; }
    drawQuestion(true);
  };
  if (reduce) { setTimeout(next, 150); return; }
  setTimeout(() => { card.classList.remove('deal'); card.classList.add('away'); setTimeout(next, 220); }, 180);
}

// ---------- Hemy reacts to a tap: a quick squint and hop (Web Animations, transform only) ----------
function react(card) {
  if (!card || reduce) return Promise.resolve();
  const eyes = $$('.eye', card);
  eyes.forEach((e) => e.animate([{ transform: 'scaleY(1)' }, { transform: 'scaleY(0.45)' }, { transform: 'scaleY(1)' }], { duration: 300, easing: 'ease-in-out' }));
  return card.animate([{ transform: 'translateY(0)' }, { transform: 'translateY(-4%)' }, { transform: 'translateY(0)' }], { duration: 320, easing: 'cubic-bezier(0.3, 1.4, 0.5, 1)' }).finished;
}

document.addEventListener('click', (ev) => {
  const langBtn = ev.target.closest('.lang');
  if (langBtn) {
    ev.stopPropagation();
    lang = langBtn.dataset.lang === 'de' ? 'de' : 'en';
    applyLang(); setTime(time);
    if ($('#attract').classList.contains('active')) { show('home'); return; }
    if ($('#lostkey-question').classList.contains('active')) drawQuestion(false);
    return;
  }
  const tog = ev.target.closest('[data-toggle-time]');
  if (tog) { ev.preventDefault(); setTime(time === 'day' ? 'night' : 'day'); return; }
  const go = ev.target.closest('[data-go]');
  if (go) {
    const hemy = $('.screen.active .hemy');
    react(hemy).then(() => show(go.dataset.go));
    return;
  }
  if (ev.target.closest('[data-react]')) react($('.screen.active .hemy'));
});

show(P.get('screen') || 'attract', P.get('time'));
