# French and Italian in Hemy: diagnosis

Sat 5 Dec 2026, 00:48–01:15, role "fr-it diagnosis" of the night pass (restart). No product file was changed.
Scratch: `/tmp/claude-1000/s/965696757333/scratchpad/night/frit` (scripts `walk.mjs`, `attract.mjs`, `tables.py`,
`typed.py`, `voice_test.py`; screenshots in `shots/<lang>/` (replay) and `live/<lang>/` (live Apertus); key evidence
copied to `keep/`; Piper output in `voice/`). Trial servers ran on 8084 (main tree; replay, then live on the Mac Studio's Apertus at 18091),
voice on 8085 and Piper on 8086; all stopped, ports free at 01:07.

## First: what most likely explains "French and Italian don't work properly"

The French and Italian **texts** are complete and almost all correct: no missing key, no English or German showing in
any flow, formal address everywhere, dates and times right (details at the end). Apertus reads typed French and Italian
answers 28 of 28 right, and Whisper recognises French and Italian speech and transcribes it well. So the remark is not
about translations. Three things a person trying Hemy in French or Italian runs into:

1. **Tapping the start screen while it greets you in French or Italian gives you English** (defect 1). The greeting
   rolls through the four languages every 3.2 s and says "Touchez l'écran pour commencer" / "Tocchi lo schermo per
   iniziare", but a tap starts in the *previous* screen language (English on a fresh page), not the one on screen.
   Reproduced: browser locale fr-CH, tap while "Bonsoir, je suis Hemy." is shown → home says "How can I help?".
   And the language stays from one guest to the next (defect 2).
2. **"I lost my key" said or typed to Hemy gets a wrong or invented answer**, worst in French and Italian (defect 3):
   French invents reception hours ("du lundi au vendredi de 06:30 à 15:00 et le samedi de 07:00 à 11:00"), Italian
   promises actions Hemy cannot do ("Le chiederò alla reception di fornire una nuova chiave … Chiamerà il numero di
   notte"). English and German are wrong too, more mildly. Wave 2 B replaces this answer by the lost-key flow.
3. **The robot screen has no microphone.** `src/web/kiosk` loads no voice code (no `voice` in `kiosk.js` or
   `index.html`); speech in any language reaches only the separate language lab (`/voice`). Speaking French or Italian
   to the character on the kiosk does nothing. Wave 2 A/B adds it; the voice service itself handles fr and it well
   (section "Voice" below).

## Defects, most serious first

### 1. Start screen: a tap ignores the language on screen — owner: kiosk

- **Where:** attract screen, first tap.
- **Evidence:** `attract.mjs` (Playwright, 1920x1200, locale fr-CH, no `?lang`): `navigator.language fr-CH`, start
  `st.lang en`; waited until the roll showed "Bonsoir, je suis Hemy. Touchez l'écran pour commencer.", tapped →
  home in English, `st.lang en`, heading "How can I help?". Screenshots `keep/attract-french-line.png`,
  `keep/attract-tap-on-french-gives.png`. Same code in the 20:04 release snapshot (`state/release/src/web/kiosk/kiosk.js:402`)
  and in base-src (`:466`).
- **File:** `src/web/kiosk/kiosk.js:505` (`sec.addEventListener('click', (ev) => begin(st.lang, ev));`) and the roll
  at `:522-534`.
- **Change:** start in the language whose line is on screen at the moment of the tap.
  ```js
  // after line 496 (const roll = ...):
  let shownLang = st.lang;          // the language of the greeting on screen now
  // line 505:
  sec.addEventListener('click', (ev) => begin(shownLang, ev));
  // inside the every(() => {...}, 3200) callback, right after `const nxt = mkLine(LANGS[i]);`:
  shownLang = LANGS[i];
  ```
  The four language buttons on the attract screen keep working as now (they set the language explicitly). If the
  builder wants a switch back: `?taplang=keep` keeps `begin(st.lang, ev)`.
- **Guest notices:** a French or Italian guest who taps on "their" greeting gets their language.

### 2. The previous guest's language carries over — owner: kiosk

- **Where:** attract and home after "Terminé"/"Fatto", "Retour au début", or the idle wipe.
- **Evidence:** `goAttract()` at `src/web/kiosk/kiosk.js:406-413` wipes `st.ci`, `st.lk`, `st.bk`, `st.ask`, digits
  and call, but not `st.lang`. The next guest who taps anywhere gets the last guest's language (before fix 1 always;
  after fix 1 only if they tap during the first 3.2 s).
- **Change:** remember the start language once (`const START_LANG = st.lang;` right after `st` is built, line ~39)
  and in `goAttract()` add `st.lang = START_LANG; applyLang();` before `show('attract', …)`.
- **Guest notices:** each guest starts from the same screen.

### 3. "I lost my key" in Ask Hemy / voice reply: invented facts, wrong advice — owner: server (porter.py, assistant.py, prompts.py)

- **Where:** Ask Hemy (typed) and the voice service's `/api/voice/reply` (which calls `/api/assistant/ask`).
- **Evidence (live Apertus, 18091, 01:03–01:05):**
  - fr voice reply "j ai perdu ma clé" → "Vous pouvez récupérer une nouvelle clé à l'accueil du hotel, du lundi au
    vendredi de 06:30 à 15:00 et le samedi de 07:00 à 11:00, au +41 61 555 01 23." (hours invented: they are the
    breakfast hours garbled; "du hotel" is wrong French; at night the reception is closed).
  - fr ask "J'ai perdu ma clé, je ne peux plus entrer dans ma chambre" → "… à l'accueil, où un membre du personnel
    vous en donnera une immédiatement …" (nobody is at the desk at night).
  - it voice reply "ho perso la chiave" → "Le chiederò alla reception di fornirle una nuova chiave per la stanza.
    Chiamerò il numero di notte +41 61 555 01 23." (Hemy cannot do either; lower-case courtesy forms).
  - it ask "Ho perso la chiave della camera" → "Le chiederò alla reception di fornire una nuova chiave per la camera.
    Chiamerà il numero di notte …".
  - en "I lost my key" → "Please go to reception immediately; a replacement key will be issued there."; de → "Das
    weiss ich leider nicht. …". `topic` came back `"luggage"` for en, fr and it (the topic is what the stay question
    "what did you ask me about at check-in" is built from, when a room is given).
