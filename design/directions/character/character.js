// Hemy, character direction: static clickable mockup. Plain ES module, Chrome/WebView 106-safe.
// URL: ?screen=attract|home|checkin-scan|checkin-key|lostkey-room|lostkey-question|lostkey-full|lostkey-human
//      &time=day|night  &lang=en|de  &still=1 (no motion, end states; for screenshots)  &state=read (scan)  &replay=1
// All text here is fixed mockup copy. The real kiosk must put API text in with textContent, never innerHTML.

const Q = new URLSearchParams(location.search);
const STILL = Q.get('still') === '1';
const REDUCED = STILL || matchMedia('(prefers-reduced-motion: reduce)').matches;
const hr = new Date().getHours();
const TIME = Q.get('time') === 'night' || Q.get('time') === 'day' ? Q.get('time') : (hr >= 22 || hr < 7 ? 'night' : 'day');
const NIGHT = TIME === 'night';
let LANG = ['en', 'de', 'fr', 'it'].indexOf(Q.get('lang')) >= 0 ? Q.get('lang') : 'en';
const root = document.documentElement;
root.dataset.time = TIME;
root.lang = LANG;
if (REDUCED) root.classList.add('reduced');
if (Q.get('replay') === '1') document.getElementById('replay').hidden = false;

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => Array.prototype.slice.call(el.querySelectorAll(s));
const U = () => Math.min(innerWidth / 1920, innerHeight / 1200);
const stage = $('#stage');
const hemy = $('#hemy');

