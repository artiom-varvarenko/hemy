// Language lab: fixed strings in English, Deutsch, Français, Italiano (polite forms: Sie, vous, Lei; Swiss spelling,
// ss and never ß). The voice lines follow docs/voice/VOICE.md 6.4; native speakers have not reviewed them yet.
// API text never comes from here; it is set with textContent.

export const LANGS = ['en', 'de', 'fr', 'it'];
export const NAMES = { en: 'English', de: 'Deutsch', fr: 'Français', it: 'Italiano' };

const T = {
  title: ['Language lab', 'Sprachlabor', 'Laboratoire des langues', 'Laboratorio linguistico'],
  intro: ['Speak to Hemy in any language.', 'Sprechen Sie mit Hemy in Ihrer Sprache.', 'Parlez à Hemy dans votre langue.', 'Parli con Hemy nella Sua lingua.'],
  introRule: [
    'Hemy changes language only after {s} s of speech and {p} % certainty. Below that, it asks.',
    'Hemy wechselt die Sprache erst nach {s} s Sprechzeit und {p} % Sicherheit. Darunter fragt Hemy nach.',
    'Hemy ne change de langue qu’après {s} s de parole et {p} % de certitude. En dessous, il demande.',
    'Hemy cambia lingua solo dopo {s} s di parlato e il {p} % di certezza. Sotto, chiede.',
  ],
  introLangs: [
    'Answers in English, Deutsch, Français or Italiano. Swiss German gets German, written the Swiss way.',
    'Antworten auf Deutsch, English, Français oder Italiano. Schweizerdeutsch bekommt Deutsch in Schweizer Schreibweise.',
    'Réponses en français, Deutsch, English ou Italiano. Le suisse allemand reçoit de l’allemand, à la suisse.',
    'Risposte in italiano, Deutsch, English o Français. Lo svizzero tedesco riceve il tedesco, scritto alla svizzera.',
  ],
  tap: ['Tap and speak', 'Tippen und sprechen', 'Touchez et parlez', 'Tocchi e parli'],
  tapHint: ['or hold to talk', 'oder gedrückt halten', 'ou maintenez pour parler', 'oppure tenga premuto'],
  listening: ['I’m listening …', 'Ich höre zu …', 'Je vous écoute …', 'La ascolto …'],
  listenHint: ['Tap to finish', 'Tippen zum Beenden', 'Touchez pour terminer', 'Tocchi per finire'],
  holdHint: ['Release to send', 'Loslassen zum Senden', 'Relâchez pour envoyer', 'Rilasci per inviare'],
  moment: ['One moment …', 'Einen Moment …', 'Un instant …', 'Un momento …'],
  speaking: ['Hemy is speaking', 'Hemy spricht', 'Hemy parle', 'Hemy sta parlando'],
  speakHint: ['Tap to interrupt', 'Tippen zum Unterbrechen', 'Touchez pour interrompre', 'Tocchi per interrompere'],
  privacy: [
    'I only listen while the ring is lit. Your voice is not stored.',
    'Ich höre nur zu, solange der Ring leuchtet. Ihre Stimme wird nicht gespeichert.',
    'J’écoute seulement quand l’anneau est allumé. Votre voix n’est pas enregistrée.',
    'Ascolto solo quando l’anello è acceso. La Sua voce non viene registrata.',
  ],
  heard: ['Heard', 'Gehört', 'Entendu', 'Sentito'],
  silence: ['Silence', 'Stille', 'Silence', 'Silenzio'],
  certainty: ['certainty', 'Sicherheit', 'certitude', 'certezza'],
  speech: ['speech', 'Sprechzeit', 'parole', 'parlato'],
  gateP: ['acts from {p} %', 'ab {p} %', 'dès {p} %', 'da {p} %'],
  gateS: ['acts from {s} s', 'ab {s} s', 'dès {s} s', 'da {s} s'],
  others: ['Other languages heard', 'Weitere gehörte Sprachen', 'Autres langues entendues', 'Altre lingue sentite'],
  gates: ['Switch at {p} % and {s} s', 'Wechsel ab {p} % und {s} s', 'Changement dès {p} % et {s} s', 'Cambio dal {p} % e {s} s'],
  trySay: ['Try saying', 'Sagen Sie zum Beispiel', 'Dites par exemple', 'Dica per esempio'],
  youSaid: ['You said', 'Sie sagten', 'Vous avez dit', 'Ha detto'],
  hemy: ['Hemy', 'Hemy', 'Hemy', 'Hemy'],
  answersIn: ['Hemy answers in', 'Hemy antwortet auf', 'Hemy répond en', 'Hemy risponde in'],
  srcNone: ['Not chosen yet: Hemy listens first.', 'Noch nicht gewählt: Hemy hört zuerst zu.', 'Pas encore choisie : Hemy écoute d’abord.', 'Non ancora scelta: Hemy prima ascolta.'],
  srcVoice: ['{name}, chosen by voice. Tap to change.', '{name}, per Stimme gewählt. Tippen zum Ändern.', '{name}, choisi à la voix. Touchez pour changer.', '{name}, scelto dalla voce. Tocchi per cambiare.'],
  srcTap: ['{name}, locked: you chose it.', '{name}, fixiert: von Ihnen gewählt.', '{name}, verrouillé : votre choix.', '{name}, bloccato: scelto da Lei.'],
  srcExplicit: ['{name}, locked: you asked for it.', '{name}, fixiert: auf Ihren Wunsch.', '{name}, verrouillé : à votre demande.', '{name}, bloccato: su Sua richiesta.'],
  srcAuto: ['{name}, taken after a pause. Tap to change.', '{name}, nach einer Pause übernommen. Tippen zum Ändern.', '{name}, pris après une pause. Touchez pour changer.', '{name}, preso dopo una pausa. Tocchi per cambiare.'],
  // decisions and reasons (the decision line)
  dSwitch: ['switched', 'gewechselt', 'changé', 'cambiato'],
  dStay: ['kept', 'beibehalten', 'conservé', 'mantenuto'],
  dAsk: ['asked', 'nachgefragt', 'demandé', 'chiesto'],
  dLocked: ['locked', 'fixiert', 'verrouillé', 'bloccato'],
  dExplicit: ['on request', 'auf Wunsch', 'sur demande', 'su richiesta'],
  dTap: ['tapped', 'getippt', 'touché', 'toccato'],
  dAuto: ['after a pause', 'nach Pause', 'après une pause', 'dopo una pausa'],
  rShort: ['too short to decide', 'zu kurz zum Entscheiden', 'trop court pour décider', 'troppo breve per decidere'],
  rUnsure: ['not sure enough', 'nicht sicher genug', 'pas assez sûr', 'non abbastanza sicuro'],
  rSlavic: ['close pair, needs {s} s', 'ähnliches Paar, braucht {s} s', 'paire proche, il faut {s} s', 'coppia vicina, servono {s} s'],
  rUnsupported: ['not one of Hemy’s languages', 'keine von Hemys Sprachen', 'pas une langue de Hemy', 'non è una lingua di Hemy'],
  rNoSpeech: ['no speech', 'keine Sprache', 'pas de parole', 'nessun parlato'],
  rNotUnderstood: ['not understood', 'nicht verstanden', 'pas compris', 'non capito'],
  rShortOffer: ['too short to switch: tap the language', 'zu kurz zum Wechseln: Sprache antippen', 'trop court pour changer : touchez la langue', 'troppo breve per cambiare: tocchi la lingua'],
  rPending: ['once: waits for a second turn', 'einmal: wartet auf eine zweite Runde', 'une fois : attend un deuxième tour', 'una volta: aspetta un secondo turno'],
  // VOICE.md 6.4
  noSpeech: ['I didn’t hear anything. Tap the microphone and speak.', 'Ich habe nichts gehört. Tippen Sie auf das Mikrofon und sprechen Sie.', 'Je n’ai rien entendu. Touchez le micro et parlez.', 'Non ho sentito nulla. Tocchi il microfono e parli.'],
  notUnderstood: ['Sorry, I didn’t catch that. Please say it again.', 'Entschuldigung, das habe ich nicht verstanden. Bitte noch einmal.', 'Pardon, je n’ai pas compris. Pouvez-vous répéter ?', 'Mi scusi, non ho capito. Può ripetere?'],
  askLang: ['Which language would you like?', 'Welche Sprache möchten Sie?', 'Quelle langue souhaitez-vous ?', 'Quale lingua preferisce?'],
  offer: ['Continue in English?', 'Auf Deutsch weiter?', 'Continuer en français ?', 'Continuare in italiano?'],
  confirm: ['Of course, I’ll speak English.', 'Grüezi! Gerne spreche ich Deutsch mit Ihnen.', 'Volontiers, je parle français.', 'Volentieri, parlo italiano.'],
  heardLine: ['I heard {name}. I speak English, German, French and Italian.', 'Ich habe {name} gehört. Ich spreche Deutsch, Englisch, Französisch und Italienisch.', 'J’ai entendu {name}. Je parle français, allemand, anglais et italien.', 'Ho sentito {name}. Parlo italiano, tedesco, francese e inglese.'],
  fourLangs: ['I speak English, German, French and Italian.', 'Ich spreche Deutsch, Englisch, Französisch und Italienisch.', 'Je parle français, allemand, anglais et italien.', 'Parlo italiano, tedesco, francese e inglese.'],
  swiss: ['Swiss German recognised: answer in Standard German', 'Schweizerdeutsch erkannt – Antwort auf Hochdeutsch', 'Suisse allemand reconnu : réponse en allemand standard', 'Svizzero tedesco riconosciuto: risposta in tedesco standard'],
  oneAtATime: ['One person at a time, please.', 'Bitte eine Person nach der anderen.', 'Une personne à la fois, s’il vous plaît.', 'Una persona alla volta, per favore.'],
  fallback: ['Please ask at the reception.', 'Bitte fragen Sie an der Rezeption.', 'Veuillez vous adresser à la réception.', 'Si rivolga alla reception, per favore.'],
  more: ['More languages', 'Weitere Sprachen', 'Autres langues', 'Altre lingue'],
  otherwise: ['Otherwise Hemy continues in {name}.', 'Sonst spricht Hemy auf {name} weiter.', 'Sinon, Hemy continue en {name}.', 'Altrimenti Hemy continua in {name}.'],
  newGuest: ['New guest', 'Neuer Gast', 'Nouveau client', 'Nuovo ospite'],
  again: ['Say it again', 'Nochmals sagen', 'Répéter', 'Ripetere'],
  turns: ['Turns', 'Verlauf', 'Tours', 'Turni'],
  testEngine: ['Test engine: no live recognition', 'Testmodus: keine Live-Erkennung', 'Moteur de test : pas de reconnaissance en direct', 'Motore di prova: nessun riconoscimento dal vivo'],
  // errors
  eInsecure: ['The microphone needs a secure page.', 'Das Mikrofon braucht eine sichere Seite.', 'Le micro a besoin d’une page sécurisée.', 'Il microfono richiede una pagina sicura.'],
  eInsecureHow: ['Open this page at localhost or over https.', 'Öffnen Sie diese Seite über localhost oder https.', 'Ouvrez cette page via localhost ou https.', 'Apra questa pagina tramite localhost o https.'],
  eDenied: ['The microphone is blocked. Allow it in the browser, then tap again.', 'Das Mikrofon ist gesperrt. Erlauben Sie es im Browser und tippen Sie nochmals.', 'Le micro est bloqué. Autorisez-le dans le navigateur, puis touchez à nouveau.', 'Il microfono è bloccato. Lo consenta nel browser e tocchi di nuovo.'],
  eNoMic: ['No microphone found.', 'Kein Mikrofon gefunden.', 'Aucun micro trouvé.', 'Nessun microfono trovato.'],
  eOffline: ['Voice is offline. Please use the buttons.', 'Die Sprachfunktion ist offline. Bitte nutzen Sie die Tasten.', 'La voix est hors ligne. Utilisez les boutons.', 'La voce non è disponibile. Usi i pulsanti.'],
  eLoading: ['Voice is starting. One moment, please.', 'Die Sprachfunktion startet. Einen Moment, bitte.', 'La voix démarre. Un instant, s’il vous plaît.', 'La voce si sta avviando. Un momento, per favore.'],
  eNetwork: ['No connection to Hemy’s voice.', 'Keine Verbindung zu Hemys Stimme.', 'Pas de connexion à la voix de Hemy.', 'Nessuna connessione con la voce di Hemy.'],
  eTooLong: ['That was too long for one turn. Please keep it short.', 'Das war zu lang für eine Runde. Bitte kurz halten.', 'C’était trop long. Soyez bref, s’il vous plaît.', 'Era troppo lungo. Sia breve, per favore.'],
  eVoiceOff: ['Hemy’s voice is off. The answer is on the screen.', 'Hemys Stimme ist aus. Die Antwort steht auf dem Bildschirm.', 'La voix de Hemy est coupée. La réponse est à l’écran.', 'La voce di Hemy è spenta. La risposta è sullo schermo.'],
};

