// Hemy kiosk, Ask Hemy (the conversation view, ask.js): its own fixed strings in English, Deutsch, Français, Italiano.
// Polite forms (Sie, vous, Lei); Swiss German spelling (ss, never the sharp s; «Guillemets»); French: a no-break space
// (U+00A0) before ? ! : ; . Keys not found here come from strings.js (askH, askPh, ask, done, oneMoment, act_*, …).
import { t as baseT } from './strings.js';
import { EXTRA } from './strings.extra.js';
import { MORE_ASK } from './strings.more.js';   // Russian and Dutch

const A = {
  // the conversation
  askLog: ['Conversation with Hemy', 'Gespräch mit Hemy', 'Conversation avec Hemy', 'Conversazione con Hemy'],
  askYou: ['You', 'Sie', 'Vous', 'Lei'],
  askHemy: ['Hemy', 'Hemy', 'Hemy', 'Hemy'],
  askSlow: ['Still thinking. One more moment.', 'Ich überlege noch. Einen Moment, bitte.',
    'Je réfléchis encore. Un instant, s’il vous plaît.', 'Ci sto ancora pensando. Un momento, per favore.'],
  // the server failed or took too long: one line, the reception (by day) or the manager (at night) as the way out
  askFailDay: ['I can’t answer that right now. Please ask at the reception, right next to me.',
    'Darauf kann ich gerade nicht antworten. Bitte fragen Sie an der Rezeption gleich neben mir.',
    'Je ne peux pas répondre pour le moment. Veuillez demander à la réception, juste à côté de moi.',
    'Ora non posso rispondere. Chieda alla reception, proprio accanto a me, per favore.'],
  askFailNight: ['I can’t answer that right now. Our manager is on call: {num}.',
    'Darauf kann ich gerade nicht antworten. Unsere Hotelleitung ist erreichbar unter {num}.',
    'Je ne peux pas répondre pour le moment. Notre responsable est joignable au {num}.',
    'Ora non posso rispondere. Il nostro responsabile è reperibile al {num}.'],
  askRetry: ['Ask again', 'Nochmals fragen', 'Redemander', 'Chiedere di nuovo'],
  askBye: ['Goodbye, and enjoy your stay.', 'Auf Wiedersehen und einen schönen Aufenthalt.', 'Au revoir et bon séjour.', 'Arrivederci e buon soggiorno.'],
  // the microphone (R11: it stays after a failed turn; a line says why when it cannot be used at all)
  askHeardNone: ['I didn’t catch that. Please tap the microphone and try again, or type.',
    'Das habe ich nicht verstanden. Bitte tippen Sie nochmals aufs Mikrofon oder schreiben Sie.',
    'Je n’ai pas compris. Touchez à nouveau le micro ou écrivez, s’il vous plaît.',
    'Non ho capito. Tocchi di nuovo il microfono o scriva, per favore.'],
  askHeardFix: ['Not what you said? Just ask again.', 'Nicht richtig verstanden? Fragen Sie einfach nochmals.',
    'Ce n’est pas ce que vous avez dit ? Reposez simplement votre question.', 'Non è quello che ha detto? Me lo chieda di nuovo.'],
  askVoiceDown: ['Speech is not available right now. Please type your question.', 'Die Spracheingabe ist gerade nicht verfügbar. Bitte tippen Sie Ihre Frage.',
    'La saisie vocale n’est pas disponible pour le moment. Veuillez écrire votre question.', 'Al momento l’input vocale non è disponibile. Scriva la Sua domanda, per favore.'],
  askVoiceDenied: ['The microphone is off. Please type your question.', 'Das Mikrofon ist aus. Bitte tippen Sie Ihre Frage.',
    'Le micro est désactivé. Veuillez écrire votre question.', 'Il microfono è disattivato. Scriva la Sua domanda, per favore.'],
  askNoMic: ['There is no microphone here. Please type your question.', 'Hier gibt es kein Mikrofon. Bitte tippen Sie Ihre Frage.',
    'Il n’y a pas de micro ici. Veuillez écrire votre question.', 'Qui non c’è un microfono. Scriva la Sua domanda, per favore.'],
  askTooLong: ['That was too long for me. Please say it more briefly, or type it.', 'Das war zu lang für mich. Bitte sagen Sie es kürzer oder tippen Sie es.',
    'C’était trop long pour moi. Dites-le plus brièvement ou écrivez-le, s’il vous plaît.', 'Era troppo lungo per me. Lo dica in breve o lo scriva, per favore.'],
  // the speaker (R8): the button says what it does now
  askSoundOn: ['Sound on', 'Ton an', 'Son activé', 'Audio attivo'],
  askSoundOff: ['Sound off', 'Ton aus', 'Son coupé', 'Audio spento'],
  // the request form (T1, R13)
  reqWhenH: ['When would you like it?', 'Wann möchten Sie es?', 'Pour quand le souhaitez-vous ?', 'Per quando lo desidera?'],
  reqDayL: ['Day', 'Tag', 'Jour', 'Giorno'],
  reqTimeL: ['Time', 'Uhrzeit', 'Heure', 'Ora'],
  reqToday: ['Today', 'Heute', 'Aujourd’hui', 'Oggi'],
  reqTomorrow: ['Tomorrow', 'Morgen', 'Demain', 'Domani'],
  reqNoTimes: ['No more times today. Please choose another day.', 'Heute ist keine Zeit mehr frei. Bitte wählen Sie einen anderen Tag.',
    'Plus d’horaire aujourd’hui. Veuillez choisir un autre jour.', 'Oggi non ci sono più orari. Scelga un altro giorno, per favore.'],
  reqRoomH: ['Which room is it for?', 'Für welches Zimmer?', 'Pour quelle chambre ?', 'Per quale camera?'],
  reqRoomP: ['Type the number on your door.', 'Tippen Sie die Nummer Ihrer Zimmertür ein.', 'Tapez le numéro de votre porte.', 'Digiti il numero della Sua porta.'],
  reqWhen: ['{day}, {time}', '{day}, {time}', '{day}, {time}', '{day}, {time}'],
  // B2/B3 (addendum, 5 Dec): the choices under an answer that carries `offer`
  offLostKey: ['Answer the questions', 'Fragen beantworten', 'Répondre aux questions', 'Rispondere alle domande'],
  offCall: ['Call the manager', 'Hotelleitung rufen', 'Appeler le responsable', 'Chiamare il responsabile'],
  callSent: ['I have alerted the manager. Please wait here.', 'Ich habe die Hotelleitung benachrichtigt. Bitte warten Sie hier.',
    'J’ai prévenu le responsable. Veuillez patienter ici.', 'Ho avvisato il responsabile. Attenda qui, per favore.'],
  callLater: ['If nobody has come yet, the manager’s number is {num}.', 'Falls noch niemand gekommen ist: Die Hotelleitung erreichen Sie unter {num}.',
    'Si personne n’est encore venu, le responsable est joignable au {num}.', 'Se non è ancora arrivato nessuno, il responsabile è reperibile al {num}.'],
  callFail: ['Please call the manager: {num}.', 'Bitte rufen Sie die Hotelleitung an: {num}.',
    'Veuillez appeler le responsable au {num}.', 'Chiami il responsabile al {num}, per favore.'],
};

const IDX = { en: 0, de: 1, fr: 2, it: 3 };

// t(key, lang, slots): this file first, then strings.js (which returns the key itself when it has none)
export function at(key, lang, slots) {
  const row = A[key];
  if (!row) return baseT(key, lang, slots);
  let s = IDX[lang] !== undefined ? row[IDX[lang]]   // strings.js t()
    : (MORE_ASK[lang] ? MORE_ASK[lang][key] : (EXTRA[lang] ? EXTRA[lang][key] : undefined));
  if (s === undefined || s === null) s = row[0];
  if (slots) s = s.replace(/\{(\w+)\}/g, (m, k) => (slots[k] !== undefined && slots[k] !== null ? String(slots[k]) : ''));
  return s;
}
export const ASK_KEYS = Object.keys(A);