// ---------- copy (English + German; fr/it fall back to English in this mockup) ----------
const S = {
  en: {
    greet: NIGHT ? ['Good evening.', 'Guten Abend.', 'Bonsoir.', 'Buonasera.'] : ['Hello.', 'Grüezi.', 'Bonjour.', 'Buongiorno.'],
    attract: NIGHT ? "I'm Hemy. I'm here all night. Tap my screen if you need me." : "I'm Hemy, the hotel's assistant. Tap my screen to start.",
    langsLine: 'English · Deutsch · Français · Italiano',
    hotel: 'Hotel Apertus Basel',
    home: NIGHT ? 'Good evening.<br>How can I help?' : 'Hello.<br>How can I help?',
    homeSay: NIGHT ? 'Locked out? I can help right here.' : 'Tap what you need.',
    t_checkin: 'Check in', s_checkin: 'Get your room key',
    t_lost: 'Lost key', s_lost: "Locked out? I'll help",
    t_out: 'Check out', s_out: 'Return your key, get the bill',
    t_bfast: 'Breakfast', s_bfast: '06:30–10:30, Rhine Room',
    t_book: 'Book', s_book: 'A table, the spa or a taxi',
    t_ask: 'Ask Hemy', s_ask: 'Wi-Fi, parking, the city',
    say_out: 'Check-out is by 11:00. I am still learning it; the desk can help you now.',
    say_bfast: 'Breakfast is 06:30 to 10:30 in the Rhine Room, ground floor.',
    say_book: 'I am learning bookings. The desk can book a table, the spa or a taxi.',
    say_ask: 'Ask me about Wi-Fi, parking, breakfast or the city.',
    steps: ['Booking', 'ID', 'Form', 'Key'],
    scanH: 'Your passport or ID card, please.',
    scanLead: 'Hold the photo page up to my camera, at the top of my screen.',
    scanNote: 'I read your name, nationality and date of birth for the police form. I keep no image.',
    readH: 'Thank you, Lena.',
    readLead: 'Your details are on the police form. You can check them next.',
    passport: 'Passport', idcard: 'ID card',
    camera: 'My camera',
    booking: '<b>Lena Meier</b><span>Fri 4 to Sun 6 Dec · 2 nights</span>',
    back: 'Back', typeIt: 'Type it in instead', next: 'Continue',
    keyH: 'Welcome, Lena. Room 214 is ready.',
    f_floor: 'Floor', v_floor: '2nd floor. The lift is on your left.',
    f_wifi: 'Wi-Fi', v_wifi: 'Apertus Guest<br>Password <b>rhine-214</b>',
    f_bfast: 'Breakfast', v_bfast: '06:30–10:30, Rhine Room. Included.',
    f_out: 'Checkout', v_out: 'Sunday 6 Dec, by 11:00',
    askMe: 'Ask me something', done: 'Done',
    room: 'Room', kcHotel: 'Hotel Apertus Basel', kcValid: 'Valid until Sun 6 Dec, 11:00', kcType: 'Double, courtyard',
    roomH: "Locked out? Let's get you back in.",
    roomLead: 'Type your room number. I only show it as dots.',
    roomNext: "Then I'll ask a few quick questions about your stay. Nothing new is stored.",
    callNM: 'Call the night manager', del: 'Delete',
    qn: 'Question',
    qLead: "Tap one. Not sure? That's fine too.",
    dk: "I don't know",
    fullH: "You're back in.",
    fullLead: 'Your new key works until checkout. Your old card is now switched off.',
    yourRoom: 'Your room', kcUntil: 'Valid until checkout', kcUntilDay: 'Sun 6 Dec, 11:00',
    humanH: "Let's have a person help you.",
    humanLead: 'Our night manager is in the building and can sort this out.',
    nm: 'Night manager, all night',
    nmNote: 'Free from the lobby phone, or call from your mobile.',
    seat: 'Take a seat. You can wait here with me.',
    toStart: 'Back to start',
    questions: [
      { text: 'When you booked, what time did you plan to arrive?', opts: [['Before 15:00'], ['15:00–18:00'], ['18:00–21:00'], ['After 21:00']] },
      { text: 'What did you take from the minibar tonight?', opts: [['Rivella'], ['Toblerone'], ['Salted peanuts'], ['Beer', 'Feldschlösschen'], ['Basler Läckerli']] },
      { text: 'What did you order at the bar this evening?', opts: [['Aperol Spritz'], ['Gin tonic'], ['Red wine', 'One glass'], ['Espresso'], ['Hot chocolate']] },
    ],
  },
  de: {
    attract: NIGHT ? 'Ich bin Hemy und die ganze Nacht für Sie da. Tippen Sie auf meinen Bildschirm.' : 'Ich bin Hemy, der Assistent des Hotels. Tippen Sie auf meinen Bildschirm.',
    home: NIGHT ? 'Guten Abend.<br>Wie kann ich helfen?' : 'Grüezi.<br>Wie kann ich helfen?',
    homeSay: NIGHT ? 'Ausgesperrt? Ich helfe gleich hier.' : 'Tippen Sie, was Sie brauchen.',
    t_checkin: 'Einchecken', s_checkin: 'Zimmerschlüssel abholen',
    t_lost: 'Schlüssel verloren', s_lost: 'Ausgesperrt? Ich helfe',
    t_out: 'Auschecken', s_out: 'Schlüssel zurück, Rechnung',
    t_bfast: 'Frühstück', s_bfast: '06:30–10:30, Rheinsaal',
    t_book: 'Buchen', s_book: 'Tisch, Spa oder Taxi',
    t_ask: 'Hemy fragen', s_ask: 'WLAN, Parkplatz, die Stadt',
    say_bfast: 'Frühstück gibt es von 06:30 bis 10:30 im Rheinsaal, Erdgeschoss.',
    steps: ['Buchung', 'Ausweis', 'Meldeschein', 'Schlüssel'],
    scanH: 'Ihren Pass oder Ihre ID, bitte.',
    scanLead: 'Halten Sie die Fotoseite vor meine Kamera, oben am Bildschirm.',
    scanNote: 'Ich lese Name, Nationalität und Geburtsdatum für den Meldeschein. Ich speichere kein Bild.',
    passport: 'Pass', idcard: 'Identitätskarte', camera: 'Meine Kamera',
    back: 'Zurück', typeIt: 'Lieber eintippen', next: 'Weiter',
    keyH: 'Willkommen, Lena. Zimmer 214 ist bereit.',
    f_floor: 'Stock', v_floor: '2. Stock. Der Lift ist links.',
    f_wifi: 'WLAN', v_wifi: 'Apertus Guest<br>Passwort <b>rhine-214</b>',
    f_bfast: 'Frühstück', v_bfast: '06:30–10:30, Rheinsaal. Inbegriffen.',
    f_out: 'Abreise', v_out: 'Sonntag, 6. Dez., bis 11:00',
    askMe: 'Etwas fragen', done: 'Fertig',
    room: 'Zimmer', kcValid: 'Gültig bis So 6. Dez., 11:00', kcType: 'Doppel, Innenhof',
    roomH: 'Ausgesperrt? Wir kriegen das hin.',
    roomLead: 'Tippen Sie Ihre Zimmernummer ein. Ich zeige sie nur als Punkte.',
    roomNext: 'Danach stelle ich ein paar kurze Fragen zu Ihrem Aufenthalt. Nichts Neues wird gespeichert.',
    callNM: 'Nachtmanager rufen', del: 'Löschen',
    qn: 'Frage',
    qLead: 'Tippen Sie auf eine Antwort. Unsicher? Kein Problem.',
    dk: 'Ich weiss es nicht',
    fullH: 'Sie kommen wieder rein.',
    fullLead: 'Ihr neuer Schlüssel gilt bis zur Abreise. Die alte Karte ist jetzt gesperrt.',
    yourRoom: 'Ihr Zimmer', kcUntil: 'Gültig bis zur Abreise', kcUntilDay: 'So 6. Dez., 11:00',
    humanH: 'Eine Person hilft Ihnen gleich weiter.',
    humanLead: 'Unser Nachtmanager ist im Haus und regelt das mit Ihnen.',
    nm: 'Nachtmanager, die ganze Nacht',
    nmNote: 'Gratis vom Telefon in der Lobby oder von Ihrem Handy.',
    seat: 'Nehmen Sie Platz. Sie können hier bei mir warten.',
    toStart: 'Zum Start',
    questions: [
      { text: 'Wann wollten Sie bei der Buchung ankommen?', opts: [['Vor 15:00'], ['15:00–18:00'], ['18:00–21:00'], ['Nach 21:00']] },
      { text: 'Was haben Sie heute Abend aus der Minibar genommen?', opts: [['Rivella'], ['Toblerone'], ['Gesalzene Erdnüsse'], ['Bier', 'Feldschlösschen'], ['Basler Läckerli']] },
      { text: 'Was haben Sie heute Abend an der Bar bestellt?', opts: [['Aperol Spritz'], ['Gin Tonic'], ['Rotwein', 'Ein Glas'], ['Espresso'], ['Heisse Schokolade']] },
    ],
  },
};
const t = (k) => (S[LANG] && S[LANG][k] !== undefined ? S[LANG][k] : S.en[k]);

