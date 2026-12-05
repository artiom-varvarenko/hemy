// Hemy kiosk: every fixed guest-facing string, in English, Deutsch, Français, Italiano (polite forms: Sie, vous, Lei).
// Swiss spelling in German (ss, no ß). "\n" is a hand-set line break (Chrome 106 has no text-wrap: balance).
// API text never comes from here; it is set with textContent.

import { EXTRA, EXTRA_LANGS, EXTRA_NAMES, EXTRA_DATES } from './strings.extra.js';
import { MORE, MORE_LANGS, MORE_NAMES, MORE_DATES, MORE_COUNTRY, MORE_ROOM_TYPE } from './strings.more.js';

// en, de, fr, it are the columns of T below. Russian (5th) and Dutch (6th) are full languages too (5 Dec): their
// texts are in strings.more.js, and the server has them as well (hemy/i18n_more.py, questions.yaml).
export const LANGS = ['en', 'de', 'fr', 'it'].concat(MORE_LANGS);
export const LANG_NAMES = Object.assign({ en: 'English', de: 'Deutsch', fr: 'Français', it: 'Italiano' }, MORE_NAMES);
// 5 Dec: screen languages without a button in the picker (strings.extra.js, generated). The screen changes to one
// when Hemy hears it or the guest picks it from the language list (the globe). ALL_LANGS: every language the screen
// can be shown in. A text such a language does not have is shown in English.
export const ALL_LANGS = LANGS.concat(EXTRA_LANGS.filter((lg) => LANGS.indexOf(lg) < 0));
export const ALL_NAMES = Object.assign({}, EXTRA_NAMES, LANG_NAMES);

