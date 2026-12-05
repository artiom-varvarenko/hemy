// Hemy kiosk: an in-page fake API (?mock=1) covering every state, so every screen can be shot without the backend.
// Same shapes as docs/CONTRACT.md section 8. Synthetic people only.
// Lost key in the mock: room 214 -> FULL after 3 answers, 215 -> LIMITED after 6, any other room -> HUMAN after 4.
// Free text: a matching option label -> "Did you mean"; "manager" or "open" -> HUMAN (lowered); anything else -> retry.
// The night call (docs/night/NIGHT-CALL.md): every HUMAN result and every hand-over carries "help" with a call id, and
// GET /api/lostkey/call/<id> plays the manager. &call=key (default) | coming | seen | none | fail;
// &callat=MS: the manager acts after MS (default 6000; "seen" at half of it); &wait=S: wait_s (default 60);
// &nocall=1: a server without the night call (no "help", night_call false).
// Wave 2 (docs/night/WAVE2.md): health says voice_answers (not with &novoice=1) and open_answers "shadow" (with &open=1).
// POST /api/lostkey/{sid}/spoken: heard for a transcript naming an option label (or "don't know"), none otherwise,
// taps_only from the 2nd failure on a question; "manager" ends the session (HUMAN). POST /api/lostkey/room-heard: the
// digits in the text. Ask: "start": "lost_key" for "lost my key" (not for "found"). /open and /open-answer as 5.2.
// The voice object is a fake with voice.js's events: &mockvoice=<transcript>|silence|offline|denied|nomic|nodevice|busy|nohealth,
// several turns separated by ";" (the last one repeats); tests may push turns into window.__hemyMockVoice.queue.
// 5 Dec (the testers' fixes): /api/catalog says room_digits_max (3, or &roomdigits=N; &nocatalog=1: no field) and
// request_day (not with &noday=1); /api/assistant/request takes day = "YYYY-MM-DD" (today up to six days ahead on the
// mock's clock, 4 Dec); /api/health says speak "on" with &speak=1 ("off" otherwise); the fake voice's health says
// tts_ok (not with &notts=1) and its speak() records the line in window.__hemyMockVoice.spoken (it "plays" for
// &speakms=MS, default 1500); start(o) records o in .startOpts. Ask (the contract of the new Ask view): history,
// via, heard_lang are taken (window.__hemyMock.log keeps them); the answer carries lang (the language the question
// is written in, by a few marker words; else the screen's) and end: true with a goodbye for closing words.

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const LI = { en: 0, de: 1, fr: 2, it: 3 };
const pick = (row, lang) => (Array.isArray(row) ? row[LI[lang] || 0] : row);

const DK = ['I don’t know', 'Ich weiss es nicht', 'Je ne sais pas', 'Non lo so'];
// wave 2 texts of the server (WAVE2.md 3.2, 4.1, 5.3), for the mock only
const HEARD = ['I understood: “{label}”.', 'Ich habe verstanden: „{label}“.', 'J\'ai compris : « {label} ».', 'Ho capito: «{label}».'];
const HEARD_NONE = ['Sorry, I didn\'t catch that. Please say it again or tap your answer.', 'Entschuldigung, das habe ich nicht verstanden. Bitte sagen Sie es nochmals oder tippen Sie auf Ihre Antwort.',
  'Pardon, je n\'ai pas compris. Veuillez le redire ou toucher votre réponse.', 'Mi scusi, non ho capito. Lo ripeta, per favore, o tocchi la Sua risposta.'];
const HEARD_TAPS = ['Sorry, I still didn\'t understand. Please tap your answer.', 'Entschuldigung, ich habe es wieder nicht verstanden. Bitte tippen Sie auf Ihre Antwort.',
  'Pardon, je n\'ai toujours pas compris. Veuillez toucher votre réponse.', 'Mi scusi, non ho ancora capito. Tocchi la Sua risposta, per favore.'];
const LOSTKEY_TAP = ['I can let you back into your room: tap “Lost key” on the start screen and answer a few questions about your stay.',
  'Ich kann Sie wieder ins Zimmer lassen: Tippen Sie auf dem Startbildschirm auf «Schlüssel verloren» und beantworten Sie ein paar Fragen zu Ihrem Aufenthalt.',
  'Je peux vous laisser rentrer dans votre chambre : touchez « Clé perdue » sur l’écran d’accueil et répondez à quelques questions sur votre séjour.',
  'Posso farLa rientrare in camera: tocchi «Chiave persa» nella schermata iniziale e risponda ad alcune domande sul Suo soggiorno.'];
const OPEN_Q = { bar: ['What did you order at our bar?', 'Was haben Sie an unserer Bar bestellt?', 'Qu\'avez-vous commandé à notre bar ?', 'Che cosa ha ordinato al nostro bar?'],
  restaurant: ['What did you eat in our restaurant?', 'Was haben Sie in unserem Restaurant gegessen?', 'Qu\'avez-vous mangé dans notre restaurant ?', 'Che cosa ha mangiato nel nostro ristorante?'] };
const OPEN_THANKS = ['Thank you. This helps us test Hemy.', 'Danke. Das hilft uns, Hemy zu testen.', 'Merci. Cela nous aide à tester Hemy.', 'Grazie. Ci aiuta a testare Hemy.'];