// ---------- glyphs (drawn for Hemy; no emoji, no icon font) ----------
const G = {
  card: '<svg viewBox="0 0 64 64"><rect x="7" y="15" width="50" height="34" rx="7"/><path d="M16 39h14"/><circle cx="45" cy="27" r="4"/></svg>',
  door: '<svg viewBox="0 0 64 64"><path d="M18 57V10a3 3 0 0 1 3-3h22a3 3 0 0 1 3 3v47"/><path d="M11 57h42"/><circle cx="38" cy="34" r="2.6"/></svg>',
  out: '<svg viewBox="0 0 64 64"><path d="M30 9H14v46h16"/><path d="M28 32h28M47 23l9 9-9 9"/></svg>',
  cup: '<svg viewBox="0 0 64 64"><path d="M10 27h34v9a15 15 0 0 1-15 15h-4a15 15 0 0 1-15-15z"/><path d="M44 31h4a7 7 0 0 1 0 14h-6"/><path d="M21 10v8M32 10v8"/></svg>',
  bell: '<svg viewBox="0 0 64 64"><path d="M8 48h48"/><path d="M13 48a19 19 0 0 1 38 0"/><path d="M32 29v-8M26 21h12"/></svg>',
  talk: '<svg viewBox="0 0 64 64"><path d="M10 13h44v30H31l-11 10V43H10z"/><path d="M21 28h.01M32 28h.01M43 28h.01"/></svg>',
  check: '<svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
  up: '<svg viewBox="0 0 24 24"><path d="M12 20V5M5.5 11.5L12 5l6.5 6.5"/></svg>',
  del: '<svg viewBox="0 0 24 24"><path d="M9 5h11v14H9l-6-7z"/><path d="M12 9.5l5 5M17 9.5l-5 5"/></svg>',
  phone: '<svg viewBox="0 0 48 48"><path d="M14 6h8l3 9-5 3a24 24 0 0 0 10 10l3-5 9 3v8a4 4 0 0 1-4 4C21 38 10 27 10 10a4 4 0 0 1 4-4z"/></svg>',
  back: '<svg viewBox="0 0 24 24"><path d="M19 12H5M11 5.5L4.5 12 11 18.5"/></svg>',
};