const T = {
  // ---------------------------------------------------------------- common
  back: ['Back', 'Zurück', 'Retour', 'Indietro'],
  continue: ['Continue', 'Weiter', 'Continuer', 'Continua'],
  done: ['Done', 'Fertig', 'Terminé', 'Fatto'],
  goodNight: ['Good night', 'Gute Nacht', 'Bonne nuit', 'Buona notte'],
  nightManagerBtn: ['Manager', 'Hotelleitung', 'Responsable', 'Responsabile'],
  oneMoment: ['One moment.', 'Einen Moment.', 'Un instant.', 'Un momento.'],
  replay: ['Replay mode', 'Wiedergabemodus', 'Mode rejeu', 'Modalità replay'],
  yes: ['Yes', 'Ja', 'Oui', 'Sì'],
  no: ['No', 'Nein', 'Non', 'No'],
  room: ['Room', 'Zimmer', 'Chambre', 'Camera'],
  roomDots: ['Room •••', 'Zimmer •••', 'Chambre •••', 'Camera •••'],
  night1: ['night', 'Nacht', 'nuit', 'notte'],
  nightN: ['nights', 'Nächte', 'nuits', 'notti'],

  // ---------------------------------------------------------------- attract
  hello: ['Hello, I’m Hemy.', 'Grüezi, ich bin Hemy.', 'Bonjour, je suis Hemy.', 'Buongiorno, sono Hemy.'],
  evening: ['Good evening, I’m Hemy.', 'Guten Abend, ich bin Hemy.', 'Bonsoir, je suis Hemy.', 'Buonasera, sono Hemy.'],
  tapStart: ['Tap anywhere to start.', 'Tippen Sie irgendwo, um zu beginnen.', 'Touchez l’écran pour commencer.', 'Tocchi lo schermo per iniziare.'],

  // ---------------------------------------------------------------- home
  homeH: ['How can I help?', 'Wie kann ich helfen?', 'Comment puis-je vous aider\u00a0?', 'Come posso aiutarLa?'],
  tCheckin: ['Check in', 'Einchecken', 'Check-in', 'Check-in'],
  tCheckinD: ['Your key in about 2 minutes', 'Ihr Schlüssel in etwa 2 Minuten', 'Votre clé en 2 minutes environ', 'La Sua chiave in circa 2 minuti'],
  tLost: ['Lost key', 'Schlüssel verloren', 'Clé perdue', 'Chiave persa'],
  tLostD: ['Back into your room, day or night', 'Zurück ins Zimmer', 'Retour en chambre, jour et nuit', 'Di nuovo in camera, giorno e notte'],
  tCheckout: ['Check out', 'Auschecken', 'Départ', 'Check-out'],
  tCheckoutD: ['Any time until 11:00', 'Jederzeit bis 11:00', 'Jusqu’à 11:00', 'Fino alle 11:00'],
  tBreakfast: ['Breakfast', 'Frühstück', 'Petit-déjeuner', 'Colazione'],
  tBreakfastD: ['{hours}, Rheinsaal', '{hours}, Rheinsaal', '{hours}, Rheinsaal', '{hours}, Rheinsaal'],
  tBook: ['Book', 'Buchen', 'Réserver', 'Prenotare'],
  tBookD: ['A table, the spa or a taxi', 'Tisch, Spa oder Taxi', 'Une table, le spa ou un taxi', 'Un tavolo, la spa o un taxi'],
  tAsk: ['Ask Hemy', 'Hemy fragen', 'Demander à Hemy', 'Chiedere a Hemy'],
  tAskD: ['Wi-Fi, parking, the city', 'WLAN, Parkplatz, die Stadt', 'Wi-Fi, parking, la ville', 'Wi-Fi, parcheggio, la città'],

  // ---------------------------------------------------------------- check-in
  routeBooking: ['Booking', 'Buchung', 'Réservation', 'Prenotazione'],
  routeId: ['ID', 'Ausweis', 'Identité', 'Documento'],
  routeForm: ['Form', 'Formular', 'Formulaire', 'Modulo'],
  routeKey: ['Key', 'Schlüssel', 'Clé', 'Chiave'],
  yourKey: ['Your key', 'Ihr Schlüssel', 'Votre clé', 'La Sua chiave'],
  findH: ['Let’s find your booking.', 'Suchen wir Ihre Buchung.', 'Cherchons votre réservation.', 'Cerchiamo la Sua prenotazione.'],
  findPh: ['Surname or booking code', 'Nachname oder Buchungscode', 'Nom ou code de réservation', 'Cognome o codice di prenotazione'],
  search: ['Search', 'Suchen', 'Chercher', 'Cerca'],
  findNone: ['I can’t find that booking.', 'Diese Buchung finde ich nicht.', 'Je ne trouve pas cette réservation.', 'Non trovo questa prenotazione.'],
  findHint: ['For example Meier, or a code like HA7Q2K.', 'Zum Beispiel Meier, oder ein Code wie HA7Q2K.', 'Par exemple Meier, ou un code comme HA7Q2K.', 'Per esempio Meier, o un codice come HA7Q2K.'],
  noBooking: ['I have no booking', 'Ich habe keine Buchung', 'Je n’ai pas de réservation', 'Non ho una prenotazione'],
  walkH: ['Welcome.\nA few details first.', 'Willkommen.\nZuerst ein paar Angaben.', 'Bienvenue.\nQuelques détails d’abord.', 'Benvenuti.\nPrima alcuni dettagli.'],
  firstName: ['First name or nickname', 'Vorname oder Spitzname', 'Prénom ou surnom', 'Nome o soprannome'],
  nights: ['Nights', 'Nächte', 'Nuits', 'Notti'],
  adults: ['Adults', 'Erwachsene', 'Adultes', 'Adulti'],
  children: ['Children', 'Kinder', 'Enfants', 'Bambini'],
  breakfast: ['Breakfast', 'Frühstück', 'Petit-déjeuner', 'Colazione'],
  docH: ['Which document do you have?', 'Welches Dokument haben Sie?', 'Quel document avez-vous\u00a0?', 'Quale documento ha?'],
  passport: ['Passport', 'Reisepass', 'Passeport', 'Passaporto'],
  idCard: ['ID card', 'Identitätskarte', 'Carte d’identité', 'Carta d’identità'],
  docNote: ['In this demo I read a sample document. No camera is used and no picture is kept.',
    'In dieser Demo lese ich ein Musterdokument. Es wird keine Kamera benutzt und kein Bild gespeichert.',
    'Dans cette démo, je lis un document d’exemple. Aucune caméra n’est utilisée et aucune image n’est gardée.',
    'In questa demo leggo un documento di esempio. Non uso la fotocamera e non conservo immagini.'],
  docReading: ['Reading the sample document.', 'Ich lese das Musterdokument.', 'Je lis le document d’exemple.', 'Leggo il documento di esempio.'],
  docIsYou: ['Is this you?', 'Sind Sie das?', 'Est-ce bien vous\u00a0?', 'È Lei?'],
  surname: ['Surname', 'Nachname', 'Nom', 'Cognome'],
  givenNames: ['Given names', 'Vornamen', 'Prénoms', 'Nomi'],
  nationality: ['Nationality', 'Nationalität', 'Nationalité', 'Nazionalità'],
  birthDate: ['Date of birth', 'Geburtsdatum', 'Date de naissance', 'Data di nascita'],
  document: ['Document', 'Dokument', 'Document', 'Documento'],
  docValid: ['{num}, valid to {exp}', '{num}, gültig bis {exp}', '{num}, valable jusqu’au {exp}', '{num}, valido fino al {exp}'],
  thatsMe: ['That’s me', 'Das bin ich', 'C’est moi', 'Sono io'],
  formH: ['Please check your registration.', 'Bitte prüfen Sie Ihren Meldeschein.', 'Veuillez relire votre fiche.', 'Controlli la Sua registrazione.'],
  city: ['City', 'Wohnort', 'Ville', 'Città'],
  cityPh: ['Your home town', 'Ihr Wohnort', 'Votre ville', 'La Sua città'],
  country: ['Country', 'Land', 'Pays', 'Paese'],
  cityCountry: ['City, country', 'Wohnort, Land', 'Ville, pays', 'Città, paese'],
  purpose: ['Purpose', 'Reisezweck', 'Motif', 'Motivo'],
  leisure: ['Leisure', 'Freizeit', 'Loisirs', 'Vacanza'],
  business: ['Business', 'Geschäftlich', 'Affaires', 'Lavoro'],
  fromDoc: ['From your document', 'Aus Ihrem Dokument', 'De votre document', 'Dal Suo documento'],
  fromDocV: ['{name}, {country}, born {date}', '{name}, {country}, geboren am {date}', '{name}, {country}, né(e) le {date}', '{name}, {country}, nato/a il {date}'],
  // In a hotel this form goes to the hotel's register. This demo keeps neither the form nor the document (privacy review).
  formLaw: ['Swiss law asks hotels to register every guest. This demo keeps neither the form nor your document.',
    'Das Schweizer Gesetz verlangt, dass Hotels jeden Gast melden. Diese Demo speichert weder Formular noch Dokument.',
    'La loi suisse demande aux hôtels d’enregistrer chaque client. Cette démo ne garde ni la fiche ni votre document.',
    'La legge svizzera chiede agli hotel di registrare ogni ospite. Questa demo non conserva né il modulo né il Suo documento.'],
  noticeH: ['If you lose your key at night, I can let you back in.', 'Wenn Sie nachts Ihren Schlüssel verlieren, lasse ich Sie wieder hinein.',
    'Si vous perdez votre clé la nuit, je peux vous laisser rentrer.', 'Se di notte perde la chiave, posso farLa rientrare.'],
  // "Nothing new is stored" was not true: every try leaves one line for the staff (privacy review, 4 Dec).
  noticeP: ['I ask a few questions about your stay. I take no photo and keep one line per try.',
    'Dazu stelle ich ein paar Fragen zu Ihrem Aufenthalt. Ich mache kein Foto und speichere eine Zeile pro Versuch.',
    'Je vous pose quelques questions sur votre séjour. Je ne prends aucune photo et je garde une ligne par essai.',
    'Le faccio alcune domande sul Suo soggiorno. Non scatto foto e conservo una riga per tentativo.'],
  noticeLink: ['Details', 'Details', 'Détails', 'Dettagli'],
  // the privacy notice on the kiosk itself (K6): a summary of /privacy in the kiosk's words, nothing the code does not do
  pvBtn: ['Privacy notice', 'Datenschutz', 'Vos données', 'Privacy'],
  pvH: ['Your data', 'Ihre Daten', 'Vos données', 'I Suoi dati'],
  pvHero: ['Hemy only asks about what the hotel already knows. No photo, no recording.',
    'Hemy fragt nur, was das Hotel ohnehin weiss. Kein Foto, keine Aufnahme.',
    'Hemy ne demande que ce que l’hôtel sait déjà. Ni photo, ni enregistrement.',
    'Hemy chiede solo ciò che l’hotel sa già. Nessuna foto, nessuna registrazione.'],
  pvAskL: ['What Hemy may ask about', 'Wonach Hemy fragen kann', 'Ce que Hemy peut demander', 'Su cosa Hemy può chiedere'],
  pvAskV: ['Your booking, what was charged to your room at the bar, restaurant or room service, the minibar, your requests (wake-up call, taxi, towels) and the topic of your question to Hemy.',
    'Ihre Buchung, was an der Bar, im Restaurant oder beim Zimmerservice auf Ihr Zimmer ging, die Minibar, Ihre Wünsche (Weckruf, Taxi, Handtücher) und das Thema Ihrer Frage an Hemy.',
    'Votre réservation, ce qui a été mis sur votre chambre au bar, au restaurant ou en service en chambre, le minibar, vos demandes (réveil, taxi, serviettes) et le sujet de votre question à Hemy.',
    'La Sua prenotazione, ciò che è stato addebitato alla camera al bar, al ristorante o dal servizio in camera, il minibar, le Sue richieste (sveglia, taxi, asciugamani) e l’argomento della Sua domanda a Hemy.'],
  pvWhoL: ['Who decides', 'Wer entscheidet', 'Qui décide', 'Chi decide'],
  pvWhoV: ['Fixed hotel software weighs your answers and decides. Apertus, the AI, words the questions and reads typed answers. It cannot issue a key.',
    'Eine feste Hotel-Software wertet Ihre Antworten aus und entscheidet. Apertus, die KI, formuliert die Fragen und liest getippte Antworten. Einen Schlüssel kann sie nicht ausgeben.',
    'Un logiciel fixe de l’hôtel évalue vos réponses et décide. Apertus, l’IA, formule les questions et lit les réponses écrites. Elle ne peut pas délivrer de clé.',
    'Un software fisso dell’hotel valuta le Sue risposte e decide. Apertus, l’IA, formula le domande e legge le risposte scritte. Non può rilasciare una chiave.'],
  pvNeverL: ['Never kept', 'Nie gespeichert', 'Jamais gardé', 'Mai conservato'],
  pvNeverV: ['No photo, no face data, no voice recording, no transcript.', 'Kein Foto, keine Gesichtsdaten, keine Sprachaufnahme, keine Mitschrift.',
    'Aucune photo, aucune donnée du visage, aucune voix enregistrée, aucune transcription.', 'Nessuna foto, nessun dato del volto, nessuna registrazione vocale, nessuna trascrizione.'],
  pvStaffL: ['Staff see', 'Das Personal sieht', 'Le personnel voit', 'Il personale vede'],
  pvStaffV: ['One line per try: the room, the time, the outcome, which topics were right or wrong and how long each answer took. Never your answers or your words.',
    'Eine Zeile pro Versuch: Zimmer, Uhrzeit, Ergebnis, welche Themen richtig oder falsch waren und wie lange jede Antwort dauerte. Nie Ihre Antworten oder Ihre Worte.',
    'Une ligne par essai\u00a0: la chambre, l’heure, le résultat, les sujets justes ou faux et la durée de chaque réponse. Jamais vos réponses ni vos mots.',
    'Una riga per tentativo: camera, ora, esito, quali argomenti erano giusti o sbagliati e quanto è durata ogni risposta. Mai le Sue risposte né le Sue parole.'],
  pvHumanL: ['A person instead?', 'Lieber ein Mensch?', 'Plutôt une personne\u00a0?', 'Meglio una persona?'],
  pvHumanV: ['By day the reception. At night the manager, who is on call: {num}, or the phone at the reception.',
    'Tagsüber die Rezeption. Nachts die Hotelleitung auf Abruf: {num}, oder das Telefon an der Rezeption.',
    'Le jour, la réception. La nuit, le responsable, joignable au {num} ou par le téléphone de la réception.',
    'Di giorno la reception. Di notte il responsabile, reperibile al {num} o dal telefono della reception.'],
  noticeMore: ['The reception has the full privacy notice.', 'Den ganzen Datenschutzhinweis erhalten Sie an der Rezeption.',
    'La notice complète sur la vie privée est disponible à la réception.', 'L’informativa completa sulla privacy è disponibile alla reception.'],
  getKey: ['Get my key', 'Schlüssel erhalten', 'Recevoir ma clé', 'Ricevere la chiave'],
  keyH: ['Welcome, {first}.\nYour room is ready.', 'Willkommen, {first}.\nIhr Zimmer ist bereit.', 'Bienvenue, {first}.\nVotre chambre est prête.', '{first}, Le diamo il benvenuto.\nLa Sua camera è pronta.'],
  keyHnoName: ['Welcome.\nYour room is ready.', 'Willkommen.\nIhr Zimmer ist bereit.', 'Bienvenue.\nVotre chambre est prête.', 'Benvenuti.\nLa Sua camera è pronta.'],
  validUntil: ['Valid until', 'Gültig bis', 'Valable jusqu’au', 'Valida fino al'],
  roomV: ['{room}, floor {floor}', '{room}, {floor}. Stock', '{room}, {floor} étage', '{room}, {floor}° piano'],
  wifi: ['Wi-Fi', 'WLAN', 'Wi-Fi', 'Wi-Fi'],
  wifiV: ['{net}, password {pw}', '{net}, Passwort {pw}', '{net}, mot de passe {pw}', '{net}, password {pw}'],
  bfIncl: ['Included, {hours}, {where}', 'Inbegriffen, {hours}, {where}', 'Compris, {hours}, {where}', 'Inclusa, {hours}, {where}'],
  bfNot: ['CHF 28, {hours}, {where}', 'CHF 28, {hours}, {where}', 'CHF 28, {hours}, {where}', 'CHF 28, {hours}, {where}'],
  checkout: ['Check-out', 'Check-out', 'Départ', 'Check-out'],
  checkoutV: ['{date}, by {time}', '{date}, bis {time}', '{date}, avant {time}', '{date}, entro le {time}'],
  keyUse: ['Hold it to the lock until the light turns green.', 'Halten Sie sie ans Schloss, bis das Licht grün wird.',
    'Tenez-la contre la serrure jusqu’à ce que la lumière soit verte.', 'La tenga contro la serratura finché la luce diventa verde.'],
  askSomething: ['Ask Hemy something', 'Hemy etwas fragen', 'Demander à Hemy', 'Chiedere a Hemy'],
  // the robot has no card dispenser: the card is the picture on the screen (said once, like the sample document)
  // one line in every language, also at 1280 x 720 (the key screens are full)
  demoCard: ['This is a demo: no real card comes out.', 'Dies ist eine Demo: Es kommt keine echte Karte heraus.',
    'Ceci est une démo\u00a0: aucune vraie carte ne sort.', 'Questa è una demo: non esce nessuna carta vera.'],

  // ---------------------------------------------------------------- ask
  askH: ['What would you like to know?', 'Was möchten Sie wissen?', 'Que souhaitez-vous savoir\u00a0?', 'Che cosa desidera sapere?'],
  askOneH: ['Ask me one thing.', 'Fragen Sie mich etwas.', 'Posez-moi une question.', 'Mi chieda pure.'],
  askPh: ['Type your question', 'Ihre Frage', 'Votre question', 'La Sua domanda'],
  ask: ['Ask', 'Fragen', 'Demander', 'Chiedere'],
  sgBreakfast: ['Breakfast', 'Frühstück', 'Petit-déjeuner', 'Colazione'],
  sgWifi: ['Wi-Fi', 'WLAN', 'Wi-Fi', 'Wi-Fi'],
  sgTaxi: ['Taxi', 'Taxi', 'Taxi', 'Taxi'],
  sgLate: ['Late check-out', 'Später auschecken', 'Départ tardif', 'Check-out posticipato'],
  qBreakfast: ['When and where is breakfast?', 'Wann und wo gibt es Frühstück?', 'Quand et où est servi le petit-déjeuner\u00a0?', 'Quando e dove si fa colazione?'],
  qWifi: ['What is the Wi-Fi password?', 'Wie lautet das WLAN-Passwort?', 'Quel est le mot de passe Wi-Fi\u00a0?', 'Qual è la password del Wi-Fi?'],
  qTaxi: ['Can you order me a taxi?', 'Können Sie mir ein Taxi bestellen?', 'Pouvez-vous me commander un taxi\u00a0?', 'Può chiamarmi un taxi?'],
  qLate: ['Can I check out later?', 'Kann ich später auschecken?', 'Puis-je partir plus tard\u00a0?', 'Posso fare il check-out più tardi?'],
  askTimeoutNight: ['I can’t answer that right now. The manager can help.', 'Darauf kann ich gerade nicht antworten. Die Hotelleitung hilft Ihnen.',
    'Je ne peux pas répondre pour le moment. Le responsable peut vous aider.', 'Ora non posso rispondere. Il responsabile può aiutarLa.'],
  askTimeoutDay: ['I can’t answer that right now. The reception can help.', 'Darauf kann ich gerade nicht antworten. Die Rezeption hilft Ihnen.',
    'Je ne peux pas répondre pour le moment. La réception peut vous aider.', 'Ora non posso rispondere. La reception può aiutarLa.'],
  needRoom: ['For which room?', 'Für welches Zimmer?', 'Pour quelle chambre ?', 'Per quale camera?'],
  actionFailed: ['I couldn’t book that. Please ask at the reception.', 'Das konnte ich nicht buchen. Bitte fragen Sie an der Rezeption.',
    'Je n’ai pas pu le réserver. Veuillez demander à la réception.', 'Non sono riuscito a prenotarlo. Chieda alla reception, per favore.'],
  act_wake_up: ['Wake-up call {detail}', 'Weckruf {detail}', 'Réveil {detail}', 'Sveglia {detail}'],
  act_taxi: ['Order a taxi {detail}', 'Taxi bestellen {detail}', 'Commander un taxi {detail}', 'Chiamare un taxi {detail}'],
  act_table_booking: ['Book a table {detail}', 'Tisch reservieren {detail}', 'Réserver une table {detail}', 'Prenotare un tavolo {detail}'],
  act_spa_booking: ['Book the spa {detail}', 'Spa buchen {detail}', 'Réserver le spa {detail}', 'Prenotare la spa {detail}'],
  act_late_checkout: ['Late check-out {detail}', 'Später auschecken {detail}', 'Départ tardif {detail}', 'Check-out posticipato {detail}'],
  act_extra_towels: ['Extra towels', 'Zusätzliche Handtücher', 'Serviettes en plus', 'Asciugamani in più'],
  act_extra_pillow: ['An extra pillow', 'Ein zusätzliches Kissen', 'Un oreiller en plus', 'Un cuscino in più'],
  act_luggage_storage: ['Store my luggage', 'Gepäck aufbewahren', 'Faire garder mes bagages', 'Custodire i bagagli'],
  act_parking: ['Reserve parking', 'Parkplatz reservieren', 'Réserver une place de parc', 'Riservare il parcheggio'],
  act_iron: ['An iron', 'Ein Bügeleisen', 'Un fer à repasser', 'Un ferro da stiro'],

  // ---------------------------------------------------------------- book
  bookH: ['What would you like to book?', 'Was möchten Sie buchen?', 'Que souhaitez-vous réserver\u00a0?', 'Che cosa desidera prenotare?'],
  bkTable: ['A table for dinner', 'Einen Tisch zum Abendessen', 'Une table pour le dîner', 'Un tavolo per cena'],
  bkSpa: ['A massage at the spa', 'Eine Massage im Spa', 'Un massage au spa', 'Un massaggio alla spa'],
  bkTaxi: ['A taxi', 'Ein Taxi', 'Un taxi', 'Un taxi'],
  bkWake: ['A wake-up call', 'Einen Weckruf', 'Un réveil par téléphone', 'Una sveglia telefonica'],
  bkTableN: ['Table', 'Tisch', 'Table', 'Tavolo'],
  bkSpaN: ['Massage', 'Massage', 'Massage', 'Massaggio'],
  bkTaxiN: ['Taxi', 'Taxi', 'Taxi', 'Taxi'],
  bkWakeN: ['Wake-up call', 'Weckruf', 'Réveil', 'Sveglia'],
  bookTimeH: ['At what time?', 'Um wie viel Uhr?', 'À quelle heure\u00a0?', 'A che ora?'],
  bookRoomH: ['Which room is it for?', 'Für welches Zimmer?', 'Pour quelle chambre ?', 'Per quale camera?'],
  bookRoomP: ['Type the number on your door.', 'Tippen Sie die Nummer Ihrer Zimmertür ein.', 'Tapez le numéro de votre porte.', 'Digiti il numero della Sua porta.'],
  bookedH: ['Booked.', 'Gebucht.', 'C’est réservé.', 'Prenotato.'],
  bookedFor: ['Booked for', 'Gebucht für', 'Réservé pour', 'Prenotato per'],
  bkWhenL: ['When', 'Wann', 'Quand', 'Quando'],
  // R13 (T1, 5 Dec): a day as well as a time
  bookWhenH: ['Which day, at what time?', 'An welchem Tag, um wie viel Uhr?', 'Quel jour et à quelle heure\u00a0?', 'In che giorno e a che ora?'],
  bkDayL: ['Day', 'Tag', 'Jour', 'Giorno'],
  today: ['Today', 'Heute', 'Aujourd’hui', 'Oggi'],
  tomorrow: ['Tomorrow', 'Morgen', 'Demain', 'Domani'],
  bkWhenToday: ['Today, {time}', 'Heute, {time}', 'Aujourd’hui, {time}', 'Oggi, {time}'],
  bkWhenTomorrow: ['Tomorrow, {time}', 'Morgen, {time}', 'Demain, {time}', 'Domani, {time}'],
  bkChangeL: ['A change?', 'Etwas ändern?', 'Un changement\u00a0?', 'Una modifica?'],
  bkChangeV: ['Tell the reception or ask me again.', 'Sagen Sie es der Rezeption oder fragen Sie mich nochmals.', 'Dites-le à la réception ou demandez-moi à nouveau.', 'Lo dica alla reception o me lo chieda di nuovo.'],
  youAsked: ['You asked:', 'Ihre Frage:', 'Votre question\u00a0:', 'La Sua domanda:'],   // FR-IT.md defect 6: the colon is part of the text
  bookHint: ['Dinner 18:00–22:00 · massage 50 minutes, CHF 95', 'Abendessen 18:00–22:00 · Massage 50 Minuten, CHF 95',
    'Dîner 18:00–22:00 · massage 50 minutes, CHF 95', 'Cena 18:00–22:00 · massaggio 50 minuti, CHF 95'],

  // ---------------------------------------------------------------- check-out
  coH: ['Leaving us today?', 'Sie reisen heute ab?', 'Vous partez aujourd’hui\u00a0?', 'Parte oggi?'],
  coP: ['Check-out is quick: no form, no queue.', 'Das Auschecken geht schnell: kein Formular, keine Warteschlange.', 'Le départ est rapide\u00a0: pas de fiche, pas d’attente.', 'Il check-out è rapido: niente moduli, niente coda.'],
  coKeyL: ['Your key card', 'Ihre Schlüsselkarte', 'Votre carte-clé', 'La Sua chiave'],
  coKeyV: ['Please leave it in the box at the reception.', 'Bitte legen Sie sie in die Box an der Rezeption.', 'Veuillez la déposer dans la boîte de la réception.', 'La lasci nella cassetta alla reception.'],
  coBillL: ['Your bill', 'Ihre Rechnung', 'Votre facture', 'Il Suo conto'],
  coBillV: ['We send it to the e-mail of your booking.', 'Wir senden sie an die E-Mail-Adresse Ihrer Buchung.', 'Nous l’envoyons à l’adresse e-mail de votre réservation.', 'Lo inviamo all’indirizzo e-mail della prenotazione.'],
  coLateL: ['Later?', 'Später?', 'Plus tard\u00a0?', 'Più tardi?'],
  coLateV: ['Until 13:00 for CHF 30, if the room is free.', 'Bis 13:00 für CHF 30, wenn das Zimmer frei ist.', 'Jusqu’à 13:00 pour CHF 30, si la chambre est libre.', 'Fino alle 13:00 per CHF 30, se la camera è libera.'],
  coLuggageL: ['Luggage', 'Gepäck', 'Bagages', 'Bagagli'],
  coLuggageV: ['Free storage at the reception, also after check-out.', 'Gratis an der Rezeption, auch nach dem Check-out.', 'Gratuit à la réception, aussi après le départ.', 'Gratis alla reception, anche dopo il check-out.'],
  coCard: ['Thank you', 'Danke', 'Merci', 'Grazie'],
  coCardFoot: ['See you again in Basel', 'Bis bald in Basel', 'À bientôt à Bâle', 'A presto a Basilea'],

  // ---------------------------------------------------------------- breakfast
  bfH: ['Breakfast tomorrow', 'Frühstück morgen', 'Petit-déjeuner demain', 'Colazione domani'],
  bfHToday: ['Breakfast today', 'Frühstück heute', 'Petit-déjeuner aujourd’hui', 'Colazione oggi'],
  bfWhereL: ['Where', 'Wo', 'Où', 'Dove'],
  bfWhereV: ['Rheinsaal, ground floor, with a view of the Rhine', 'Rheinsaal, Erdgeschoss, mit Blick auf den Rhein', 'Rheinsaal, rez-de-chaussée, vue sur le Rhin', 'Rheinsaal, piano terra, con vista sul Reno'],
  bfHoursL: ['Hours', 'Zeiten', 'Horaires', 'Orari'],
  bfHoursV: ['Weekdays 06:30–10:00, weekends 07:00–11:00', 'Werktags 06:30–10:00, am Wochenende 07:00–11:00', 'En semaine 06:30–10:00, le week-end 07:00–11:00', 'Feriali 06:30–10:00, fine settimana 07:00–11:00'],
  bfPriceL: ['Price', 'Preis', 'Prix', 'Prezzo'],
  bfPriceV: ['In your booking, or CHF 28 per adult', 'In Ihrer Buchung, sonst CHF 28 pro Person', 'Dans votre réservation, sinon CHF 28 par adulte', 'Nella prenotazione, altrimenti CHF 28 a persona'],
  bfWhatL: ['Buffet', 'Buffet', 'Buffet', 'Buffet'],
  bfWhatV: ['Birchermüesli, Zopf, Swiss cheeses, Basler Läckerli', 'Birchermüesli, Zopf, Schweizer Käse, Basler Läckerli', 'Birchermüesli, tresse, fromages suisses, Läckerli', 'Birchermüesli, treccia, formaggi svizzeri, Läckerli'],
  bfAsk: ['Ask about breakfast', 'Fragen zum Frühstück', 'Questions sur le petit-déjeuner', 'Domande sulla colazione'],

  // ---------------------------------------------------------------- lost key
  lkRoomH: ['Which room is yours?', 'Welches Zimmer ist Ihres?', 'Quelle est votre chambre\u00a0?', 'Qual è la Sua camera?'],
  lkRoomP: ['Type the number on your door. Then I’ll ask a few things about your stay.', 'Tippen Sie die Nummer Ihrer Zimmertür ein. Dann stelle ich ein paar Fragen zu Ihrem Aufenthalt.',
    'Tapez le numéro de votre porte. Ensuite, je vous pose quelques questions sur votre séjour.', 'Digiti il numero della Sua porta. Poi Le chiedo alcune cose sul Suo soggiorno.'],
  dotsNote: ['Shown as dots, so nobody behind you can read it.', 'Als Punkte gezeigt, damit niemand hinter Ihnen mitliest.',
    'Affiché en points\u00a0: personne derrière vous ne peut le lire.', 'Mostrato a punti: nessuno dietro di Lei può leggerlo.'],
  delete: ['Delete', 'Löschen', 'Effacer', 'Cancella'],
  question: ['Question {n}', 'Frage {n}', 'Question {n}', 'Domanda {n}'],
  // under "Question n" on every question, the same line whatever was answered (K3): a guess helps nobody
  dkHint: ['Not sure? Tap “I don’t know” rather than guess.', 'Unsicher? Tippen Sie auf «Ich weiss es nicht», statt zu raten.',
    'En cas de doute, touchez «\u00a0Je ne sais pas\u00a0» plutôt que de deviner.', 'Nel dubbio, tocchi «Non lo so» invece di tirare a indovinare.'],
  qNote: ['About your stay, never about you.', 'Zu Ihrem Aufenthalt, nie zu Ihrer Person.', 'Sur votre séjour, jamais sur vous.', 'Sul Suo soggiorno, mai su di Lei.'],
  greetFallback: ['I’m sorry about your key. A few questions about your stay, then I can help.', 'Das mit Ihrem Schlüssel tut mir leid. Ein paar Fragen zu Ihrem Aufenthalt, dann helfe ich Ihnen.',
    'Désolé pour votre clé. Quelques questions sur votre séjour, puis je vous aide.', 'Mi dispiace per la chiave. Alcune domande sul soggiorno, poi La aiuto.'],
  typeAnswer: ['Type my answer', 'Antwort tippen', 'Écrire ma réponse', 'Scrivere la risposta'],
  // "alert", not "talk to": the robot has no voice link to the manager (docs/night/NIGHT-CALL.md)
  talkManager: ['Alert the manager', 'Hotelleitung benachrichtigen', 'Prévenir le responsable', 'Avvisare il responsabile'],
  // B2/B3 (addendum, 5 Dec): "two ways" during the questions, and the call button beside a phone number
  twoContinue: ['Continue with the questions', 'Mit den Fragen weitermachen', 'Continuer avec les questions', 'Continuare con le domande'],
  callManager: ['Call the manager', 'Hotelleitung rufen', 'Appeler le responsable', 'Chiamare il responsabile'],
  callSentP: ['I have alerted the manager. Please wait here.', 'Ich habe die Hotelleitung benachrichtigt. Bitte warten Sie hier.',
    'J’ai prévenu le responsable. Veuillez patienter ici.', 'Ho avvisato il responsabile. Attenda qui, per favore.'],
  send: ['Send', 'Senden', 'Envoyer', 'Invia'],
  typeHint: ['Type one of the answers, or “I don’t know”.', 'Tippen Sie eine der Antworten oder «Ich weiss es nicht».',
    'Tapez l’une des réponses, ou «\u00a0Je ne sais pas\u00a0».', 'Digiti una delle risposte, o «Non lo so».'],
  backToAnswers: ['Back to the answers', 'Zurück zu den Antworten', 'Retour aux réponses', 'Tornare alle risposte'],
  answerPh: ['Your answer', 'Ihre Antwort', 'Votre réponse', 'La Sua risposta'],
  tellElse: ['Something else to tell Hemy?', 'Hemy etwas anderes sagen?', 'Autre chose à dire à Hemy\u00a0?', 'Altro da dire a Hemy?'],
  sayH: ['What would you like to tell me?', 'Was möchten Sie mir sagen?', 'Que voulez-vous me dire\u00a0?', 'Che cosa vuole dirmi?'],
  sayPh: ['For example: I didn’t go to the bar', 'Zum Beispiel: Ich war nicht an der Bar', 'Par exemple\u00a0: je n’ai rien pris au bar', 'Per esempio: non ho preso niente al bar'],
  sayThanks: ['Thank you, noted.', 'Danke, notiert.', 'Merci, c’est noté.', 'Grazie, ne prendo nota.'],
  confirmNo: ['No, show the answers', 'Nein, Antworten zeigen', 'Non, voir les réponses', 'No, vedere le risposte'],
  newKeyUntil: ['New key, valid until', 'Neuer Schlüssel, gültig bis', 'Nouvelle clé, valable jusqu’à', 'Nuova chiave, valida fino alle'],
  tonightUntil: ['Tonight only, until', 'Nur heute Nacht, bis', 'Cette nuit seulement, jusqu’à', 'Solo stanotte, fino alle'],
  fullMsg: ['Your new key works until you check out. Your lost card no longer works.', 'Ihr neuer Schlüssel gilt bis zum Check-out. Ihre verlorene Karte funktioniert nicht mehr.',
    'Votre nouvelle clé fonctionne jusqu’à votre départ. La carte perdue ne fonctionne plus.', 'La nuova chiave funziona fino al check-out. La carta persa non funziona più.'],
  limitedMsg: ['Your key works for tonight. We sent a short note to the e-mail of your booking.', 'Ihr Schlüssel gilt für heute Nacht. Wir haben eine kurze Nachricht an die E-Mail-Adresse Ihrer Buchung geschickt.',
    'Votre clé fonctionne pour cette nuit. Nous avons envoyé un court message à l’e-mail de votre réservation.', 'La chiave funziona per stanotte. Abbiamo inviato un breve messaggio all’e-mail della prenotazione.'],
  yourDoor: ['Your door', 'Ihre Tür', 'Votre porte', 'La Sua porta'],
  yourDoorV: ['Hold the card to the lock until the light turns green.', 'Halten Sie die Karte ans Schloss, bis das Licht grün wird.',
    'Tenez la carte contre la serrure jusqu’à ce que la lumière soit verte.', 'Tenga la carta contro la serratura finché la luce diventa verde.'],
  oldCard: ['Your old card', 'Ihre alte Karte', 'Votre ancienne carte', 'La vecchia carta'],
  oldCardV: ['It no longer works.', 'Sie funktioniert nicht mehr.', 'Elle ne fonctionne plus.', 'Non funziona più.'],
  limKeyV: ['Works until {time}.', 'Gilt bis {time}.', 'Valable jusqu’à {time}.', 'Valida fino alle {time}.'],
  aMessage: ['A message', 'Eine Nachricht', 'Un message', 'Un messaggio'],
  aMessageV: ['We sent “Was this you?” to the e-mail of the booking.', 'Wir haben «Waren Sie das?» an die E-Mail-Adresse der Buchung geschickt.',
    'Nous avons envoyé «\u00a0Était-ce vous\u00a0?\u00a0» à l’e-mail de la réservation.', 'Abbiamo inviato «Era Lei?» all’e-mail della prenotazione.'],
  inMorning: ['In the morning', 'Am Morgen', 'Le matin', 'Domattina'],
  // R7 (5 Dec): Hemy never asks for a passport or an ID; the same words as the server's limited key text (i18n.py)
  inMorningV: ['The reception will confirm your stay with you at breakfast.', 'Die Rezeption bestätigt Ihren Aufenthalt beim Frühstück kurz mit Ihnen.',
    'La réception confirmera votre séjour avec vous au petit-déjeuner.', 'A colazione la reception confermerà con Lei il soggiorno.'],
  humanH: ['The manager will help you.', 'Die Hotelleitung hilft Ihnen.', 'Le responsable va vous aider.', 'Il responsabile La aiuterà.'],
  humanP: ['This is routine when I can’t be sure on my own. Everything is fine.', 'Das ist üblich, wenn ich mir allein nicht sicher sein kann. Es ist alles in Ordnung.',
    'C’est l’usage quand je ne peux pas en être sûr tout seul. Tout va bien.', 'È la prassi quando da solo non posso esserne sicuro. Va tutto bene.'],
  // "Someone is on duty all night" was not true: the manager is on call (jury critics, 4 Dec)
  humanCallL: ['Please call', 'Bitte anrufen', 'Appelez', 'Chiami'],
  humanCallV: ['The manager is on call. Please use the phone at the reception.', 'Die Hotelleitung ist telefonisch erreichbar. Bitte nutzen Sie das Telefon an der Rezeption.',
    'Le responsable est joignable. Veuillez utiliser le téléphone de la réception.', 'Il responsabile è reperibile. Usi il telefono della reception, per favore.'],
  // the night call (docs/night/NIGHT-CALL.md): Hemy has alerted the manager, the guest stays at Hemy
  callP: ['Please stay here with me. This is routine when I can’t be sure on my own.', 'Bitte bleiben Sie hier bei mir. Das ist üblich, wenn ich mir allein nicht sicher sein kann.',
    'Restez ici avec moi, s’il vous plaît. C’est l’usage quand je ne peux pas en être sûr tout seul.', 'Rimanga qui con me, per favore. È la prassi quando da solo non posso esserne sicuro.'],
  stCalling: ['I have alerted the manager.', 'Ich habe die Hotelleitung benachrichtigt.', 'J’ai prévenu le responsable.', 'Ho avvisato il responsabile.'],
  stSeen: ['The manager has your request.', 'Die Hotelleitung hat Ihre Anfrage erhalten.', 'Le responsable a reçu votre demande.', 'Il responsabile ha ricevuto la Sua richiesta.'],
  stOpen: ['Your request stays open.', 'Ihre Anfrage bleibt offen.', 'Votre demande reste ouverte.', 'La Sua richiesta resta aperta.'],
  comingH: ['The manager is on the way.', 'Die Hotelleitung ist unterwegs.', 'Le responsable arrive.', 'Il responsabile sta arrivando.'],
  comingP: ['Please take a seat in the lobby.', 'Bitte nehmen Sie in der Lobby Platz.', 'Veuillez vous asseoir dans le hall.', 'Si accomodi nella hall, per favore.'],
  fallbackP: ['Please call the manager from the phone at the reception.', 'Bitte rufen Sie die Hotelleitung vom Telefon an der Rezeption aus an.',
    'Veuillez appeler le responsable avec le téléphone de la réception.', 'Chiami il responsabile dal telefono della reception, per favore.'],
  relH: ['The manager has released your key.', 'Die Hotelleitung hat Ihren Schlüssel freigegeben.', 'Le responsable a débloqué votre clé.', 'Il responsabile ha sbloccato la Sua chiave.'],
  relP: ['It works until {time}.', 'Er gilt bis {time}.', 'Elle est valable jusqu’à {time}.', 'È valida fino alle {time}.'],
  nightNumber: ['Night number', 'Nachtnummer', 'Numéro de nuit', 'Numero notturno'],
  backToStart: ['Back to start', 'Zum Start', 'Retour au début', 'Tornare all’inizio'],
  deskH: ['Please ask at the reception.', 'Bitte fragen Sie an der Rezeption.', 'Veuillez demander à la réception.', 'Chieda alla reception, per favore.'],
  deskP: ['I couldn’t finish this on my own. Everything is fine.', 'Das konnte ich nicht allein abschliessen. Es ist alles in Ordnung.',
    'Je n’ai pas pu terminer seul. Tout va bien.', 'Non sono riuscito a finire da solo. Va tutto bene.'],
  reception: ['Reception', 'Rezeption', 'Réception', 'Reception'],
  receptionV: ['Staffed 06:30–23:00, right next to me.', 'Besetzt 06:30–23:00, gleich neben mir.', 'Ouverte 06:30–23:00, juste à côté de moi.', 'Aperta 06:30–23:00, proprio accanto a me.'],

  // ---------------------------------------------------------------- wave 2 (docs/night/WAVE2.md 3.3, 4.2, 5.3): verbatim
  // French: the space before ? ! : ; and inside « » is a no-break space (U+00A0), FR-IT.md defect 6.
  micTap: ['Tap and speak', 'Tippen und sprechen', 'Touchez et parlez', 'Tocchi e parli'],
  micListening: ['Listening… tap to stop', 'Ich höre zu. Zum Beenden tippen.', 'J’écoute… touchez pour arrêter', 'La ascolto… tocchi per fermare'],
  // T6 (5 Dec): what speaking does: one of the answers on the screen, or "I don't know" (never a free claim)
  answerSayHint: ['Or tap the microphone and say one of the answers shown, or “I don’t know”.', 'Oder tippen Sie aufs Mikrofon und sagen Sie eine der gezeigten Antworten oder «Ich weiss es nicht».',
    'Ou touchez le micro et dites l’une des réponses affichées, ou «\u00a0Je ne sais pas\u00a0».', 'Oppure tocchi il microfono e dica una delle risposte mostrate, o «Non lo so».'],
  heardHint: ['Correct? Tap Yes, or wait a moment.', 'Stimmt das? Tippen Sie auf Ja oder warten Sie kurz.',
    'C’est juste ? Touchez Oui ou attendez un instant.', 'È giusto? Tocchi Sì o attenda un attimo.'],
  // R9: after a touch the countdown stops; only Yes or No goes on
  heardHintTap: ['Correct? Tap Yes or No.', 'Stimmt das? Tippen Sie auf Ja oder Nein.', 'C’est juste\u00a0? Touchez Oui ou Non.', 'È giusto? Tocchi Sì o No.'],
  sayAgain: ['Say it again', 'Nochmals sagen', 'Le redire', 'Ripetere'],
  voiceDown: ['Speech is not available right now. Please tap your answer.', 'Die Spracheingabe ist gerade nicht verfügbar. Bitte tippen Sie auf Ihre Antwort.',
    'La saisie vocale n’est pas disponible pour le moment. Veuillez toucher votre réponse.', 'Al momento l’input vocale non è disponibile. Tocchi la Sua risposta, per favore.'],
  voiceDenied: ['The microphone is off. Please tap your answer.', 'Das Mikrofon ist aus. Bitte tippen Sie auf Ihre Antwort.',
    'Le micro est désactivé. Veuillez toucher votre réponse.', 'Il microfono è disattivato. Tocchi la Sua risposta, per favore.'],
  roomSayHint: ['Or tap the microphone and say the number.', 'Oder tippen Sie aufs Mikrofon und sagen Sie die Nummer.',
    'Ou touchez le micro et dites le numéro.', 'Oppure tocchi il microfono e dica il numero.'],
  roomHeard: ['Room {room}: is that right?', 'Zimmer {room}: Stimmt das?', 'Chambre {room} : c’est bien cela ?', 'Camera {room}: è corretto?'],
  roomHeardNone: ['Sorry, I didn’t catch the number. Please say it again or type it.', 'Entschuldigung, die Nummer habe ich nicht verstanden. Bitte sagen Sie sie nochmals oder tippen Sie sie ein.',
    'Pardon, je n’ai pas compris le numéro. Veuillez le redire ou le taper.', 'Mi scusi, non ho capito il numero. Lo ripeta o lo digiti, per favore.'],
  roomTapsOnly: ['Please type the number on your door.', 'Bitte tippen Sie die Nummer Ihrer Zimmertür ein.', 'Veuillez taper le numéro de votre porte.', 'Digiti il numero della Sua porta, per favore.'],
  // R11 (T4, 5 Dec): the microphone stays after a failed turn; these lines say what happened
  micNone: ['I did not hear anything. Tap and try again.', 'Ich habe nichts gehört. Tippen Sie und versuchen Sie es nochmals.',
    'Je n’ai rien entendu. Touchez et réessayez.', 'Non ho sentito nulla. Tocchi e riprovi.'],
  micAgain: ['That did not work. Tap the microphone to try again.', 'Das hat nicht geklappt. Tippen Sie nochmals aufs Mikrofon.',
    'Cela n’a pas fonctionné. Touchez à nouveau le micro.', 'Non ha funzionato. Tocchi di nuovo il microfono.'],
  micBlocked: ['The microphone is blocked. Allow it in the browser’s site settings, then tap it again.', 'Das Mikrofon ist blockiert. Erlauben Sie es in den Website-Einstellungen des Browsers und tippen Sie dann nochmals darauf.',
    'Le micro est bloqué. Autorisez-le dans les paramètres du site du navigateur, puis touchez-le à nouveau.', 'Il microfono è bloccato. Lo consenta nelle impostazioni del sito del browser, poi lo tocchi di nuovo.'],
  micBlockedShort: ['The microphone is blocked in this browser.', 'Das Mikrofon ist in diesem Browser blockiert.', 'Le micro est bloqué dans ce navigateur.', 'Il microfono è bloccato in questo browser.'],
  micNoDevice: ['There is no microphone here. Please tap instead.', 'Hier gibt es kein Mikrofon. Bitte tippen Sie stattdessen.',
    'Il n’y a pas de micro ici. Veuillez toucher l’écran à la place.', 'Qui non c’è un microfono. Tocchi lo schermo, per favore.'],
  micOff: ['Microphone off', 'Mikrofon aus', 'Micro coupé', 'Microfono spento'],
  // R8: the speaker button on the home screen (Hemy's voice for this visit)
  speakOff: ['Turn my voice off', 'Meine Stimme ausschalten', 'Couper ma voix', 'Disattivare la mia voce'],
  speakOn: ['Turn my voice on', 'Meine Stimme einschalten', 'Activer ma voix', 'Attivare la mia voce'],
  homeMicHint: ['Tap and tell me what you need.', 'Tippen Sie und sagen Sie mir, was Sie brauchen.', 'Touchez et dites-moi ce dont vous avez besoin.', 'Tocchi e mi dica di che cosa ha bisogno.'],
  // 5 Dec 13:45: say hello in your language; Hemy shows the language heard and answers in it (HELLO in kiosk.js)
  helloHint: ['Tap and say hello in your language.', 'Tippen und Hallo sagen, in Ihrer Sprache.', 'Touchez et dites bonjour dans votre langue.', 'Tocchi e dica buongiorno nella Sua lingua.'],
  helloSay: ['Tap the microphone and say hello in your language. I will answer in it.', 'Tippen Sie auf das Mikrofon und sagen Sie Hallo in Ihrer Sprache. Ich antworte in derselben Sprache.', 'Touchez le microphone et dites bonjour dans votre langue. Je vous répondrai dans la même langue.', 'Tocchi il microfono e dica buongiorno nella Sua lingua. Le risponderò nella stessa lingua.'],
  helloWhich: ['Which language shall I speak?', 'Welche Sprache soll ich sprechen?', 'Quelle langue dois-je parler\u00a0?', 'Quale lingua devo parlare?'],
  lkFromAsk: ['I’ll help you with your key.', 'Ich helfe Ihnen mit Ihrem Schlüssel.', 'Je vous aide pour votre clé.', 'La aiuto con la Sua chiave.'],
  openNote: ['Only for testing: your answer changes nothing here and is deleted after the test.', 'Nur für den Test: Ihre Antwort ändert hier nichts und wird nach dem Test gelöscht.',
    'Uniquement pour le test : votre réponse ne change rien ici et sera effacée après le test.', 'Solo per il test: la Sua risposta non cambia nulla qui e viene cancellata dopo il test.'],
  openPh: ['Your answer (optional)', 'Ihre Antwort (freiwillig)', 'Votre réponse (facultatif)', 'La Sua risposta (facoltativa)'],
  skip: ['Skip', 'Überspringen', 'Passer', 'Salta'],
};