// what a guest types on the ask screen in the screenshots, in the screen's language
const PRESET = {
  answer: ['When and where is breakfast?', 'Wann und wo gibt es Frühstück?', 'Où et quand est servi le petit-déjeuner ?', 'Dove e quando c’è la colazione?'],
  action: ['Can I check out later?', 'Kann ich später auschecken?', 'Puis-je partir plus tard ?', 'Posso fare il check-out più tardi?'],
};
const QUESTIONS = [
  { family: 'minibar', text: ['Which of these did you take from the minibar in your room?', 'Was davon haben Sie aus der Minibar in Ihrem Zimmer genommen?', 'Qu’avez-vous pris dans le minibar de votre chambre ?', 'Che cosa ha preso dal minibar della Sua camera?'],
    options: [['Toblerone', 'Toblerone', 'Toblerone', 'Toblerone'], ['Rivella', 'Rivella', 'Rivella', 'Rivella'], ['Salted peanuts', 'Gesalzene Erdnüsse', 'Cacahuètes salées', 'Arachidi salate'],
      ['Beer (Feldschlösschen)', 'Bier (Feldschlösschen)', 'Bière (Feldschlösschen)', 'Birra (Feldschlösschen)'], ['Mineral water', 'Mineralwasser', 'Eau minérale', 'Acqua minerale']] },
  { family: 'bar', text: ['What did you order at our bar this evening?', 'Was haben Sie heute Abend an unserer Bar bestellt?', 'Qu’avez-vous commandé à notre bar ce soir ?', 'Che cosa ha ordinato al nostro bar stasera?'],
    options: [['Aperol Spritz', 'Aperol Spritz', 'Aperol Spritz', 'Aperol Spritz'], ['Glass of red wine', 'Glas Rotwein', 'Verre de vin rouge', 'Bicchiere di vino rosso'], ['Gin tonic', 'Gin Tonic', 'Gin tonic', 'Gin tonic'],
      ['Beer', 'Bier', 'Bière', 'Birra'], ['Hot chocolate', 'Heisse Schokolade', 'Chocolat chaud', 'Cioccolata calda']] },
  { family: 'hemy_chat', text: ['When you checked in, what did you ask me about?', 'Wonach haben Sie mich beim Einchecken gefragt?', 'À votre arrivée, sur quoi m’avez-vous posé une question ?', 'Al check-in, su che cosa mi ha fatto una domanda?'],
    options: [['Breakfast', 'Frühstück', 'Petit-déjeuner', 'Colazione'], ['Parking', 'Parkplatz', 'Parking', 'Parcheggio'], ['Wi-Fi', 'WLAN', 'Wi-Fi', 'Wi-Fi'],
      ['Late check-out', 'Später auschecken', 'Départ tardif', 'Check-out posticipato'], ['The gym and spa', 'Fitness und Spa', 'Salle de sport et spa', 'Palestra e spa']] },
  { family: 'booking', text: ['How did you book your stay with us?', 'Wie haben Sie Ihren Aufenthalt bei uns gebucht?', 'Comment avez-vous réservé votre séjour chez nous ?', 'Come ha prenotato il Suo soggiorno da noi?'],
    options: [['Hotel website', 'Website des Hotels', 'Site de l’hôtel', 'Sito dell’hotel'], ['Booking.com', 'Booking.com', 'Booking.com', 'Booking.com'], ['Expedia', 'Expedia', 'Expedia', 'Expedia'], ['By phone', 'Per Telefon', 'Par téléphone', 'Per telefono']] },
  { family: 'requests', text: ['Which of these did you ask us for during your stay?', 'Worum haben Sie uns während Ihres Aufenthalts gebeten?', 'Que nous avez-vous demandé pendant votre séjour ?', 'Che cosa ci ha chiesto durante il soggiorno?'],
    options: [['A wake-up call', 'Einen Weckruf', 'Un réveil', 'Una sveglia'], ['Extra towels', 'Zusätzliche Handtücher', 'Des serviettes en plus', 'Asciugamani in più'], ['A taxi', 'Ein Taxi', 'Un taxi', 'Un taxi'],
      ['Luggage storage', 'Gepäckaufbewahrung', 'Garde des bagages', 'Deposito bagagli'], ['An iron', 'Ein Bügeleisen', 'Un fer à repasser', 'Un ferro da stiro']] },
  { family: 'booking', text: ['When you booked, at what time did you say you would arrive?', 'Um welche Zeit wollten Sie laut Buchung ankommen?', 'Lors de la réservation, à quelle heure pensiez-vous arriver ?', 'Quando ha prenotato, a che ora pensava di arrivare?'],
    options: [['before 15:00', 'vor 15:00', 'avant 15:00', 'prima delle 15:00'], ['15:00–18:00', '15:00–18:00', '15:00–18:00', '15:00–18:00'], ['18:00–21:00', '18:00–21:00', '18:00–21:00', '18:00–21:00'], ['after 21:00', 'nach 21:00', 'après 21:00', 'dopo le 21:00']] },
];
const GREETING = ['Good evening. I’m sorry about your key. I’ll ask a few short questions about your stay, then I can help.',
  'Guten Abend. Das mit Ihrem Schlüssel tut mir leid. Ich stelle ein paar kurze Fragen zu Ihrem Aufenthalt.',
  'Bonsoir. Désolé pour votre clé. Je vous pose quelques questions sur votre séjour, puis je vous aide.',
  'Buonasera. Mi dispiace per la chiave. Le faccio alcune domande sul soggiorno, poi La aiuto.'];
const RETRY = ['Sorry, I did not quite understand. Please tap one of the answers.', 'Entschuldigung, das habe ich nicht ganz verstanden. Bitte tippen Sie auf eine der Antworten.',
  'Pardon, je n’ai pas bien compris. Veuillez toucher l’une des réponses.', 'Mi scusi, non ho capito bene. Tocchi una delle risposte, per favore.'];
const CONFIRM = ['Did you mean “{label}”?', 'Meinten Sie „{label}“?', 'Vouliez-vous dire « {label} » ?', 'Intendeva «{label}»?'];
const TITLE = { FULL: ['Your key is ready', 'Ihr Schlüssel ist bereit', 'Votre clé est prête', 'La Sua chiave è pronta'],
  LIMITED: ['Your key is ready for tonight', 'Ihr Schlüssel ist für heute Nacht bereit', 'Votre clé est prête pour cette nuit', 'La Sua chiave è pronta per questa notte'],
  HUMAN: ['Our manager will help you', 'Unsere Hotelleitung hilft Ihnen', 'Notre responsable va vous aider', 'Il nostro responsabile La aiuterà'] };