// ---------- screens ----------
const tileSet = () => {
  const checkin = `<button class="tile big ${NIGHT ? 'card' : 'accent'}" data-go="checkin-scan" data-in><span><b>${t('t_checkin')}</b><small>${t('s_checkin')}</small></span>${G.card}</button>`;
  const lost = `<button class="tile big ${NIGHT ? 'accent' : 'card'}" data-go="lostkey-room" data-in><span><b>${t('t_lost')}</b><small>${t('s_lost')}</small></span>${G.door}</button>`;
  // At night the lock-out is the likely reason to come to Hemy: it moves first and takes the accent.
  return (NIGHT ? lost + checkin : checkin + lost) +
    `<button class="tile" data-say="say_out" data-in><span><b>${t('t_out')}</b><small>${t('s_out')}</small></span>${G.out}</button>` +
    `<button class="tile" data-say="say_bfast" data-in><span><b>${t('t_bfast')}</b><small>${t('s_bfast')}</small></span>${G.cup}</button>` +
    `<button class="tile" data-say="say_book" data-in><span><b>${t('t_book')}</b><small>${t('s_book')}</small></span>${G.bell}</button>` +
    `<button class="tile" data-say="say_ask" data-in><span><b>${t('t_ask')}</b><small>${t('s_ask')}</small></span>${G.talk}</button>`;
};
const clock = () => (Q.get('time') ? (NIGHT ? '23:41' : '15:40') : new Date().toTimeString().slice(0, 5));
const steps = (now) => `<ol class="steps" data-in>${t('steps').map((s, i) => `<li class="${i < now ? 'done' : i === now ? 'now' : ''}">${i < now ? G.check : ''}${s}</li>`).join('')}</ol>`;
const keycard = (lost) => `
  <div class="keycard">
    <div class="kc-top"><span>${t('kcHotel')}</span><span class="kc-mark"><i></i><i></i></span></div>
    <div>${lost
      ? `<span class="kc-label">${t('yourRoom')}</span><div class="kc-dots"><i></i><i></i><i></i></div>`
      : `<span class="kc-label">${t('room')}</span><div class="kc-num"><span class="d">2</span><span class="d">1</span><span class="d">4</span></div>`}</div>
    <div class="kc-foot"><span>${lost ? t('kcUntil') : t('kcValid')}</span><span>${lost ? t('kcUntilDay') : t('kcType')}</span></div>
    <div class="shine"></div>
  </div>`;

