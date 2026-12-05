// /privacy: what Hemy uses for the lost-key questions, what it never keeps, who decides, the human route.
// Guest-facing: en / de / fr / it, polite forms (Sie, vous, Lei). Fixed texts only; nothing from the API is shown
// except the night flag (dark lobby after 22:00) and, from /api/health, whether the open test question is on.
import { api, replayBadge } from '/static/shared/api.js';
import { el, svg, clear, $, params, reducedMotion } from '/static/shared/ops.js';

const NIGHT_NUMBER = '+41 61 555 01 23';
const NBSP = ' '; // narrow no-break space before French ? ! :

const T = {
  en: {
    title: 'Your data', back: 'Back',
    hero: 'Hemy only asks about what the hotel already knows.',
    sub: 'No photo, no recording. Hemy keeps one line per try.',
    usedHead: 'What Hemy may ask about',
    used: [['Your booking', 'dates and arrival time, room, price range, how you booked and paid, who is registered, your wishes for the room'], ['Bar, restaurant and room service bills', 'what was charged to your room'], ['The minibar', 'what was taken from it'], ['Your requests', 'wake-up call, taxi, towels'], ['Your question to Hemy', 'the topic only, never your words']],
    decideHead: 'Who decides',
    decide: 'Fixed hotel software weighs your answers and decides. Apertus, the AI, asks and understands, but is never told which answer is right. It can only make Hemy more careful.',
    neverHead: 'What Hemy never keeps',
    never: ['No photo', 'No face template', 'No voice recording', 'No transcript'],
    staff: 'Staff see one line per try: the room, the time, the outcome, which topics were right or wrong and how long each answer took. Never your answers or your words.',
    humanHead: 'Rather talk to a person?',
    human: ['Call the manager on ', NIGHT_NUMBER, ' or use the phone next to the reception. Hemy never gives a final no.'],
  },
  de: {
    title: 'Ihre Daten', back: 'Zurück',
    hero: 'Hemy fragt nur, was das Hotel ohnehin weiss.',
    sub: 'Kein Foto, keine Aufnahme. Hemy speichert eine Zeile pro Versuch.',
    usedHead: 'Wonach Hemy fragen kann',
    used: [['Ihre Buchung', 'Daten und Ankunftszeit, Zimmer, Preisklasse, wie Sie gebucht und bezahlt haben, wer angemeldet ist, Ihre Zimmerwünsche'], ['Rechnungen von Bar, Restaurant und Zimmerservice', 'was auf Ihr Zimmer ging'], ['Die Minibar', 'was entnommen wurde'], ['Ihre Wünsche', 'Weckruf, Taxi, Handtücher'], ['Ihre Frage an Hemy', 'nur das Thema, nie Ihre Worte']],
    decideHead: 'Wer entscheidet',
    decide: 'Es entscheidet eine feste Hotel-Software. Apertus, die KI, fragt und versteht, erfährt aber nie, welche Antwort stimmt. Sie kann Hemy nur vorsichtiger machen.',
    neverHead: 'Was Hemy nie speichert',
    never: ['Kein Foto', 'Keine Gesichtsdaten', 'Keine Sprachaufnahme', 'Keine Mitschrift'],
    staff: 'Das Personal sieht pro Versuch eine Zeile: Zimmer, Uhrzeit, Ergebnis, welche Themen richtig oder falsch waren und wie lange jede Antwort dauerte. Nie Ihre Antworten oder Ihre Worte.',
    humanHead: 'Lieber mit einem Menschen sprechen?',
    human: ['Rufen Sie die Hotelleitung an: ', NIGHT_NUMBER, ', oder nutzen Sie das Telefon neben der Rezeption. Hemy sagt nie endgültig Nein.'],
  },
  fr: {
    title: 'Vos données', back: 'Retour',
    hero: 'Hemy ne demande que ce que l’hôtel sait déjà.',
    sub: 'Ni photo, ni enregistrement. Hemy garde une ligne par essai.',
    usedHead: 'Ce que Hemy peut vous demander',
    used: [['Votre réservation', 'dates et heure d’arrivée, chambre, gamme de prix, mode de réservation et de paiement, personnes inscrites, vos souhaits pour la chambre'], ['Les notes du bar, du restaurant et du service en chambre', 'ce qui a été mis sur votre chambre'], ['Le minibar', 'ce qui y a été pris'], ['Vos demandes', 'réveil, taxi, serviettes'], ['Votre question à Hemy', 'le sujet seulement, jamais vos mots']],
    decideHead: 'Qui décide',
    decide: 'Un logiciel fixe de l’hôtel décide. Apertus, l’IA, pose les questions et comprend, sans jamais savoir quelle réponse est la bonne. Elle peut seulement rendre Hemy plus prudent.',
    neverHead: 'Ce que Hemy ne garde jamais',
    never: ['Aucune photo', 'Aucune donnée du visage', 'Aucune voix enregistrée', 'Aucune transcription'],
    staff: 'Le personnel voit une ligne par essai : la chambre, l’heure, le résultat, les sujets justes ou faux et la durée de chaque réponse. Jamais vos réponses ni vos mots.',
    humanHead: 'Vous préférez parler à une personne' + NBSP + '?',
    human: ['Appelez le responsable au ', NIGHT_NUMBER, ' ou utilisez le téléphone de la réception. Hemy ne dit jamais non définitivement.'],
  },
  it: {
    title: 'I Suoi dati', back: 'Indietro',
    hero: 'Hemy chiede solo ciò che l’hotel sa già.',
    sub: 'Nessuna foto, nessuna registrazione. Hemy conserva una riga per tentativo.',
    usedHead: 'Su cosa Hemy può farLe domande',
    used: [['La Sua prenotazione', 'date e ora di arrivo, camera, fascia di prezzo, come ha prenotato e pagato, chi è registrato, le Sue richieste per la camera'], ['I conti di bar, ristorante e servizio in camera', 'ciò che è stato addebitato alla camera'], ['Il minibar', 'ciò che è stato preso'], ['Le Sue richieste', 'sveglia, taxi, asciugamani'], ['La Sua domanda a Hemy', 'solo l’argomento, mai le Sue parole']],
    decideHead: 'Chi decide',
    decide: 'Decide un software fisso dell’hotel. Apertus, l’IA, fa le domande e capisce, ma non sa mai quale risposta è giusta. Può solo rendere Hemy più prudente.',
    neverHead: 'Cosa Hemy non conserva mai',
    never: ['Nessuna foto', 'Nessun dato del volto', 'Nessuna registrazione vocale', 'Nessuna trascrizione'],
    staff: 'Il personale vede una riga per tentativo: camera, ora, esito, quali argomenti erano giusti o sbagliati e quanto è durata ogni risposta. Mai le Sue risposte né le Sue parole.',
    humanHead: 'Preferisce parlare con una persona?',
    human: ['Chiami il responsabile al ', NIGHT_NUMBER, ' o usi il telefono della reception. Hemy non dice mai un no definitivo.'],
  },
};