const IDX = { en: 0, de: 1, fr: 2, it: 3 };

export function t(key, lang, slots) {
  const row = T[key];
  if (!row) return key;
  // a language without a column here looks in its own table first (strings.extra.js), then English
  let s = IDX[lang] !== undefined ? row[IDX[lang]]
    : (MORE[lang] ? MORE[lang][key] : (EXTRA[lang] ? EXTRA[lang][key] : undefined));
  if (s === undefined || s === null) s = row[0];
  if (slots) s = s.replace(/\{(\w+)\}/g, (m, k) => (slots[k] !== undefined && slots[k] !== null ? String(slots[k]) : ''));
  return s;
}

// ---------------------------------------------------------------- dates (own tables: no Intl/ICU dependency on the robot)
const WD = {
  en: ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
  de: ['Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag'],
  fr: ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi'],
  it: ['domenica', 'lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato'],
};
const WDS = {
  en: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
  de: ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'],
  fr: ['dim.', 'lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.'],
  it: ['dom', 'lun', 'mar', 'mer', 'gio', 'ven', 'sab'],
};
const MO = {
  en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
  de: ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'],
  fr: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
  it: ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre'],
};
const MOS = {
  en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  de: ['Jan.', 'Feb.', 'März', 'Apr.', 'Mai', 'Juni', 'Juli', 'Aug.', 'Sept.', 'Okt.', 'Nov.', 'Dez.'],
  fr: ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'],
  it: ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic'],
};