const T = {
  attract: () => `
    <section class="screen attract">
      <div class="face-slot"></div>
      <div class="foot">
        <div class="greet-line" data-in><span class="greet">${t('greet')[0]}</span></div>
        <p class="lead" data-in>${t('attract')}</p>
      </div>
      <div class="langs-line" data-in>${S.en.langsLine}</div>
    </section>`,
  home: () => `
    <section class="screen split home">
      <div class="col">
        <div class="hotel" data-in><span>${t('hotel')}</span><span>${clock()}</span></div>
        <div class="face-slot l"></div>
        <h1 class="h" data-in>${t('home')}</h1>
        <p class="say" data-in>${t('homeSay')}</p>
        <div class="grow"></div>
        <div class="langs" data-in>${[['en', 'English'], ['de', 'Deutsch'], ['fr', 'Français'], ['it', 'Italiano']].map(([c, n]) => `<button data-lang="${c}" aria-pressed="${c === LANG}">${n}</button>`).join('')}</div>
      </div>
      <div class="tiles">${tileSet()}</div>
    </section>`,
  'checkin-scan': () => `
    <section class="screen split scan">
      <div class="col">
        <div class="face-slot s"></div>
        ${steps(1)}
        <h1 class="h when-scan" data-in>${t('scanH')}</h1>
        <p class="lead when-scan" data-in>${t('scanLead')}</p>
        <h1 class="h when-read">${t('readH')}</h1>
        <p class="lead when-read">${t('readLead')}</p>
        <div class="grow"></div>
        <p class="note" data-in>${t('scanNote')}</p>
        <div class="grow"></div>
        <div class="actions when-scan" data-in><button class="btn" data-go="home">${G.back}${t('back')}</button><button class="btn">${t('typeIt')}</button></div>
        <div class="actions when-read"><button class="btn" data-go="home">${G.back}${t('back')}</button><button class="btn primary" data-go="checkin-key">${t('next')}</button></div>
      </div>
      <div class="doc-hero">
        <div class="seg" data-in><button aria-pressed="true">${t('passport')}</button><button aria-pressed="false">${t('idcard')}</button></div>
        <div class="doc" data-in>
          <div class="photo"></div>
          <div class="fields"><i style="width:46%"></i><i style="width:78%"></i><i style="width:62%"></i><i style="width:70%"></i><i style="width:38%"></i></div>
          <div class="mrz"><span>${'<i></i>'.repeat(22)}</span><span>${'<i></i>'.repeat(22)}</span></div>
          <div class="beam"></div>
          <div class="check">${G.check}</div>
        </div>
        <div class="booking" data-in>${t('booking')}</div>
      </div>
      <div class="cam when-scan" data-in>${G.up}${t('camera')}</div>
    </section>`,
  'checkin-key': () => `
    <section class="screen split keyscreen">
      <div class="col">
        <div class="face-slot s"></div>
        <h1 class="h" data-in>${t('keyH')}</h1>
        <dl class="facts">
          <dt data-in>${t('f_floor')}</dt><dd data-in>${t('v_floor')}</dd>
          <dt data-in>${t('f_wifi')}</dt><dd data-in>${t('v_wifi')}</dd>
          <dt data-in>${t('f_bfast')}</dt><dd data-in>${t('v_bfast')}</dd>
          <dt data-in>${t('f_out')}</dt><dd data-in>${t('v_out')}</dd>
        </dl>
        <div class="grow"></div>
        <div class="actions" data-in><button class="btn">${t('askMe')}</button><button class="btn primary" data-go="attract">${t('done')}</button></div>
      </div>
      <div class="mint"><div class="well">${keycard(false)}<div class="slotbar"></div></div></div>
    </section>`,
  'lostkey-room': () => `
    <section class="screen split room">
      <div class="col">
        <div class="face-slot s"></div>
        <h1 class="h" data-in style="margin-top:calc(var(--u) * 40)">${t('roomH')}</h1>
        <p class="lead" data-in>${t('roomLead')}</p>
        <div class="grow"></div>
        <p class="note" data-in>${t('roomNext')}</p>
        <div class="grow" style="flex-grow:.35"></div>
        <div class="actions" data-in><button class="btn" data-go="home">${G.back}${t('back')}</button><button class="btn" data-go="lostkey-human">${t('callNM')}</button></div>
      </div>
      <div class="pad">
        <div class="dots" data-in><span class="slotm"><i></i></span><span class="slotm"><i></i></span><span class="slotm"><i></i></span><span class="slotm"><i></i></span></div>
        <div class="keys">${['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((k) => `<button class="key" data-k="${k}" data-in>${k}</button>`).join('')}
          <button class="key del" data-k="del" aria-label="${t('del')}" data-in>${G.del}</button>
          <button class="key" data-k="0" data-in>0</button>
          <button class="key go" data-k="go" data-in>${t('next')}</button></div>
      </div>
    </section>`,
  'lostkey-question': (o) => {
    const n = o.n || 2;
    const q = t('questions')[(n - 1) % 3];
    const pips = [1, 2, 3, 4, 5, 6].map((i) => `<i class="${i < n ? 'done' : i === n ? 'now' : ''}"></i>`).join('');
    return `
    <section class="screen split question">
      <div class="col">
        <div class="face-slot s"></div>
        <div class="progress" data-in><span>${t('qn')} ${n}</span><span class="pips">${pips}</span></div>
        <h1 class="h" data-in>${q.text}</h1>
        <p class="lead" data-in>${t('qLead')}</p>
        <div class="grow"></div>
        <div class="actions" data-in><button class="btn" data-go="lostkey-human">${t('callNM')}</button></div>
      </div>
      <div class="options">${q.opts.map((op, i) => `<button class="opt" data-opt="${i}" data-in><span class="ring"></span><span><b>${op[0]}</b>${op[1] ? `<small>${op[1]}</small>` : ''}</span></button>`).join('')}
        <button class="opt dk" data-opt="dk" data-in><span class="ring"></span><span><b>${t('dk')}</b></span></button></div>
    </section>`;
  },
  'lostkey-full': () => `
    <section class="screen split full">
      <div class="col">
        <div class="face-slot m"></div>
        <h1 class="h" data-in style="margin-top:calc(var(--u) * 28)">${t('fullH')}</h1>
        <p class="lead" data-in>${t('fullLead')}</p>
        <div class="grow"></div>
        <div class="actions" data-in><button class="btn primary" data-go="attract">${t('done')}</button></div>
      </div>
      <div class="mint"><div class="well">${keycard(true)}<div class="slotbar"></div></div></div>
    </section>`,
  'lostkey-human': () => `
    <section class="screen split human">
      <div class="col">
        <div class="face-slot m"></div>
        <h1 class="h" data-in style="margin-top:calc(var(--u) * 28)">${t('humanH')}</h1>
        <p class="lead" data-in>${t('humanLead')}</p>
        <div class="grow"></div>
        <div class="actions" data-in><button class="btn" data-go="attract">${t('toStart')}</button></div>
      </div>
      <div class="call">
        <div class="callcard" data-in>${G.phone}<p class="cc-label">${t('nm')}</p><p class="cc-num">+41 61 555 01 23</p><p class="cc-note">${t('nmNote')}</p></div>
        <p class="seat" data-in>${t('seat')}</p>
      </div>
    </section>`,
};