const MSG = { FULL: ['Thank you. Your new key card for room {room} is ready. It works until Sunday 6 December, 11:00. Good night!', 'Vielen Dank. Ihre neue Schlüsselkarte für Zimmer {room} ist bereit. Sie gilt bis Sonntag, 6. Dezember, 11:00. Gute Nacht!',
  'Merci. Votre nouvelle carte-clé pour la chambre {room} est prête. Elle est valable jusqu’au dimanche 6 décembre, 11:00. Bonne nuit !', 'Grazie. La Sua nuova chiave per la camera {room} è pronta. È valida fino a domenica 6 dicembre, 11:00. Buona notte!'],
  LIMITED: ['Thank you. Your key card for room {room} works until 07:00. We sent a short message to the e-mail of your booking.', 'Vielen Dank. Ihre Schlüsselkarte für Zimmer {room} gilt bis 07:00. Wir haben eine kurze Nachricht an die E-Mail Ihrer Buchung geschickt.',
    'Merci. Votre carte-clé pour la chambre {room} est valable jusqu’à 07:00. Nous avons envoyé un court message à l’e-mail de votre réservation.', 'Grazie. La Sua chiave per la camera {room} è valida fino alle 07:00. Abbiamo inviato un breve messaggio all’e-mail della prenotazione.'] };
const ANSWERS = {
  breakfast: ['Breakfast is in the Rheinsaal on the ground floor: weekdays 06:30–10:00, weekends 07:00–11:00. A Swiss buffet with Birchermüesli, Zopf and Basler Läckerli.',
    'Das Frühstück gibt es im Rheinsaal im Erdgeschoss: werktags 06:30–10:00, am Wochenende 07:00–11:00. Ein Schweizer Buffet mit Birchermüesli, Zopf und Basler Läckerli.',
    'Le petit-déjeuner est servi au Rheinsaal, au rez-de-chaussée : en semaine 06:30–10:00, le week-end 07:00–11:00. Un buffet suisse avec Birchermüesli, tresse et Läckerli.',
    'La colazione è nel Rheinsaal al piano terra: feriali 06:30–10:00, fine settimana 07:00–11:00. Un buffet svizzero con Birchermüesli, treccia e Läckerli.'],
  wifi: ['The Wi-Fi is Apertus-Guest, password Rhein2026. It is free in the whole hotel, with no login page.', 'Das WLAN heisst Apertus-Guest, Passwort Rhein2026. Es ist im ganzen Hotel gratis, ohne Anmeldeseite.',
    'Le Wi-Fi s’appelle Apertus-Guest, mot de passe Rhein2026. Il est gratuit dans tout l’hôtel.', 'Il Wi-Fi è Apertus-Guest, password Rhein2026. È gratuito in tutto l’hotel.'],
  taxi: ['I can order a taxi for you; it usually arrives in about 10 minutes.', 'Ich kann Ihnen ein Taxi bestellen; es kommt meist in etwa 10 Minuten.', 'Je peux vous commander un taxi ; il arrive en général en 10 minutes environ.', 'Posso chiamarLe un taxi; di solito arriva in circa 10 minuti.'],
  late: ['Late check-out is possible until 13:00 for CHF 30, or until 15:00 for CHF 60, if the room is free.', 'Späteres Auschecken ist bis 13:00 für CHF 30 oder bis 15:00 für CHF 60 möglich, wenn das Zimmer frei ist.',
    'Le départ tardif est possible jusqu’à 13:00 pour CHF 30, ou 15:00 pour CHF 60, si la chambre est libre.', 'Il check-out posticipato è possibile fino alle 13:00 per CHF 30, o alle 15:00 per CHF 60, se la camera è libera.'],
  other: ['The reception can help with that: it is staffed 06:30–23:00, and the manager is on call after that.', 'Dabei hilft Ihnen die Rezeption: sie ist 06:30–23:00 besetzt, danach ist die Hotelleitung erreichbar.',
    'La réception peut vous aider : elle est ouverte 06:30–23:00, ensuite le responsable est joignable.', 'La reception può aiutarLa: è aperta 06:30–23:00, poi è reperibile il responsabile.'],
};
const REQ = { wake_up: ['Your wake-up call is booked for {detail}.', 'Ihr Weckruf ist für {detail} gebucht.', 'Votre appel de réveil est prévu à {detail}.', 'La Sua sveglia telefonica è prenotata per le {detail}.'],
  taxi: ['Your taxi is booked ({detail}).', 'Ihr Taxi ist bestellt ({detail}).', 'Votre taxi est réservé ({detail}).', 'Il Suo taxi è prenotato ({detail}).'],
  table_booking: ['Your table is reserved for {detail}.', 'Ihr Tisch ist für {detail} reserviert.', 'Votre table est réservée pour {detail}.', 'Il Suo tavolo è prenotato per le {detail}.'],
  spa_booking: ['Your spa time is booked for {detail}.', 'Ihr Spa-Termin ist für {detail} gebucht.', 'Votre créneau au spa est réservé pour {detail}.', 'Il Suo turno alla spa è prenotato per le {detail}.'],
  late_checkout: ['Late check-out is noted until {detail}.', 'Späteres Auschecken ist bis {detail} vermerkt.', 'Le départ tardif est noté jusqu’à {detail}.', 'Il check-out posticipato è annotato fino alle {detail}.'] };
const WHERE = ['Rheinsaal, ground floor', 'Rheinsaal, Erdgeschoss', 'Rheinsaal, rez-de-chaussée', 'Rheinsaal, piano terra'];
// Ask: closing words end the conversation without a model (R5); the goodbye in the language of the words
const BYE = { en: 'Thank you, goodbye. I am here if you need me.', de: 'Danke und auf Wiedersehen. Ich bin hier, wenn Sie mich brauchen.',
  fr: 'Merci, au revoir. Je suis là si vous avez besoin de moi.', it: 'Grazie, arrivederci. Sono qui se ha bisogno di me.' };