// line icons (24-unit grid, stroke currentColor)
const P = (d) => svg('path', { d });
const ICONS_USED = [
  () => [svg('rect', { x: 3.5, y: 5, width: 17, height: 15.5, rx: 2.5 }), P('M3.5 9.5h17M8 3v4M16 3v4M7.5 13.5h3M7.5 16.5h6')],         // booking: calendar
  () => [P('M6 3h12v18l-2-1.4-2 1.4-2-1.4-2 1.4-2-1.4L6 21z'), P('M9 8h6M9 11.5h6M9 15h3.5')],                                       // bill: receipt
  () => [svg('rect', { x: 5.5, y: 3, width: 13, height: 18, rx: 2 }), P('M5.5 10h13M8.5 6v2M8.5 13v3')],                              // minibar: fridge
  () => [P('M4 18h16M5.5 18a6.5 6.5 0 0 1 13 0'), P('M12 11.5V10M10.5 9.5h3'), P('M3 21h18')],                                          // requests: service bell
  () => [P('M4.5 5.5h15a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5H10l-4.5 3.5V17.5h-1A1.5 1.5 0 0 1 3 16V7a1.5 1.5 0 0 1 1.5-1.5z'), P('M8 10.5h8M8 13.5h5')], // question: speech bubble
];
const ICONS_NEVER = [
  () => [P('M4 8.5h3l1.5-2.5h7L17 8.5h3a1 1 0 0 1 1 1V18a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9.5a1 1 0 0 1 1-1z'), svg('circle', { cx: 12, cy: 13.5, r: 3.5 })], // camera
  () => [svg('circle', { cx: 12, cy: 12, r: 8.5 }), P('M9 10.5v.5M15 10.5v.5M9 15.5c1.8 1.4 4.2 1.4 6 0')],                         // face
  () => [svg('rect', { x: 9, y: 3, width: 6, height: 11, rx: 3 }), P('M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M9 21h6')],               // microphone
  () => [P('M6 3h9l3 3v15H6z'), P('M9 9.5h6M9 12.5h6M9 15.5h4')],                                                                     // transcript
];