// the extra screen languages bring their own day and month names
Object.keys(EXTRA_DATES).forEach((lg) => {
  const x = EXTRA_DATES[lg];
  if (!WD[lg]) { WD[lg] = x.wd; WDS[lg] = x.wds; MO[lg] = x.mo; MOS[lg] = x.mos; }
});

Object.assign(WD, MORE_DATES.WD); Object.assign(WDS, MORE_DATES.WDS);   // Russian and Dutch
Object.assign(MO, MORE_DATES.MO); Object.assign(MOS, MORE_DATES.MOS);

// "2026-12-06" or an ISO timestamp -> {y, m (1-12), d, wd (0=Sunday), hh, mm} read from the string itself (hotel wall time)
export function parseDay(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2}))?/.exec(String(s || ''));
  if (!m) return null;
  const y = +m[1]; const mo = +m[2]; const d = +m[3];
  const wd = new Date(Date.UTC(y, mo - 1, d)).getUTCDay();
  return { y, m: mo, d, wd, hh: m[4] || null, mm: m[5] || null, time: m[4] ? m[4] + ':' + m[5] : null };
}

// "Sunday 6 December" / "Sonntag, 6. Dezember" / "dimanche 6 décembre" / "domenica 6 dicembre"
export function longDate(s, lang) {
  const p = parseDay(s);
  if (!p) return '';
  const wd = WD[lang] || WD.en; const mo = MO[lang] || MO.en;
  // no-break spaces: a date never splits across lines
  if (lang === 'de') return `${wd[p.wd]}, ${p.d}. ${mo[p.m - 1]}`;
  return `${wd[p.wd]} ${p.d} ${mo[p.m - 1]}`;
}