- **Change:** wave 2 B (the lost-key intent starts the flow at the room number). For any path where the flow cannot
  start (e.g. Ask Hemy opened from the check-in key screen), answer with fixed text instead of Apertus, and store the
  topic as `other`, never `luggage`:
  - en: `I can let you back into your room: tap “Lost key” on the start screen and answer a few questions about your stay.`
  - de: `Ich kann Sie wieder ins Zimmer lassen: Tippen Sie auf dem Startbildschirm auf «Schlüssel verloren» und beantworten Sie ein paar Fragen zu Ihrem Aufenthalt.`
  - fr: `Je peux vous laisser rentrer dans votre chambre : touchez « Clé perdue » sur l’écran d’accueil et répondez à quelques questions sur votre séjour.`
  - it: `Posso farLa rientrare in camera: tocchi «Chiave persa» nella schermata iniziale e risponda ad alcune domande sul Suo soggiorno.`
- Fallback word list for wave 2 B (when Apertus is down), checked against these transcripts and typed forms:
  - fr fire: `perdu ma clé`, `perdu ma clef`, `perdu ma carte`, `clé perdue`, `plus de clé`, `oublié ma clé`,
    `enfermé dehors`, `enfermée dehors`, `je ne peux plus entrer`, `je n'arrive plus à entrer`
  - it fire: `perso la chiave`, `perso la mia chiave`, `perso la tessera`, `chiave persa`, `dimenticato la chiave`,
    `chiuso fuori`, `chiusa fuori`, `non riesco a entrare`, `non riesco più a entrare`
  - never fire: fr `trouvé une clé`, `trouvé une carte`, `heure de départ`, `deuxième clé`, `une clé pour mon/ma …`;
    it `trovato una chiave`, `trovato una tessera`, `orario del check-out`, `seconda chiave`, `una chiave per mio/mia …`
  Whisper wrote the spoken phrases exactly as typed: "J'ai perdu ma clé.", "Ho perso la mia chiave.", "Je n'arrive
  plus à entrer dans ma chambre.", "Non riesco più a entrare in camera." (synthetic voice; see "Voice").