// With HEMY_OPEN_ANSWERS=shadow (the open test question, docs/night/WAVE2.md C) the words of that one answer are
// kept for staff: then these lines replace "No transcript" and extend the staff and top lines (fixer, FIX.md).
const SHADOW = {
  en: { sub: 'No photo, no recording. Hemy keeps one line per try, and for the test your answer to one open question.',
    never3: 'No transcript, except the open test question',
    staff: ' For the test, the words of your answer to Hemy’s last, open question are kept for staff and deleted after the event.' },
  de: { sub: 'Kein Foto, keine Aufnahme. Hemy speichert eine Zeile pro Versuch und für den Test Ihre Antwort auf eine offene Frage.',
    never3: 'Keine Mitschrift, ausser der offenen Testfrage',
    staff: ' Für den Test wird der Wortlaut Ihrer Antwort auf Hemys letzte, offene Frage für das Personal gespeichert und nach dem Anlass gelöscht.' },
  fr: { sub: 'Ni photo, ni enregistrement. Hemy garde une ligne par essai et, pour le test, votre réponse à une question ouverte.',
    never3: 'Aucune transcription, sauf la question ouverte du test',
    staff: ' Pour le test, les mots de votre réponse à la dernière question ouverte de Hemy sont gardés pour le personnel et effacés après l’événement.' },
  it: { sub: 'Nessuna foto, nessuna registrazione. Hemy conserva una riga per tentativo e, per il test, la Sua risposta a una domanda aperta.',
    never3: 'Nessuna trascrizione, tranne la domanda aperta del test',
    staff: ' Per il test, le parole della Sua risposta all’ultima domanda aperta di Hemy vengono conservate per il personale e cancellate dopo l’evento.' },
};
let shadow = params.get('open') === 'shadow';

function texts() {
  const t = T[lang];
  if (!shadow) return t;
  const x = SHADOW[lang];
  return Object.assign({}, t, { sub: x.sub, staff: t.staff + x.staff, never: t.never.slice(0, 3).concat([x.never3]) });
}

const LANGS = ['en', 'de', 'fr', 'it'];
const fromUrl = (params.get('lang') || '').slice(0, 2).toLowerCase();
const fromNav = (navigator.language || '').slice(0, 2).toLowerCase();
let lang = LANGS.indexOf(fromUrl) >= 0 ? fromUrl : LANGS.indexOf(fromNav) >= 0 ? fromNav : 'en';

function render(animate) {
  const t = texts();
  document.documentElement.lang = lang;
  document.title = t.title + ' · Hotel Apertus Basel';
  document.querySelectorAll('[data-t]').forEach((n) => {
    const v = t[n.dataset.t];
    if (typeof v === 'string') n.textContent = v;
  });
  const human = clear($('.pv-human'));
  human.append(t.human[0], el('b', { class: 'o-num', text: t.human[1] }), t.human[2]);
  const used = clear($('#used'));
  t.used.forEach(([head, detail], i) => used.append(el('li', { class: 'pv-item' },
    el('span', { class: 'pv-ic', 'aria-hidden': 'true' }, svg('svg', { viewBox: '0 0 24 24' }, ICONS_USED[i]())),
    el('span', null, el('span', { class: 'pv-item-t', text: head }), el('span', { class: 'pv-item-d', text: detail })))));
  const never = clear($('#never'));
  t.never.forEach((label, i) => {
    const li = el('li', { class: 'pv-no' },
      el('span', { class: 'pv-no-ic', 'aria-hidden': 'true' }, svg('svg', { viewBox: '0 0 24 24' }, ICONS_NEVER[i](), svg('path', { class: 'pv-strike', d: 'M3.5 20.5L20.5 3.5' }))),
      el('span', { text: label }));
    never.append(li);
    if (!reducedMotion()) setTimeout(() => li.classList.add('is-in'), 120 + i * 110);
  });
  document.querySelectorAll('#langs button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.l === lang)));
  if (animate && !reducedMotion()) {
    document.querySelectorAll('[data-t], #used, .pv-human').forEach((n) => { n.classList.remove('pv-swap'); void n.offsetWidth; n.classList.add('pv-swap'); });
  }
}

$('#langs').addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b || b.dataset.l === lang) return;
  lang = b.dataset.l;
  try { const u = new URL(location.href); u.searchParams.set('lang', lang); history.replaceState(null, '', u); } catch (err) { /* old browser */ }
  render(true);
});
// Back only when there is somewhere to go back to (the kiosk opened this page); a phone that scanned a code has none.
if (history.length > 1) $('#back').addEventListener('click', () => history.back()); else $('#back').hidden = true;

async function night() {
  try { const c = await api('/api/clock', undefined, { timeoutMs: 5000 }); document.documentElement.dataset.time = c.night ? 'night' : 'day'; } catch (e) { /* stay as is */ }
}
if (params.get('time') === 'night') document.documentElement.dataset.time = 'night'; else { night(); setInterval(night, 60000); }
render(false);
replayBadge();
// The only API field read besides the clock: is the open test question on? (an absent field: off)
api('/api/health', undefined, { timeoutMs: 5000 }).then((h) => {
  if (h && h.open_answers === 'shadow' && !shadow) { shadow = true; render(false); }
}).catch(() => { /* keep the texts */ });