// "Sun 6 Dec" / "So, 6. Dez." / "dim. 6 déc." / "dom 6 dic"
export function shortDate(s, lang) {
  const p = parseDay(s);
  if (!p) return '';
  const wd = WDS[lang] || WDS.en; const mo = MOS[lang] || MOS.en;
  if (lang === 'de') return `${wd[p.wd]}, ${p.d}. ${mo[p.m - 1]}`;
  return `${wd[p.wd]} ${p.d} ${mo[p.m - 1]}`;
}

// "4 – 6 Dec" style range for the booking matches
export function dayRange(a, b, lang) {
  const p = parseDay(a); const q = parseDay(b);
  if (!p || !q) return '';
  const wd = WDS[lang] || WDS.en; const mo = MOS[lang] || MOS.en;
  const dd = (x) => (lang === 'de' ? `${wd[x.wd]}, ${x.d}.` : `${wd[x.wd]} ${x.d}`);
  if (p.m === q.m) return `${dd(p)} – ${dd(q)} ${mo[q.m - 1]}`;
  return `${dd(p)} ${mo[p.m - 1]} – ${dd(q)} ${mo[q.m - 1]}`;
}

// "12 March 1988" in each language
export function birthDate(s, lang) {
  const p = parseDay(s);
  if (!p) return String(s || '');
  const mo = MO[lang] || MO.en;
  if (lang === 'de') return `${p.d}. ${mo[p.m - 1]} ${p.y}`;
  return `${p.d} ${mo[p.m - 1]} ${p.y}`;
}