### 4. Apertus's Italian wording drops the courtesy capital — owner: server (porter.py)

- **Where:** lost-key question text in Italian (Apertus words it).
- **Evidence:** live run `live/it/02-lost104-q1.png`: "Quale di questi servizi ha richiesto durante il **suo**
  soggiorno?" next to "Sul **Suo** soggiorno, mai su di **Lei**." on the same screen (1 of 6 Italian questions in
  that run; the bank text is "… ci ha chiesto durante il soggiorno?"). The voice replies above show the same
  ("fornirle", "Le chiederò").
- **File:** `src/hemy/porter.py:647` `phrase_ok`.
- **Change:** reject Italian wording that has a lower-case courtesy possessive, so the bank's text is used:
  ```python
  if lang == "it" and re.search(r"\b(suo|sua|suoi|sue)\b", out):
      return False, "it_courtesy_case"
  ```
  (The questions are all addressed to the guest, so a lower-case "suo" there is always the courtesy form.)
- **Guest notices:** consistent "Sua/Suo/Lei" on every Italian screen.

### 5. Fallback texts in `i18n.py` that are wrong in Italian or French — owner: server (i18n.py)

These are used when the porter's text fails its check (`engine.py:975` `fallback_msg = t(kind, …)`; `engine.py:212-219`
in replay). The porter's own templates (`prompts.py:572-668`) are already right.
- `src/hemy/i18n.py:63` `granted_limited` "it": `… è pronta ed è valida fino a {until}.` With a LIMITED key `until` is
  "07:00" (`until_text(…, with_date=False)`), giving "fino a 07:00". Replace with:
  `"Grazie. La Sua chiave per la camera {room} è pronta ed è valida stanotte fino alle {until}. Per la Sua sicurezza abbiamo inviato un breve messaggio all'indirizzo e-mail della prenotazione e domattina la reception Le chiederà un documento d'identità."`
- `src/hemy/i18n.py:81` `checkin_done` "fr": `au {floor}e étage` gives "1e étage" on floor 1. Replace with:
  `"Votre enregistrement est terminé. Votre chambre est la {room}, à l'étage {floor}. Le petit-déjeuner est servi {hours}. Bon séjour !"`
- `src/hemy/i18n.py:78` `checkin_welcome` "it": "Benvenuto" assumes a man. Replace with:
  `"Le do il benvenuto all'Hotel Apertus Basel! Sono Hemy. Faccio il Suo check-in in pochi passi."`
- `src/hemy/i18n.py:51` `explain` "it": "Se non è sicuro" assumes a man. Replace `Se non è sicuro, tocchi «Non lo so».`
  with `In caso di dubbio, tocchi «Non lo so».`

### 6. French punctuation spacing in the kiosk — owner: kiosk

- **Where:** Ask Hemy answer, "Votre question: Quel est le mot de passe Wi-Fi ?" (`shots/fr/34-ask-wifi.png`).
- **File:** `src/web/kiosk/kiosk.js:1033` builds `L('youAsked') + ': '`.
- **Change:** put the colon into the string and drop it from the code:
  `youAsked: ['You asked:', 'Ihre Frage:', 'Votre question :', 'La Sua domanda:'],` in `strings.js:203`, and
  `L('youAsked') + ' '` in `kiosk.js:1033`.