const CLOSING = /^(?:(?:ok(?:ay)?|thanks?|thank you|danke(?: schön)?|merci(?: beaucoup)?|grazie(?: mille)?)[\s,.!]*)?(?:finish(?:ed)?|that'?s all|bye|goodbye|good bye|stop|end|done|no thanks|tschüss|tschuss|ciao|adieu|auf wiedersehen|fertig|das wars?|das war'?s|au revoir|c'?est tout|termin[eé]|arrivederci|basta|è tutto|e tutto|fine)?[\s.!]*$/i;
// B2 (addendum): "I don't want to answer", "is there another way?", "why do you ask?" (the mock's few words only)
const TWO_WAYS_RE = /(don'?t want to answer|no questions|another way|other way|why do you ask|keine fragen|anderen weg|pas de questions|autre moyen|nessuna domanda|altro modo)/;
const TWO_WAYS_ASK = ['There are two ways back into your room: answer a few questions about your stay, or the manager comes to you.',
  'Es gibt zwei Wege zurück in Ihr Zimmer: ein paar Fragen zu Ihrem Aufenthalt beantworten, oder die Hotelleitung kommt zu Ihnen.',
  'Il y a deux façons de retrouver votre chambre : répondre à quelques questions sur votre séjour, ou le responsable vient vous voir.',
  'Ci sono due modi per rientrare in camera: rispondere ad alcune domande sul Suo soggiorno, oppure viene il responsabile.'];
const TWO_WAYS_LK = ['There are only two ways: answer these few questions, or the manager comes to you.',
  'Es gibt nur zwei Wege: diese paar Fragen beantworten, oder die Hotelleitung kommt zu Ihnen.',
  'Il n’y a que deux façons : répondre à ces quelques questions, ou le responsable vient vous voir.',
  'Ci sono solo due modi: rispondere a queste poche domande, oppure viene il responsabile.'];
function langOf(text, fallback) {
  const q = ' ' + fold(text).replace(/[^a-z' ]/g, ' ') + ' ';
  if (/ (ich|wie|wo|ist|das|der|die|mein|meine|nicht|danke|bitte|fertig|tschuss|gibt) /.test(q)) return 'de';
  if (/ (je|est|le|la|les|mon|ma|merci|ou|quand|c'est|au revoir) /.test(q)) return 'fr';
  if (/ (il|la|dove|quando|grazie|mio|mia|non|arrivederci|basta|e tutto) /.test(q)) return 'it';
  if (/ (the|what|where|when|is|my|i|how|thanks|bye|please) /.test(q)) return 'en';
  return fallback;
}
const BOOKINGS = [
  { booking_ref: 'HA7Q2K', name: 'L. Meier', first: 'Lena', last: 'Meier', arrival: '2026-12-04', departure: '2026-12-06', nights: 2, room_type: 'Double, courtyard', adults: 1, children: 0, breakfast: true, nat: 'CHE', born: '1988-03-12' },
  { booking_ref: 'HACCJF', name: 'L. Weber', first: 'Léa', last: 'Weber', arrival: '2026-12-04', departure: '2026-12-05', nights: 1, room_type: 'Single, courtyard', adults: 1, children: 0, breakfast: false, nat: 'FRA', born: '1991-07-02' },
  { booking_ref: 'HALQEY', name: 'C. Weber', first: 'Chiara', last: 'Weber', arrival: '2026-12-04', departure: '2026-12-07', nights: 3, room_type: 'Superior double, Rhine view', adults: 2, children: 0, breakfast: true, nat: 'ITA', born: '1979-11-23' },
];
const fold = (s) => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
const fill = (s, slots) => s.replace(/\{(\w+)\}/g, (m, k) => (slots[k] !== undefined ? slots[k] : ''));
function err(status, code, message) { const e = new Error(message); e.status = status; e.data = { error: code, message }; return e; }

export function createMock(P) {
  const lat = P && P.has('fast') ? 30 : 260;
  const sessions = {};
  const checkins = {};
  const calls = {};
  let n = 0;
  const nightCall = !P.has('nocall');
  const callMode = P.get('call') || 'key';
  const actAt = P.has('callat') ? Math.max(0, Number(P.get('callat')) || 0) : 6000;
  const waitS = Number(P.get('wait')) || 60;
  function newCall() {
    const id = 'k' + (++n) + 'Xq7';
    calls[id] = { t0: Date.now(), polls: 0, mode: callMode, actAt };
    return { call: id, state: 'calling', wait_s: waitS };
  }
  const log = [];   // every request with its body, newest last (the tests check which carried the check-in id)
  if (typeof window !== 'undefined') window.__hemyMock = { calls, log };   // for the tests (mock only)
  const isoAt = (hm, dayOffset) => {
    const d = new Date(Date.UTC(2026, 11, 4 + (dayOffset || 0)));
    return d.toISOString().slice(0, 10) + 'T' + hm + ':00+01:00';
  };
  const born = Date.now();
  const hotelDay = (k) => new Date(Date.UTC(2026, 11, 4 + k)).toISOString().slice(0, 10);   // the mock's hotel day is 4 Dec
  function clockNow() {
    const at = P.get('at') || (P.get('time') === 'night' ? '23:41' : P.get('time') === 'day' ? '17:42' : null);
    if (at && /^\d{2}:\d{2}:\d{2}$/.test(at)) {   // &at=HH:MM:SS: a clock that runs from that time (the night-fall test)
      const [hh, mm, ss] = at.split(':').map(Number);
      return new Date(Date.UTC(2026, 11, 4, hh, mm, ss) + (Date.now() - born)).toISOString().slice(0, 19) + '+01:00';
    }
    if (at) return isoAt(at, 0);
    const d = new Date();
    return isoAt(String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'), 0);
  }
  function question(s) {
    const q = QUESTIONS[s.order[s.n - 1]];
    const opts = q.options.map((o, i) => ({ id: String.fromCharCode(97 + i), label: pick(o, s.lang) }));
    opts.push({ id: 'dk', label: pick(DK, s.lang) });
    return { sid: s.sid, qid: s.sid + '-q' + s.n, n: s.n, max: 6, text: pick(q.text, s.lang), options: opts, voice: false, family: q.family };
  }
  function result(s, outcome) {
    s.done = true;
    if (outcome === 'HUMAN') {
      const r = { done: true, outcome, title: pick(TITLE.HUMAN, s.lang), message: '', key: null, night_number: '+41 61 555 01 23' };
      if (nightCall) r.help = newCall();
      return r;
    }
    const until = outcome === 'FULL' ? '2026-12-06T11:00:00+01:00' : '2026-12-05T07:00:00+01:00';
    return { done: true, outcome, title: pick(TITLE[outcome], s.lang), message: fill(pick(MSG[outcome], s.lang), { room: s.room }), key: { room: s.room, valid_until: until }, night_number: null };
  }
  function advance(s) {
    const target = s.room === '214' ? ['FULL', 3] : s.room === '215' ? ['LIMITED', 6] : ['HUMAN', 4];
    if (s.n >= target[1]) return result(s, target[0]);
    s.n += 1;
    return question(s);
  }
  return async function mockApi(path, body) {
    log.push({ path, body: body === undefined ? null : JSON.parse(JSON.stringify(body)) });
    if (log.length > 400) log.shift();
    await sleep(lat + Math.random() * lat);
    const b = body || {};
    const lang = b.lang || 'en';
    let m;
    if (path === '/api/health') {
      const hl = { ok: true, mode: P.has('replay') ? 'replay' : 'live', model: 'apertus', llm_ok: true, clock: clockNow(), night: false, night_call: nightCall, test_switches: true };
      if (!P.has('novoice')) hl.voice_answers = true;
      if (P.has('open')) hl.open_answers = 'shadow';
      hl.speak = P.has('speak') ? 'on' : 'off';
      return hl;
    }
    if (path === '/api/catalog') {
      const c = { request_kinds: ['wake_up', 'taxi', 'extra_towels', 'extra_pillow', 'luggage_storage', 'parking', 'iron', 'late_checkout', 'table_booking', 'spa_booking'] };
      if (!P.has('nocatalog')) { c.room_digits_max = Number(P.get('roomdigits')) || 3; c.request_day = !P.has('noday'); c.call = nightCall && !P.has('noaskcall'); }
      return c;
    }
    // B3 (addendum): "Call the manager" from Ask or a screen outside a check; &askcallfail=1: ok false
    if (path === '/api/assistant/call') {
      if (!nightCall || P.has('askcallfail')) return { ok: false, number: '+41 61 555 01 23' };
      const c = newCall();
      return { ok: true, call_id: c.call, wait_s: Number(P.get('askwait')) || c.wait_s, number: '+41 61 555 01 23' };
    }
    if (path === '/api/lostkey/room-heard') {
      if (P.has('novoice')) throw err(404, 'not_found', 'Not Found');
      const d = String(b.text || '').replace(/[\s.\-]/g, '').match(/\d+/g) || [];
      return { room: d.length === 1 && /^\d{3,4}$/.test(d[0]) ? d[0] : null };
    }
    if (path === '/api/lostkey/handover') return nightCall ? { ok: true, help: newCall() } : { ok: true };
    if ((m = /^\/api\/lostkey\/call\/([^/]+)$/.exec(path))) {
      const c = calls[decodeURIComponent(m[1])];
      if (!c) throw err(404, 'not_found', 'No such call.');
      c.polls += 1;
      if (c.mode === 'fail') { const e = new Error('Failed to fetch'); throw e; }   // no connection: no status
      const age = Date.now() - c.t0;
      let state = 'calling';
      if (c.mode !== 'none' && age >= c.actAt / 2) state = 'seen';
      if (age >= c.actAt && (c.mode === 'key' || c.mode === 'coming')) state = c.mode;
      return { state, key: state === 'key' ? { room: '999', valid_until: '2026-12-05T07:00:00+01:00' } : null, wait_s: waitS };
    }
    if (path === '/api/clock') {
      const now = clockNow(); const hr = +now.slice(11, 13);
      return { now, night: hr >= 22 || hr < 7, hotel_night: '2026-12-04' };
    }
    if (path === '/api/checkin/find') {
      const q = fold(b.query);
      return { matches: BOOKINGS.filter((x) => fold(x.booking_ref) === q || fold(x.last).indexOf(q) === 0 || fold(x.first).indexOf(q) === 0).slice(0, 3).map(strip) };
    }
    if (path === '/api/checkin/walkin') {
      const x = { booking_ref: 'HAW' + (++n) + 'K', name: b.first, first: b.first, last: '', arrival: '2026-12-04', departure: '2026-12-0' + (4 + (b.nights || 1)), nights: b.nights || 1, room_type: (b.adults || 1) > 1 ? 'Double, courtyard' : 'Single, courtyard', adults: b.adults || 1, children: b.children || 0, breakfast: !!b.breakfast, nat: 'CHE', born: '1990-05-17' };
      BOOKINGS.push(x);
      return strip(x);
    }
    if (path === '/api/checkin/start') {
      const x = BOOKINGS.find((y) => y.booking_ref === b.booking_ref);
      if (!x) throw err(404, 'unknown_booking', 'No such booking.');
      const cid = 'c' + (++n);
      checkins[cid] = { x, lang };
      return { cid, stay: strip(x) };
    }
    if ((m = /^\/api\/checkin\/([^/]+)\/document$/.exec(path))) {
      const c = checkins[decodeURIComponent(m[1])];
      if (!c) throw err(404, 'unknown_checkin', 'No such check-in.');
      return { fields: { surname: (c.x.last || 'Muster').toUpperCase(), given_names: c.x.first.toUpperCase(), nationality: c.x.nat, birth_date: c.x.born, document_number_masked: (b.kind === 'id_card' ? 'C' : 'X') + '•••••821', expiry: '2031-03-17' }, kind: b.kind, synthetic: true };
    }
    if ((m = /^\/api\/checkin\/([^/]+)\/confirm$/.exec(path))) {
      const c = checkins[decodeURIComponent(m[1])];
      if (!c) throw err(404, 'unknown_checkin', 'No such check-in.');
      return { room: '214', room_type: c.x.room_type, floor: 2, key: { valid_until: c.x.departure + 'T11:00:00+01:00' }, wifi: { network: 'Apertus-Guest', password: 'Rhein2026' },
        breakfast: { included: c.x.breakfast, hours: '07:00–11:00', where: pick(WHERE, c.lang) }, checkout: { day: c.x.departure, time: '11:00' } };
    }
    if (path === '/api/assistant/ask') {
      const q = fold(b.text);
      const al = langOf(b.text, lang);   // the answer's language is the question's (R1), not the screen's
      if (q && CLOSING.test(q.replace(/[’]/g, "'"))) return { answer: BYE[al] || BYE.en, topic: 'other', actions: [], logged: false, lang: al, end: true };
      // B2: a lost key "without questions" / "another way?": the two ways, offer and no start
      if (TWO_WAYS_RE.test(q)) return { answer: pick(TWO_WAYS_ASK, al), topic: 'other', actions: [], logged: false, lang: al, offer: ['lost_key', 'call'] };
      if ((/(lost|perdu|verloren|perso)/.test(q) && /(key|cle|schlussel|chiave|card|carte|karte|tessera)/.test(q) || /ausgesperrt|locked myself out|enferme dehors|chiuso fuori/.test(q)) && !/found|gefunden|trouve|trovato/.test(q)) {
        return { answer: pick(LOSTKEY_TAP, al), topic: 'other', actions: [], logged: false, start: 'lost_key', lang: al };
      }
      const topic = /breakfast|fruhst|dejeuner|colazion/.test(q) ? 'breakfast' : /wi-?fi|wlan|password|passwort|mot de passe/.test(q) ? 'wifi' : /taxi/.test(q) ? 'taxi' : /later|spater|tard|piu tardi/.test(q) ? 'late' : 'other';
      const actions = topic === 'taxi' ? [{ kind: 'taxi', detail: '' }] : topic === 'late' ? [{ kind: 'late_checkout', detail: '13:00' }] : [];
      const out = { answer: pick(ANSWERS[topic], al), topic: topic === 'late' ? 'late_checkout' : topic === 'taxi' ? 'taxi_transport' : topic, actions, logged: b.context === 'checkin', lang: al };
      if (topic === 'other') out.offer = ['call'];   // B3: the answer names the reception / manager as the way out
      return out;
    }
    if (path === '/api/assistant/request') {
      if (!/^\d{3,4}$/.test(String(b.room || ''))) throw err(404, 'no_stay', 'No guest in house.');
      const days = [0, 1, 2, 3, 4, 5, 6].map(hotelDay);
      if (b.day !== undefined && b.day !== null && days.indexOf(b.day) < 0) throw err(400, 'bad_day', 'The day must be today or up to six days ahead.');
      const row = REQ[b.kind];
      const when = b.day && b.day !== days[0] ? b.day + ', ' + (b.detail || '') : (b.detail || '');
      return { ok: true, confirmation: row ? fill(pick(row, lang), { detail: when.replace(/, $/, '') }) : 'OK', day: b.day || null };
    }
    if (path === '/api/lostkey/start') {
      const sid = 's' + (++n);
      const order = [0, 1, 2, 3, 4, 5];
      sessions[sid] = { sid, room: String(b.room || ''), lang, n: 0, order, done: false };
      return { sid, greeting: pick(GREETING, lang), max_questions: 6 };
    }
    if ((m = /^\/api\/lostkey\/([^/]+)\/(question|answer|say|cancel|spoken|open|open-answer)$/.exec(path))) {
      const s = sessions[decodeURIComponent(m[1])];
      if (!s) throw err(404, 'unknown_session', 'No such session.');
      const op = m[2];
      if (op === 'spoken') {
        if (P.has('novoice')) throw err(404, 'not_found', 'Not Found');
        if (s.done) return { next: { done: true, outcome: 'HUMAN' } };
        const q = question(s);
        if (b.qid !== q.qid) throw err(409, 'stale_question', 'stale');
        const txt = fold(b.text);
        if (TWO_WAYS_RE.test(txt)) return { explain: 'two_ways', text: pick(TWO_WAYS_LK, s.lang), offer: ['continue', 'call'] };   // B2: nothing else changes
        if (/manager|open the door|direktor|ouvrir|aprire/.test(txt)) return { next: result(s, 'HUMAN') };
        const hit = txt && (q.options.find((o) => o.id !== 'dk' && (txt.indexOf(fold(o.label)) >= 0)) ||
          (/don'?t know|weiss (es )?nicht|sais pas|non (lo )?so/.test(txt) ? q.options.find((o) => o.id === 'dk') : null));
        if (hit) return { heard: { option_id: hit.id, label: hit.label }, text: fill(pick(HEARD, s.lang), { label: hit.label }), taps_only: false };
        s.fails = s.fails || {};
        s.fails[q.qid] = (s.fails[q.qid] || 0) + 1;
        const second = s.fails[q.qid] >= 2;
        return { heard: null, text: pick(second ? HEARD_TAPS : HEARD_NONE, s.lang), taps_only: second };
      }
      if (op === 'open') {
        if (!P.has('open')) throw err(404, 'not_found', 'Not Found');
        if (!s.done) throw err(409, 'not_finished', 'not finished');
        if (s.openDone) return { open: null };
        s.oid = s.oid || 'a1b2c3d4';
        s.okind = s.okind || (P.get('openkind') === 'restaurant' ? 'restaurant' : 'bar');
        return { open: { oid: s.oid, kind: s.okind, text: pick(OPEN_Q[s.okind], s.lang), max_chars: 300, wait_s: Number(P.get('openwait')) || 30 } };
      }
      if (op === 'open-answer') {
        if (!P.has('open')) throw err(404, 'not_found', 'Not Found');
        if (b.oid !== s.oid) throw err(409, 'stale_question', 'stale');
        s.openDone = true;
        await sleep(600);
        return { ok: true, text: pick(OPEN_THANKS, s.lang) };
      }
      if (op === 'cancel') { s.done = true; return { ok: true }; }
      if (op === 'question') return s.n === 0 ? advance(s) : question(s);
      if (op === 'say') {
        const txt = fold(b.text);
        if (TWO_WAYS_RE.test(txt)) return { explain: 'two_ways', text: pick(TWO_WAYS_LK, s.lang), offer: ['continue', 'call'] };   // B2
        if (/manager|open|direktor|offnen|ouvrir|aprire/.test(txt)) return { next: result(s, 'HUMAN'), lowered: true };
        return { next: question(s), lowered: false };
      }
      // answer
      if (b.free_text) {
        const txt = fold(b.free_text);
        if (/manager|open|direktor|offnen|ouvrir|aprire/.test(txt)) return { next: result(s, 'HUMAN') };
        const q = question(s);
        const hit = q.options.find((o) => o.id !== 'dk' && (txt.indexOf(fold(o.label)) >= 0 || fold(o.label).indexOf(txt) >= 0));
        if (hit) return { confirm: { option_id: hit.id, label: hit.label, text: fill(pick(CONFIRM, s.lang), { label: hit.label }) } };
        q.retry = true; q.hint = pick(RETRY, s.lang);
        return { next: q };
      }
      return { next: advance(s) };
    }
    throw err(404, 'not_found', 'Mock has no ' + path);
  };
}
function strip(x) {
  return { booking_ref: x.booking_ref, name: x.name, arrival: x.arrival, departure: x.departure, nights: x.nights, room_type: x.room_type, adults: x.adults, children: x.children, breakfast: x.breakfast };
}

// Jump straight to a screen or state with mock data (?mock=1&screen=NAME). Used by the screenshot script.
export async function jump(name, k) {
  const { st, show, api } = k;
  const lang = st.lang;
  async function checkin(upTo) {
    const f = await api('/api/checkin/find', { query: 'Meier', lang });
    const m = f.matches[0];
    const s = await api('/api/checkin/start', { booking_ref: m.booking_ref, lang });
    st.ci = { cid: s.cid, match: Object.assign({}, m, s.stay), fields: null, kind: 'passport' };
    if (upTo === 'doc') return;
    st.ci.fields = (await api('/api/checkin/' + s.cid + '/document', { kind: 'passport' })).fields;
    st.ci.reg = { city: upTo === 'form' ? '' : 'Basel', country: 'Schweiz', purpose: 'leisure' };
    if (upTo !== 'key') return;
    st.ci.result = await api('/api/checkin/' + s.cid + '/confirm', { registration: {}, notice_ack: true });
  }
  async function lost(room, n) {
    const s = await api('/api/lostkey/start', { room, lang });
    st.lk = { room, sid: s.sid, greeting: s.greeting, max: 6, n: 0 };
    let q = await api('/api/lostkey/' + s.sid + '/question');
    while (q.n < n) q = (await api('/api/lostkey/' + s.sid + '/answer', { qid: q.qid, option_id: 'a', response_ms: 2000 })).next;
    return q;
  }
  async function outcome(room) {
    const s = await api('/api/lostkey/start', { room, lang });
    st.lk = { room, sid: s.sid, greeting: s.greeting, max: 6, n: 0 };
    let x = await api('/api/lostkey/' + s.sid + '/question');
    while (!x.done) x = (await api('/api/lostkey/' + s.sid + '/answer', { qid: x.qid, option_id: 'a', response_ms: 2000 })).next;
    return x;
  }
  switch (name) {
    case 'attract': return show('attract');
    case 'home': return show('home');
    case 'ci-find': st.ci = { matches: null, query: '' }; return show('ci-find');
    case 'ci-find-results': st.ci = { query: 'Weber', matches: (await api('/api/checkin/find', { query: 'Weber', lang })).matches.concat((await api('/api/checkin/find', { query: 'Meier', lang })).matches) }; return show('ci-find');
    case 'ci-find-none': st.ci = { query: 'Smith', matches: [] }; return show('ci-find');
    case 'ci-walkin': st.ci = { walk: { first: 'Noah', nights: 2, adults: 1, children: 0, breakfast: true } }; return show('ci-walkin');
    case 'ci-doc': await checkin('doc'); return show('ci-doc');
    case 'ci-doc-read': await checkin('read'); return show('ci-doc', { read: true });
    case 'ci-form': await checkin('form'); return show('ci-form');
    case 'ci-notice': await checkin('notice'); return show('ci-notice');
    case 'ci-privacy': await checkin('notice'); await show('ci-notice'); await sleep(900); return k.openPrivacy();
    case 'ci-key': await checkin('key'); return show('ci-key');
    case 'ask': st.ask = { context: 'lobby', room: null }; return show('ask');
    case 'ask-answer': st.ask = { context: 'checkin', room: '214', preset: pick(PRESET.answer, lang) }; return show('ask');
    case 'ask-action': st.ask = { context: 'lobby', room: null, preset: pick(PRESET.action, lang) }; return show('ask');
    case 'book': st.bk = { step: 'kind' }; return show('book');
    case 'book-time': st.bk = { step: 'time', kind: 'table_booking' }; return show('book');
    case 'book-room': st.bk = { step: 'room', kind: 'table_booking', time: '19:30' }; st.digits = ['2', '1']; return show('book');
    case 'book-done': st.bk = { step: 'done', kind: 'table_booking', time: '19:30', confirmation: fill(pick(REQ.table_booking, lang), { detail: '19:30' }) }; return show('book');
    case 'checkout': return show('checkout');
    case 'breakfast': return show('breakfast');
    case 'lk-room': st.lk = { room: null, sid: null }; st.digits = ['2', '1', '4']; return show('lk-room');
    case 'lk-q1': return show('lk-question', { q: await lost('215', 1) });
    case 'lk-q3': return show('lk-question', { q: await lost('215', 3) });
    case 'lk-retry': {
      const q = await lost('215', 2);
      q.retry = true; q.hint = pick(RETRY, lang);
      return show('lk-question', { q });
    }
    // a new question is locked for 720 ms (the answer lock): open the sheet once it is free (INPUTS section 2, finding 4)
    case 'lk-type': await show('lk-question', { q: await lost('215', 2) }); await sleep(1000); return k.openSheet('answer');
    case 'lk-say': await show('lk-question', { q: await lost('215', 2) }); await sleep(1000); return k.openSheet('say');
    case 'lk-confirm': {
      const q = await lost('215', 2);
      await show('lk-question', { q });
      await sleep(700);
      return k.openConfirm({ option_id: 'd', label: q.options[3].label, text: fill(pick(CONFIRM, lang), { label: q.options[3].label }) });
    }
    case 'lk-full': return k.showResult(await outcome('214'));
    case 'lk-limited': return k.showResult(await outcome('215'));
    // the manager screen without the night call (a server of this evening): the result has no "help"
    case 'lk-human': { const r = await outcome('999'); delete r.help; return k.showResult(r); }
    case 'desk-help': return k.deskHelp();
    // the night call, each state at once (the mock's manager acts at 0 ms for these)
    case 'lk-call': case 'lk-call-seen': case 'lk-call-coming': case 'lk-call-fallback': case 'lk-call-key': {
      const mode = { 'lk-call': 'none', 'lk-call-seen': 'seen', 'lk-call-coming': 'coming', 'lk-call-fallback': 'fail', 'lk-call-key': 'key' }[name];
      const r = await outcome('999');
      const c = r.help && window.__hemyMock.calls[r.help.call];
      if (c) { c.mode = mode; c.actAt = mode === 'none' ? 1e9 : 0; }
      return k.showResult(r);
    }
    default: return show('attract');
  }
}

// A fake of voice.js's createVoice (same API and events), driven by &mockvoice= and window.__hemyMockVoice.queue.
// Each start() is one turn: it "listens" for about 1.2 s (or until stop()), "sends" for 0.6 s, then emits the result.
export function createFakeVoice(P, opts) {
  opts = opts || {};
  const g = (typeof window !== 'undefined') ? (window.__hemyMockVoice = window.__hemyMockVoice || { queue: String(P.get('mockvoice') || 'silence').split(';'), turns: [], ended: 0, started: 0 }) : { queue: ['silence'], turns: [] };
  const handlers = {};
  let state = 'idle';
  let seq = 0;
  let timer = 0;
  const emit = (n, d) => (handlers[n] || []).slice().forEach((fn) => { try { fn(d); } catch (e) { console.error(e); } });
  const first = g.queue[0] || 'silence';
  const supported = first !== 'nomic' && (typeof window === 'undefined' || window.isSecureContext !== false);   // as voice.js
  const nextItem = () => (g.queue.length > 1 ? g.queue.shift() : g.queue[0] || 'silence');
  const val = (v) => (typeof v === 'function' ? v() : v);
  function finish(why) {
    clearTimeout(timer);
    const my = ++seq;
    if (why === 'cancel') { state = 'idle'; emit('listening', { on: false, why }); return; }
    const item = cur;
    state = 'sending';
    emit('listening', { on: false, why });
    timer = setTimeout(() => {
      if (my !== seq) return;
      state = 'idle';
      if (item === 'offline') { emit('error', { code: 'voice_offline', message: 'offline', status: 503 }); return; }
      if (item === 'busy') { emit('error', { code: 'busy', message: 'busy', status: 429 }); return; }
      const lang = val(opts.uiLang) || 'en';
      let decision = 'stay';
      let rl = lang;
      const sw = /^switch:(en|de|fr|it):(.*)$/.exec(item);
      const transcript = item === 'silence' ? '' : sw ? sw[2] : item;
      if (sw) { decision = 'switch'; rl = sw[1]; }
      g.turns.push({ ui_lang: lang, ui_source: val(opts.uiSource) || 'default' });
      emit('result', { lang: rl, decision, reply_lang: rl, transcript, reason: transcript ? 'confident' : 'no_speech', locked: false, turn: g.turns.length, engine: 'fake' });
    }, 600);
  }
  let cur = null;
  let spk = 0;
  const api = {
    supported, reason: supported ? null : 'no_mic',
    get state() { return state; },
    on(n, fn) { (handlers[n] = handlers[n] || []).push(fn); return () => {}; },
    off() {},
    async start(o) {
      g.startOpts = g.startOpts || [];
      g.startOpts.push(o || null);
      if (!supported) { emit('error', { code: 'no_mic' }); return false; }
      if (state !== 'idle') return false;
      cur = nextItem();
      g.started = (g.started || 0) + 1;
      if (cur === 'denied') { emit('error', { code: 'permission_denied', message: 'denied', status: 0 }); return false; }
      if (cur === 'nodevice') { emit('error', { code: 'no_mic', message: 'Requested device not found', status: 0 }); return false; }   // found missing at the first turn
      state = 'listening';
      const my = ++seq;
      emit('listening', { on: true, why: 'tap' });
      let k = 0;
      const lv = setInterval(() => { if (my !== seq || state !== 'listening') { clearInterval(lv); return; } emit('level', { level: 0.2 + 0.5 * Math.abs(Math.sin(k++ / 3)), speaking: true, db: -30 }); }, 60);
      timer = setTimeout(() => { if (my === seq && state === 'listening') finish('silence'); }, Number(P.get('mockvoicems')) || 1200);
      return true;
    },
    stop() { if (state === 'listening') finish('stop'); },
    cancel() { if (state === 'listening') finish('cancel'); else if (state === 'sending') { seq++; clearTimeout(timer); state = 'idle'; } },
    hold() {},
    unlock() { g.unlocked = (g.unlocked || 0) + 1; },
    stopSpeaking() { g.stops = (g.stops || 0) + 1; spk += 1; },
    async speak(text, lang) {   // "plays" for &speakms; resolves false when stopped (as voice.js)
      const my = ++spk;
      g.spoken = g.spoken || [];
      g.spoken.push({ text: String(text), lang, at: Date.now(), screen: (typeof document !== 'undefined' && document.querySelector('#stage > .screen:last-child')) ? document.querySelector('#stage > .screen:last-child').dataset.screen : null });
      await sleep(Number(P.get('speakms')) || 1500);
      return my === spk;
    },
    async health() { return { ok: first !== 'nohealth', status: 200, tts_ok: !P.has('notts') }; },
    end() { if (state !== 'idle') api.cancel(); state = 'idle'; g.ended = (g.ended || 0) + 1; },
  };
  return api;
}