// ---------- Hemy: gaze, blinks, breathing, moods ----------
let gazeTimer = 0, lastTap = 0, idleGaze = false;
function setGaze(x, y) {
  // a held gaze is a state, not motion: allowed under reduced motion (transitions are off there)
  hemy.style.setProperty('--gx', x.toFixed(3));
  hemy.style.setProperty('--gy', y.toFixed(3));
}
function lookAt(px, py, hold) {
  const f = hemy.getBoundingClientRect();
  const dx = px - (f.left + f.width / 2), dy = py - (f.top + f.height / 2);
  const len = Math.hypot(dx, dy) || 1;
  const k = Math.min(1, len / (Math.min(innerWidth, innerHeight) * 0.3));
  setGaze((dx / len) * k, (dy / len) * k);
  clearTimeout(gazeTimer);
  if (hold !== Infinity) gazeTimer = setTimeout(() => setGaze(0, 0), hold || 1100);
}
function lookAtEl(el, hold) { const r = el.getBoundingClientRect(); lookAt(r.left + r.width / 2, r.top + r.height / 2, hold); }
function setMood(m) { hemy.dataset.mood = m; }
function blink() {
  const slow = hemy.dataset.mood === 'calm';
  $$('.eye', hemy).forEach((e) => e.animate(
    [{ transform: 'scaleY(1)' }, { transform: 'scaleY(.08)', offset: 0.45 }, { transform: 'scaleY(.08)', offset: 0.55 }, { transform: 'scaleY(1)' }],
    { duration: slow ? 460 : 230, easing: 'ease-in-out' }));
}
function blinkLoop() {
  setTimeout(() => {
    if (hemy.dataset.mood !== 'happy') { blink(); if (Math.random() < 0.22) setTimeout(blink, 330); }
    blinkLoop();
  }, (hemy.dataset.mood === 'calm' ? 4200 : 2300) + Math.random() * 3400);
}
function saccadeLoop() {
  setTimeout(() => {
    if (idleGaze && Date.now() - lastTap > 1600) {
      if (Math.random() < 0.35) setGaze(0, 0);
      else setGaze((Math.random() * 2 - 1) * 0.75, (Math.random() * 2 - 1) * 0.5);
    }
    saccadeLoop();
  }, 1300 + Math.random() * 2300);
}
let breath = null;
function startLife() {
  if (REDUCED) return;
  breath = $('.fi', hemy).animate([{ transform: 'scale(1)' }, { transform: 'scale(1.02)' }, { transform: 'scale(1)' }],
    { duration: 4200, iterations: Infinity, easing: 'ease-in-out' });
  blinkLoop();
  saccadeLoop();
  document.addEventListener('pointerdown', (e) => { lastTap = Date.now(); lookAt(e.clientX, e.clientY, 1200); }, true);
}
function hop(px) {
  if (REDUCED) return;
  $('.fb', hemy).animate([{ transform: 'translateY(0)' }, { transform: `translateY(${-px}%)` }, { transform: 'translateY(0)' }],
    { duration: 560, easing: 'cubic-bezier(.34,1.56,.64,1)' });
}
function nod() {
  if (REDUCED) return;
  $('.fb', hemy).animate([{ transform: 'translateY(0)' }, { transform: 'translateY(7%)' }, { transform: 'translateY(0)' }],
    { duration: 380, easing: 'cubic-bezier(.3,.7,.3,1)' });
}

// ---------- face placement: FLIP between slots ----------
function placeFace(animate) {
  const slot = $('.face-slot', stage);
  if (!slot) return;
  const r = slot.getBoundingClientRect();
  const f = hemy.getBoundingClientRect();
  hemy.style.left = r.left + 'px'; hemy.style.top = r.top + 'px';
  hemy.style.width = r.width + 'px'; hemy.style.height = r.height + 'px';
  if (animate && !REDUCED && f.width > 0) {
    const s = f.width / r.width;
    hemy.animate([{ transform: `translate(${f.left - r.left}px,${f.top - r.top}px) scale(${s})` }, { transform: 'translate(0,0) scale(1)' }],
      { duration: 700, easing: 'cubic-bezier(.65,0,.35,1)' });
  }
}
addEventListener('resize', () => placeFace(false));