- Optional, same file: the French column of `strings.js` uses a plain space before `?` `!` `:` (e.g. `homeH`, `docH`,
  `askH`, `pvHumanL`, `bkChangeL`, `coH`, `coLateL`, `demoCard`, `pvStaffV`, `sayPh`); `dkHint` already uses
  ` `. Replace ` ?` ` !` ` :` ` ;` with ` ?` etc. in the fr column so the mark never wraps alone. At
  1920x1200 nothing wrapped badly in the screenshots; it matters on a phone.

### 7. Italian welcome on the key screen is stilted — owner: kiosk

- `src/web/kiosk/strings.js:134` `keyH` it: `'{first}, La aspettavamo.\nLa Sua camera è pronta.'` ("we were
  expecting you"). Replace with `'{first}, Le diamo il benvenuto.\nLa Sua camera è pronta.'` (neutral in gender).
  Seen on `shots/it/43-ci-key.png`, `48-walkin-key.png`.

### 8. Spoken Wi-Fi details are unintelligible in French and Italian — owner: voice

- **Evidence:** Piper output transcribed back by Whisper (`voice/tts-fr-4.wav`, `voice/tts-it-4.wav`): fr "Le réseau
  Wi-Fi s'appelle Apertus-Guest et le mot de passe est Rhein2026." → heard "… Apertu Guest … R1 2026"; it "La rete
  Wi-Fi si chiama Apertus-Guest e la password è Rhein2026." → heard "… Pertus West e la password del RAIN 2026".
- **File:** `src/hemy/voice/tts.py:39` `pronounce()` (German only today).
- **Change:** before synthesis, for every language, replace `Rhein2026` with a spelled form: fr
  `R, H, E, I, N, deux mille vingt-six`; it `R, H, E, I, N, duemilaventisei`; de `R, H, E, I, N, zweitausendsechsundzwanzig`;
  en `R, H, E, I, N, twenty twenty-six`; and `Apertus-Guest` with `Apertus Guest`. The screen keeps the written form.
- Low priority: the kiosk shows the password; this matters only once Hemy speaks answers.

### 9. Language lab: lower-case courtesy form — owner: voice

- `src/web/voice/lab-strings.js:33` it: `'Ascolto solo quando l’anello è acceso. La sua voce non viene registrata.'` →
  `'Ascolto solo quando l’anello è acceso. La Sua voce non viene registrata.'`

### Notes, no change proposed

- **"Hemy" in French and Italian speech** is said with a silent h ("Emy"); Whisper heard "Amy". Natural in both
  languages; leave it.
- **Apostrophes are mixed** on one screen: kiosk strings use ’, server texts (questions.yaml, option labels, porter)
  use '. Cosmetic.
- **Browser language** (`navigator.language`) is not used; on the temi it is the robot's system setting, not the
  guest's, so this is right.
- **Replay mode** reads a typed answer only when it equals a label (e.g. "oreiller supplementair" was not read); the
  same in every language, by design.

## Voice, French and Italian (for wave 2 A and B)

- Service started once with `VOICE_PORT=8085 PIPER_PORT=8086 HEMY_API_URL=http://127.0.0.1:8084
  LLM_BASE_URL=http://127.0.0.1:18091/v1 src/tools/voice/run_voice.sh`, engine cpu; voices fr_FR-siwis-medium and
  it_IT-paola-medium present, `tts_ok: true`.
- **Recognition:** 5 FLEURS fr_fr + 5 it_it clips with `ui_lang=en`, `ui_source=default`: 10 of 10 decided as the
  right language (`reason: confident`), transcripts accurate.
- **Hemy's own lines, round trip** (Piper → Whisper, `ui_lang` = that language): the question "Lequel de ces services
  nous avez-vous demandé pendant votre séjour ?" and "Quale di questi servizi ci ha chiesto durante il soggiorno?"
  came back word for word; "J'ai prévenu notre responsable de nuit…", "Ho avvisato il nostro responsabile notturno…"
  word for word; dates and times right ("11h00", "11.00"). Only the Wi-Fi line failed (defect 8).
- **Short sentences** ("J'ai perdu ma clé.", "Ho perso la mia chiave.") come back with `reason: "short"` (under 2 s)
  but with the right transcript and `lang` fr/it. For spoken answers, wave 2 should use the transcript whatever the
  language-switch rule says, and not switch the screen language during the questions (the session's language is
  fixed at `/api/lostkey/start`; Apertus reads an answer in any language).
- **Replies** through `/api/voice/reply` → porter: French and Italian, formal, right facts for Wi-Fi, breakfast and
  taxi ("Le mot de passe du wifi est Rhein2026.", "Posso ordinarLe un taxi. Confermi per favore sullo schermo.").
  Wrong for the lost key (defect 3).

## Checked and found correct

- **Tables:** `strings.js` (every row has en/de/fr/it), `i18n.py` TEXT, VALUE_LABELS, ID_LABELS and every option value
  the question bank can show (`tables.py`: all catalog values, windows, meals, parties, dates, charge combinations):
  no fr/it label missing; the only values equal to English are brand or product names (Visa, TWINT, Rivella, Rösti,
  Booking.com, Aperol Spritz …) and price or time ranges, which is right. All 32 templates of `questions.yaml` have fr
  and it texts, formal, none equal to English.
- **Robot screen, replay, 1920x1200, fr and it** (53 and 52 screens, `shots/fr`, `shots/it`): attract, home by night and
  day, the language buttons on attract and home (every text changes, also later-filled texts), breakfast, check-in of
  a booked guest (find, document, form, notice, privacy sheet, key), walk-in, book (kind, time, room, done), check-out,
  Ask Hemy (suggestion and typed), lost key to FULL, typed answer, "Je ne sais pas"/"Non lo so" to the night call,
  unknown room 999 (same questions and same ending as a real room). No English or German, no overflow, no console
  error; dates ("lundi 7 décembre", "lunedì 7 dicembre", "ven. 4 – dim. 6 déc."), floors ("8e étage", "7° piano"),
  CHF and times right.
- **Live Apertus (Mac Studio), fr and it:** lost key to FULL in both; Apertus's question wordings French and Italian,
  formal (one Italian lower-case "suo", defect 4); result line "Merci, c'est tout ce qu'il me faut. Votre nouvelle clé
  … valable jusqu'au lundi 7 décembre à 11:00." and the Italian equivalent; typed "tax" → "Vouliez-vous dire « Taxi » ?"
  / "Intendeva «Taxi»?"; HUMAN ending fixed text in Italian; Ask Hemy parking answer in Italian, grounded.
- **Typed answers, live reader** (`typed.py`, `Porter.label_answer` with the live model): 14 French + 14 Italian answers
  with missing accents, abbreviations and typos ("une biere", "au resto et au bar", "un gin to", "aucune idée",
  "gin tonik", "all'aereoporto", "non mi ricordo"): **28 of 28 read as the right option** (including "I don't know");
  the keyword screen flagged none.
- **Language kept:** a reload in the middle of the questions resumes in the session's language
  (`kiosk.js:433`); the question screens have no language buttons, so a session cannot change language halfway.

## Not checked

- Real people speaking (only FLEURS clips and Piper's voice), Swiss French and Ticino accents, Swiss German.
- German and English through the same voice tests (only the lost-key answer was compared in four languages).
- The language lab page in a browser, and phone-size layouts.
- The captain's own words about what failed for him: the dictated message says only "they don't work properly".
- Model calls used: about 75 (two lost-key sessions per language, 2 Ask Hemy, 8 voice replies, 28 typed answers,
  4 lost-key asks), all on 127.0.0.1:18091.