export function monthYear(s) {
  const p = parseDay(s);
  return p ? String(p.m).padStart(2, '0') + '/' + p.y : String(s || '');
}

export function floorText(floor, lang) {
  const f = Number(floor);
  if (lang === 'fr') return f === 1 ? '1er' : f + 'e';
  return String(f);
}

// ---------------------------------------------------------------- countries and room types (synthetic data uses these)
const COUNTRY = {
  CHE: ['Switzerland', 'Schweiz', 'Suisse', 'Svizzera'],
  DEU: ['Germany', 'Deutschland', 'Allemagne', 'Germania'],
  AUT: ['Austria', 'Österreich', 'Autriche', 'Austria'],
  FRA: ['France', 'Frankreich', 'France', 'Francia'],
  BEL: ['Belgium', 'Belgien', 'Belgique', 'Belgio'],
  ITA: ['Italy', 'Italien', 'Italie', 'Italia'],
  GBR: ['United Kingdom', 'Vereinigtes Königreich', 'Royaume-Uni', 'Regno Unito'],
  IRL: ['Ireland', 'Irland', 'Irlande', 'Irlanda'],
  NLD: ['Netherlands', 'Niederlande', 'Pays-Bas', 'Paesi Bassi'],
  USA: ['United States', 'Vereinigte Staaten', 'États-Unis', 'Stati Uniti'],
};
export function countryName(code, lang) {
  const row = COUNTRY[String(code || '').toUpperCase()];
  const more = MORE_COUNTRY[lang] && MORE_COUNTRY[lang][String(code || '').toUpperCase()];
  return more || (row ? row[IDX[lang] || 0] : String(code || ''));
}

const ROOM_TYPE = {
  'Single, courtyard': ['Single, courtyard', 'Einzelzimmer, Hof', 'Simple, côté cour', 'Singola, cortile'],
  'Double, courtyard': ['Double, courtyard', 'Doppelzimmer, Hof', 'Double, côté cour', 'Doppia, cortile'],
  'Double, street': ['Double, street', 'Doppelzimmer, Strasse', 'Double, côté rue', 'Doppia, strada'],
  'Twin, street': ['Twin, street', 'Zweibettzimmer, Strasse', 'Lits jumeaux, côté rue', 'Doppia a due letti, strada'],
  'Superior double, Rhine view': ['Superior double, Rhine view', 'Superior Doppelzimmer, Rheinblick', 'Double supérieure, vue sur le Rhin', 'Doppia superior, vista Reno'],
  'Family room, courtyard': ['Family room, courtyard', 'Familienzimmer, Hof', 'Chambre familiale, côté cour', 'Camera familiare, cortile'],
};
export function roomType(s, lang) {
  const row = ROOM_TYPE[s];
  const more = MORE_ROOM_TYPE[lang] && MORE_ROOM_TYPE[lang][s];
  return more || (row ? row[IDX[lang] || 0] : String(s || ''));
}