// ---------- navigation ----------
let timers = [];
const later = (fn, ms) => { timers.push(setTimeout(fn, ms)); };
let current = '';
async function go(name, opts) {
  opts = opts || {};
  const old = $('.screen', stage);
  timers.forEach(clearTimeout); timers = [];
  if (old) {
    if (!REDUCED) await old.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: `translateY(${-24 * U()}px)` }],
      { duration: 200, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards' }).finished;
    old.remove();
  }
  const tpl = document.createElement('template');
  tpl.innerHTML = T[name](opts).trim();
  const sec = tpl.content.firstElementChild;
  stage.appendChild(sec);
  current = name;
  idleGaze = name === 'attract' || name === 'home';
  setGaze(0, 0);
  placeFace(!!old);
  enter(sec);
  (SETUP[name] || (() => {}))(sec, opts);
  const qs = new URLSearchParams({ screen: name, time: TIME, lang: LANG });
  if (STILL) qs.set('still', '1');
  history.replaceState(null, '', '?' + qs.toString());
}
function enter(sec) {
  if (REDUCED) return;
  const d = 36 * U();
  $$('[data-in]', sec).forEach((el, i) => el.animate([{ opacity: 0, transform: `translateY(${d}px)` }, { opacity: 1, transform: 'none' }],
    { duration: 520, delay: 120 + Math.min(i, 12) * 55, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' }));
}
function press(el) {
  if (REDUCED || !el) return;
  el.animate([{ transform: 'scale(1)' }, { transform: 'scale(.96)' }, { transform: 'scale(1)' }], { duration: 240, easing: 'cubic-bezier(.3,.7,.3,1)' });
}

// key card being minted: rises out of the slot, settles, shine sweeps, digits roll in, Hemy is happy
function mint(sec, onDone) {
  const card = $('.keycard', sec);
  if (REDUCED) { onDone(); return; }
  card.animate([{ transform: 'translateY(118%)' }, { transform: 'translateY(-5%)', offset: 0.72 }, { transform: 'translateY(0)' }],
    { duration: 1000, delay: 260, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' });
  $('.shine', card).animate([{ transform: 'translateX(-120%) skewX(-14deg)', opacity: 0 }, { opacity: 0.9, offset: 0.4 }, { transform: 'translateX(330%) skewX(-14deg)', opacity: 0 }],
    { duration: 1100, delay: 1150, easing: 'cubic-bezier(.45,0,.25,1)' });
  $$('.kc-num .d, .kc-dots i', card).forEach((d, i) => d.animate(
    [{ transform: 'translateY(105%)', opacity: 0 }, { transform: 'none', opacity: 1 }],
    { duration: 460, delay: 900 + i * 110, easing: 'cubic-bezier(.2,.9,.3,1.25)', fill: 'backwards' }));
  later(onDone, 1250);
}

const SETUP = {
  attract(sec) {
    setMood('idle');
    const el = $('.greet', sec), words = t('greet');
    let i = 0;
    if (!REDUCED) {
      const cycle = async () => {
        i = (i + 1) % words.length;
        await el.animate([{ transform: 'translateY(0)', opacity: 1 }, { transform: 'translateY(-55%)', opacity: 0 }], { duration: 280, easing: 'cubic-bezier(.4,0,1,1)', fill: 'forwards' }).finished;
        el.textContent = words[i];
        el.animate([{ transform: 'translateY(55%)', opacity: 0 }, { transform: 'translateY(0)', opacity: 1 }], { duration: 520, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'forwards' });
        later(cycle, 2900);
      };
      later(cycle, 2900);
    }
    sec.addEventListener('click', (e) => {
      setMood('happy'); hop(8);
      later(() => { setMood('idle'); go('home'); }, REDUCED ? 0 : 520);
    }, { once: true });
  },
  home(sec) {
    setMood('idle');
    const say = $('.say', sec);
    sec.addEventListener('click', (e) => {
      const lb = e.target.closest('[data-lang]');
      if (lb) { LANG = lb.dataset.lang; root.lang = LANG; go('home'); return; }
      const tile = e.target.closest('[data-say]');
      if (!tile) return;
      press(tile); nod();
      say.textContent = t(tile.dataset.say);
      if (!REDUCED) say.animate([{ opacity: 0, transform: `translateY(${16 * U()}px)` }, { opacity: 1, transform: 'none' }], { duration: 360, easing: 'cubic-bezier(.2,.8,.2,1)' });
    });
  },
  'checkin-scan'(sec) {
    setMood('attentive');
    const cam = $('.cam', sec), beam = $('.beam', sec), doc = $('.doc', sec);
    // Hemy looks up at the camera while the guest holds the document there
    later(() => lookAtEl(cam, Infinity), REDUCED ? 0 : 750);
    let loop = null;
    const h = doc.getBoundingClientRect().height - beam.getBoundingClientRect().height;
    if (REDUCED) beam.style.transform = `translateY(${Math.round(h * 0.42)}px)`;
    else loop = beam.animate([{ transform: 'translateY(0)' }, { transform: `translateY(${h}px)` }], { duration: 1500, direction: 'alternate', iterations: Infinity, easing: 'cubic-bezier(.45,0,.55,1)' });
    const read = () => {
      if (sec.classList.contains('read')) return;
      if (loop) loop.cancel();
      sec.classList.add('read');
      setGaze(0, 0); setMood('happy'); hop(6);
      later(() => setMood('attentive'), 1300);
      if (!REDUCED) {
        $('.check', sec).animate([{ transform: 'scale(.2)', opacity: 0 }, { transform: 'scale(1)', opacity: 1 }], { duration: 480, easing: 'cubic-bezier(.34,1.56,.64,1)' });
        $$('.when-read', sec).forEach((el, i) => el.animate([{ opacity: 0, transform: `translateY(${28 * U()}px)` }, { opacity: 1, transform: 'none' }], { duration: 480, delay: i * 70, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' }));
      }
    };
    if (Q.get('state') === 'read' && current === 'checkin-scan' && !sec.dataset.seen) read();
    sec.dataset.seen = '1';
    doc.addEventListener('click', read);
    if (!STILL) later(read, 4200);
  },
  'checkin-key'(sec) {
    setMood('attentive');
    mint(sec, () => { setMood('happy'); hop(9); });
  },
  'lostkey-room'(sec, o) {
    setMood('attentive');
    let digits = o.fresh ? '' : '214'; // opened directly: show three digits typed
    const slots = $$('.slotm', sec), goKey = $('.key.go', sec);
    const show = (pop) => {
      slots.forEach((s, i) => s.classList.toggle('on', i < digits.length));
      goKey.setAttribute('aria-disabled', digits.length < 3 ? 'true' : 'false');
      if (pop != null && !REDUCED) $('i', slots[pop]).animate([{ transform: 'scale(0)' }, { transform: 'scale(1.2)', offset: 0.6 }, { transform: 'scale(1)' }], { duration: 300, easing: 'cubic-bezier(.2,.8,.2,1)' });
    };
    show(null);
    $('.keys', sec).addEventListener('click', (e) => {
      const k = e.target.closest('.key');
      if (!k) return;
      press(k);
      const v = k.dataset.k;
      if (v === 'del') { digits = digits.slice(0, -1); show(null); }
      else if (v === 'go') { if (digits.length >= 3) { nod(); later(() => go('lostkey-question', { n: 1 }), 260); } }
      else if (digits.length < 4) { digits += v; show(digits.length - 1); }
    });
  },
  'lostkey-question'(sec, o) {
    setMood('attentive');
    const n = o.n || 2;
    $('.options', sec).addEventListener('click', (e) => {
      const b = e.target.closest('.opt');
      if (!b || sec.dataset.busy) return;
      sec.dataset.busy = '1';
      b.classList.add('picked'); press(b); nod();
      // identical for every answer: the screen never shows right or wrong
      later(() => (n >= 3 ? go('lostkey-full') : go('lostkey-question', { n: n + 1 })), REDUCED ? 0 : 420);
    });
  },
  'lostkey-full'(sec) {
    setMood('attentive');
    mint(sec, () => { setMood('happy'); hop(10); });
  },
  'lostkey-human'() {
    setMood('calm');
    // Hemy looks at the number it is handing over, softly; slow breath, slow blinks
    later(() => lookAtEl($('.callcard', stage), Infinity), REDUCED ? 0 : 800);
    if (breath) breath.playbackRate = 0.6;
  },
};

stage.addEventListener('click', (e) => {
  const g = e.target.closest('[data-go]');
  if (!g) return;
  press(g);
  if (breath && g.dataset.go !== 'lostkey-human') breath.playbackRate = 1;
  go(g.dataset.go, g.dataset.go === 'lostkey-room' ? { fresh: true } : g.dataset.go === 'lostkey-question' ? { n: 1 } : {});
});

const first = T[Q.get('screen')] ? Q.get('screen') : 'attract';
(document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(() => {
  go(first, {});
  startLife();
  document.body.dataset.ready = '1';
});