const I = { en: 0, de: 1, fr: 2, it: 3 };
// Lines to read aloud on the fresh page (a little over 2 s of speech each). The Swiss German line is Zurich German.
export const TRY = [
  { lang: 'de', text: 'Guten Abend, wann gibt es morgen Frühstück?' },
  { lang: 'gsw', text: 'Grüezi mitenand, wänn gits morn Zmorge?' },
  { lang: 'fr', text: 'Bonsoir, à quelle heure est le petit-déjeuner ?' },
  { lang: 'it', text: 'Buonasera, a che ora è la colazione domani?' },
  { lang: 'es', text: 'Buenas noches, ¿a qué hora es el desayuno?' },
];

export function t(key, lang, slots) {
  const row = T[key];
  if (!row) return key;
  let s = row[I[lang] === undefined ? 0 : I[lang]];
  if (slots) s = s.replace(/\{(\w+)\}/g, (m, k) => (slots[k] === undefined ? m : String(slots[k])));
  return s;
}

// Autonyms (a language's own name) for Whisper's labels. Flags are never shown.
const AUTONYMS = {
  en: 'English', de: 'Deutsch', fr: 'Français', it: 'Italiano', es: 'Español', pt: 'Português', nl: 'Nederlands',
  ru: 'Русский', uk: 'Українська', ar: 'العربية', zh: '中文', ja: '日本語', tr: 'Türkçe', pl: 'Polski',
  lb: 'Lëtzebuergesch', sv: 'Svenska', da: 'Dansk', no: 'Norsk', nn: 'Nynorsk', af: 'Afrikaans', yi: 'ייִדיש',
  ko: '한국어', cs: 'Čeština', hu: 'Magyar', el: 'Ελληνικά', ro: 'Română', fi: 'Suomi', he: 'עברית', hi: 'हिन्दी',
  sk: 'Slovenčina', sl: 'Slovenščina', hr: 'Hrvatski', sr: 'Српски', bs: 'Bosanski', sq: 'Shqip', fa: 'فارسی',
  ca: 'Català', gl: 'Galego', eu: 'Euskara', is: 'Íslenska', et: 'Eesti', lv: 'Latviešu', lt: 'Lietuvių',
  bg: 'Български', mk: 'Македонски', be: 'Беларуская', ka: 'ქართული', hy: 'Հայերեն', az: 'Azərbaycan',
  kk: 'Қазақ', uz: 'Oʻzbek', ur: 'اردو', bn: 'বাংলা', ta: 'தமிழ்', te: 'తెలుగు', mr: 'मराठी', gu: 'ગુજરાતી',
  pa: 'ਪੰਜਾਬੀ', ml: 'മലയാളം', kn: 'ಕನ್ನಡ', th: 'ไทย', vi: 'Tiếng Việt', id: 'Bahasa Indonesia', ms: 'Bahasa Melayu',
  tl: 'Tagalog', sw: 'Kiswahili', cy: 'Cymraeg', mt: 'Malti', la: 'Latina', yue: '粵語', jw: 'Basa Jawa',
  su: 'Basa Sunda', so: 'Soomaali', am: 'አማርኛ', ne: 'नेपाली', si: 'සිංහල', km: 'ខ្មែរ', lo: 'ລາວ', my: 'မြန်မာ',
  mn: 'Монгол', ps: 'پښتو', tk: 'Türkmen', tg: 'Тоҷикӣ', tt: 'Татар', oc: 'Occitan', br: 'Brezhoneg', fo: 'Føroyskt',
  ht: 'Kreyòl', mi: 'Māori', yo: 'Yorùbá', ha: 'Hausa', haw: 'ʻŌlelo Hawaiʻi', ln: 'Lingála', mg: 'Malagasy',
  sn: 'chiShona', sa: 'संस्कृतम्', bo: 'བོད་སྐད', as: 'অসমীয়া', ba: 'Башҡорт', sd: 'سنڌي', ga: 'Gaeilge',
};
export function autonym(code, fallbackName) {
  if (!code) return '';
  if (AUTONYMS[code]) return AUTONYMS[code];
  try {
    const n = new Intl.DisplayNames([code], { type: 'language' }).of(code);
    if (n && n !== code) return n.charAt(0).toUpperCase() + n.slice(1);
  } catch (e) { /* unknown code */ }
  return fallbackName || code.toUpperCase();
}
