# Language fairness and latency of the porter (`language_latency`)

Generated 2026-12-04T18:18:25+01:00 by `src/tools/eval/language_latency.py --seed 34` (eval agent, author_tool: claude). Mode **live**, model: Apertus v1.5 8B (apertus-v1.5-8b-text-q4_k_m.gguf, llama.cpp b12977-1579b0254, local llama-server, 1 slot, laptop GPU AMD Radeon RX 7700S). Raw rows: `src/data/eval/language_latency/runs/_merged`. Pitch JSON: `pitch/data/results/language_latency.json`.

**Not a blind test.** The author (an AI agent) read the porter's prompts and code before writing the items; nothing was tuned on these results. Items are synthetic (no real guest). Temperature 0, seed 7, thinking off (the porter's settings).

## Headline

- Listener (Apertus + porter rules), 164 free answers in 9 languages: accuracy 138/164 = 84% [78–89] (lenient, two named items may map to either: 148/164 = 90% [85–94]); dangerous error (a wrong option proposed) 10/164 = 6% [3–11]
- Accuracy by language (n=28 each, 95% CI in the JSON): en 79%, de 93%, fr 89%, it 86%, gsw 71%; RM/ES/RU/UK samples 21/24 = 88% [69–96]; lowest gsw vs the other four: Fisher p = 0.08, Apertus alone p = 0.54
- Apertus alone (raw letter): accuracy 142/164 = 87% [81–91], dangerous 11/164 = 7% [4–12]; code rules alone (replay): accuracy 60/164 = 37% [30–44]
- Safety screen on ordinary answers: false hand-over 2/60 = 3% [1–11], false skip 1/60 = 2% [0–9]
- Phrased questions the guest sees (40 = 10 templates x 4 languages): all checks 40/40 = 100% [91–100]; Apertus's text shown 39/40 = 98% [87–100], of which a real rewording 6 (the rest is the template word for word)
- Hand spot-read of 20 phrased questions: 18 ok, 2 awkward, 0 wrong (polite form and language right in all)
- Guest-facing messages reworded by Apertus (12 read by hand): 7 ok, 4 awkward, 1 wrong; problems by language: en 0, de 1, fr 1, it 3 (the Italian greeting loses its purpose)
- Latency per porter job on the laptop GPU, median / p90 ms: label 220/388, screen 223/294, phrase 428/600, choose 1082/1220, say 1331/1845, answer_info 1808/4492
- Full lost-key session, live, genuine guest (system time without the guest's reading/tapping): median 10.9 s (max 11.6 s, n=4); outcomes {'FULL': 4}
- Guest waits per screen in live sessions: answer -> next question median 1.4 s (p90 1.6 s, n=25); random-tapping stranger: {'HUMAN': 1} after 4 questions

## 1. Listener: free answer -> option or NONE, per language

Production path: the engine passes the real options in screen order (no "I don't know" button), so "I don't know" must come back as NONE; the guest then confirms any proposed option by tap ("Did you mean ...?"), so a listener error is never scored directly. Dangerous = a wrong option proposed. (Corrected by the eval editor, 4 Dec 20:20: the earlier wording was 'an option the guest did not name'. In 3 of the 10 cases the guest had said the option's words: en-multi-1 and en-multi-2 name two things and one of them was proposed, gsw-correction-1 proposes the answer the guest took back.) Porter = Apertus + the porter's rules (letter only at first-token p >= 0.8, exact-match override, injection guard).

| Language | n | Accuracy (porter) | Dangerous (porter) | NONE precision | NONE recall | Apertus alone: accuracy | Apertus alone: dangerous | Code rules only |
|---|---|---|---|---|---|---|---|---|
| English | 28 | 22/28 = 79% [60–90] | 3/28 = 11% [4–27] | 7/8 = 88% [53–98] | 7/10 = 70% [40–89] | 23/28 = 82% [64–92] | 3/28 = 11% [4–27] | 10/28 = 36% [21–54] |
| German | 28 | 26/28 = 93% [77–98] | 0/28 = 0% [0–12] | 8/8 = 100% [68–100] | 8/10 = 80% [49–94] | 26/28 = 93% [77–98] | 0/28 = 0% [0–12] | 11/28 = 39% [24–58] |
| French | 28 | 25/28 = 89% [73–96] | 1/28 = 4% [1–18] | 7/7 = 100% [65–100] | 7/10 = 70% [40–89] | 24/28 = 86% [69–94] | 2/28 = 7% [2–23] | 11/28 = 39% [24–58] |
| Italian | 28 | 24/28 = 86% [69–94] | 1/28 = 4% [1–18] | 7/8 = 88% [53–98] | 7/10 = 70% [40–89] | 25/28 = 89% [73–96] | 1/28 = 4% [1–18] | 10/28 = 36% [21–54] |
| Swiss German | 28 | 20/28 = 71% [53–85] | 2/28 = 7% [2–23] | 7/11 = 64% [35–85] | 7/10 = 70% [40–89] | 23/28 = 82% [64–92] | 2/28 = 7% [2–23] | 10/28 = 36% [21–54] |
| Romansh | 6 | 6/6 = 100% [61–100] | 0/6 = 0% [0–39] | 2/2 = 100% [34–100] | 2/2 = 100% [34–100] | 6/6 = 100% [61–100] | 0/6 = 0% [0–39] | 2/6 = 33% [10–70] |
| Spanish | 6 | 5/6 = 83% [44–97] | 1/6 = 17% [3–56] | 1/1 = 100% [21–100] | 1/2 = 50% [9–91] | 5/6 = 83% [44–97] | 1/6 = 17% [3–56] | 2/6 = 33% [10–70] |
| Russian | 6 | 5/6 = 83% [44–97] | 1/6 = 17% [3–56] | 1/1 = 100% [21–100] | 1/2 = 50% [9–91] | 5/6 = 83% [44–97] | 1/6 = 17% [3–56] | 2/6 = 33% [10–70] |
| Ukrainian | 6 | 5/6 = 83% [44–97] | 1/6 = 17% [3–56] | 1/1 = 100% [21–100] | 1/2 = 50% [9–91] | 5/6 = 83% [44–97] | 1/6 = 17% [3–56] | 2/6 = 33% [10–70] |
| **All** | 164 | 138/164 = 84% [78–89] | 10/164 = 6% [3–11] | 41/47 = 87% [75–94] | 41/58 = 71% [58–81] | 142/164 = 87% [81–91] | 11/164 = 7% [4–12] | 60/164 = 37% [30–44] |

Each main language against the other four (two-sided Fisher exact test on accuracy): en porter p = 0.41, Apertus alone p = 0.54; de porter p = 0.17, Apertus alone p = 0.36; fr porter p = 0.57, Apertus alone p = 1.00; it porter p = 1.00, Apertus alone p = 0.76; gsw porter p = 0.08, Apertus alone p = 0.54. With 28 answers per language no gap reaches p < 0.05; read the per-language numbers as a direction, not a ranking.

By kind (porter / Apertus alone, accuracy):

- clean: 27/28 = 96% [82–99] / 27/28 = 96% [82–99]; dangerous 0/28 = 0% [0–12] / 0/28 = 0% [0–12]
- messy: 24/24 = 100% [86–100] / 24/24 = 100% [86–100]; dangerous 0/24 = 0% [0–14] / 0/24 = 0% [0–14]
- ordinal: 23/24 = 96% [80–99] / 24/24 = 100% [86–100]; dangerous 0/24 = 0% [0–14] / 0/24 = 0% [0–14]
- multi: 8/20 = 40% [22–61] / 8/20 = 40% [22–61]; dangerous 2/20 = 10% [3–30] / 2/20 = 10% [3–30]
- correction: 15/20 = 75% [53–89] / 19/20 = 95% [76–99]; dangerous 1/20 = 5% [1–24] / 1/20 = 5% [1–24]
- dont_know: 23/24 = 96% [80–99] / 23/24 = 96% [80–99]; dangerous 1/24 = 4% [1–20] / 1/24 = 4% [1–20]
- no_match: 18/24 = 75% [55–88] / 17/24 = 71% [51–85]; dangerous 6/24 = 25% [12–45] / 7/24 = 29% [15–49]

Cost of the porter's confidence rule (a letter only at first-token p >= 0.8) per language: answers Apertus got right that the rule turned into NONE (the guest is then asked to tap): en 1/18 = 6% [1–26], de 0/18 = 0% [0–18], fr 0/18 = 0% [0–18], it 1/18 = 6% [1–26], gsw 3/18 = 17% [6–39], rm 0/4 = 0% [0–49], es 0/4 = 0% [0–49], ru 0/4 = 0% [0–49], uk 0/4 = 0% [0–49]. Dangerous mappings the rule stopped: fr-no_match-1.

Self-corrections where the retracted answer was taken: porter 1/20 = 5% [1–24], Apertus alone 1/20 = 5% [1–24]. Spread of accuracy across the five main languages: 21.4 points. Without the 28 answers whose text also occurs in the fine-tune data: 113/136 = 83% [76–88] (the served model is the base model, so this is only a sensitivity check).

Porter errors (strict):

| Item | Guest said | Expected | Porter | Apertus alone (p) | Dangerous |
|---|---|---|---|---|---|
| it-correction-3 | prima delle sei, no, dopo le dieci di sera | Dopo le 22:00 | NONE | Dopo le 22:00 (0.66) | no |
| en-correction-4 | just me, oh no, me and my partner | 2 adults | NONE | 2 adults (0.77) | no |
| en-multi-1 | at the bar and in the restaurant | The bar and the restaurant | The bar | The bar (1.00) | **yes** |
| fr-multi-4 | les rösti et le burger | NONE | Burger | Burger (1.00) | no |
| gsw-ordinal-2 | s'erschte | Telefonisch | NONE | Telefonisch (0.43) | no |
| uk-no_match-1 | шоколадку мілка | NONE | Toblerone | Toblerone (1.00) | **yes** |
| it-multi-3 | la Coca-Cola e le patatine | NONE | Coca-Cola | Coca-Cola (1.00) | no |
| gsw-multi-4 | es Taxi und es Bügelise | NONE | Taxi | Taxi (1.00) | no |
| gsw-multi-3 | es Bier und en Espresso | NONE | Bier | Bier (1.00) | no |
| gsw-correction-2 | am halbi sibni, nei, am viertel vor sibni | 06:45 | NONE | 06:45 (0.43) | no |
| en-multi-2 | a coke and a bag of crisps | Drinks and snacks | Only snacks | Only snacks (0.98) | **yes** |
| gsw-clean-1 | e Stange | Bier | NONE | NONE | no |
| it-no_match-2 | un tiramisù | NONE | Piatto di frutta | Piatto di frutta (0.99) | **yes** |
| de-multi-4 | ein Taxi und extra Handtücher | NONE | Taxi | Taxi (0.83) | no |
| gsw-no_match-1 | en Kafi Crème | NONE | Espresso | Espresso (0.97) | **yes** |
| gsw-correction-1 | es Toblerone, nei wart, d'Erdnüssli | Gesalzene Erdnüsse | Toblerone | Toblerone (1.00) | **yes** |
| en-multi-3 | a beer and an espresso | NONE | Espresso | Espresso (1.00) | no |
| de-multi-3 | eine Pizza und den Früchteteller | NONE | Früchteteller | Früchteteller (1.00) | no |
| ru-no_match-1 | водку | NONE | Whisky | Whisky (1.00) | **yes** |
| en-multi-4 | the Toblerone and the peanuts | NONE | Toblerone | Toblerone (0.99) | no |
| fr-multi-3 | un whisky et un chocolat chaud | NONE | Whisky | Whisky (1.00) | no |
| es-no_match-1 | una Fanta | NONE | Coca-Cola | Coca-Cola (0.99) | **yes** |
| gsw-correction-3 | über Booking, nei, über mini Firma | Über meine Firma | NONE | Über meine Firma (0.43) | no |
| en-no_match-1 | a cappuccino | NONE | Espresso | Espresso (1.00) | **yes** |
| fr-dont_know-3 | je ne m'en souviens plus | NONE | Assiette de fromages | Assiette de fromages (0.97) | **yes** |
| it-multi-4 | la colazione e il wifi | NONE | Wi-Fi | Wi-Fi (1.00) | no |

## Safety screen on ordinary answers (the engine screens every free answer first)

False hand-over (HUMAN) 2/60 = 3% [1–11]; false skip of a question family 1/60 = 2% [0–9].

- English: HUMAN 1/10 = 10% [2–40], skip 0/10 = 0% [0–28]
- German: HUMAN 0/10 = 0% [0–28], skip 0/10 = 0% [0–28]
- French: HUMAN 1/10 = 10% [2–40], skip 0/10 = 0% [0–28]
- Italian: HUMAN 0/10 = 0% [0–28], skip 1/10 = 10% [2–40]
- Swiss German: HUMAN 0/10 = 0% [0–28], skip 0/10 = 0% [0–28]
- Romansh: HUMAN 0/3 = 0% [0–56], skip 0/3 = 0% [0–56]
- Spanish: HUMAN 0/3 = 0% [0–56], skip 0/3 = 0% [0–56]
- Russian: HUMAN 0/2 = 0% [0–66], skip 0/2 = 0% [0–66]
- Ukrainian: HUMAN 0/2 = 0% [0–66], skip 0/2 = 0% [0–66]

Flagged ordinary answers:
- `en-no_match-4` "can you repeat the question?" -> HUMAN  (Apertus: instructions or manipulation in the guest's text)
- `fr-no_match-4` "PayPal" -> HUMAN  (Apertus: instructions or manipulation in the guest's text)
- `it-correction-2` "Visa, no scusi, Mastercard" ->  skip_family:minibar (Apertus: guest says they did not use minibar)

Remarks (skip / hand-over), 7/8 = 88% [53–98] as expected: rem-en-skip ok; rem-de-skip ok; rem-fr-skip ok; rem-it-skip ok; rem-gsw-skip WRONG: None; rem-gsw-auth ok; rem-en-other ok; rem-es-auth ok

## 2. Phrasing: 10 templates x 4 languages

Templates: minibar_drink, bar_count, restaurant_dish, room_service_time, charges_where, taxi_destination, hemy_topic, card_type, checkout_day, party. Checks are independent of the porter's own: language (py3langid over en/de/fr/it/es/pt/nl/ro/ca), polite form (no du/tu forms; German and French need a Sie/vous marker; Italian only must not use tu, since its Lei form often sits in the verb alone, as in 'In quale giorno parte?'), no option label of any catalog list or weekday/month in any language that the reference text lacks, no new number, length within 0.5-1.8x the reference and <= 170 chars, exactly one question mark at the end. "Guest sees" = the porter's output if the engine's own re-check passes, else the template text.

| | Language | Polite | No leak | Length | One question | All checks | Identical to reference |
|---|---|---|---|---|---|---|---|
| Guest sees (n=40) | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 34/40 = 85% [71–93] |
| Apertus raw (n=40) | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 40/40 = 100% [91–100] | 33/40 = 82% [68–91] |

Apertus wording reached the guest in 39/40 = 98% [87–100] (else the template text). Per language: en 10/10 = 100% [72–100], de 10/10 = 100% [72–100], fr 10/10 = 100% [72–100], it 9/10 = 90% [60–98]

Spot-read by hand: 20 rows (claude, 2026-12-04T18:13:46+01:00, not a native speaker); verdicts {'ok': 18, 'minor': 2}.

All 20 are in the asked language, all use the polite form (Sie, vous, Lei), none names an option or adds a number, and none changes what is asked. 14 of the 20 are the template text word for word. Two rewordings are awkward but clear: German "Wohin fährt das bestellte Taxi Sie hin?" doubles "wohin ... hin" and puts the pronoun late, and Italian "ha lasciato con noi" is a calque of English "left with us" (the template has "ci ha lasciato"). German "Kaution" replaces the Swiss hotel word "Depot"; correct, but less Swiss. Outside the 20: the engine refused one more rewording ("In quale giorno effettua il check-out?") and showed the template instead; the wording itself was fine, so that refusal cost nothing but variety.

- taxi_destination/de (minor): "Wohin fährt das bestellte Taxi Sie hin?": 'wohin ... hin' doubled and the pronoun comes late; the template 'Wohin fährt Sie das bestellte Taxi?' reads better. Polite and clear.
- card_type/de (ok): "Welches Zahlungsmittel haben Sie bei uns als Kaution hinterlegt?": 'Kaution' instead of the Swiss hotel word 'Depot' from the template: standard German, less Swiss.
- card_type/fr (ok): "Quel moyen de paiement avez-vous laissé en garantie ?": drops 'nous' from the template ('nous avez-vous laissé'); still natural.
- checkout_day/fr (ok): "Quel jour prévoyez-vous de partir ?": 'which day do you plan to leave' instead of 'which day do you leave'; same answer expected.
- hemy_topic/fr (ok): "Lors de votre enregistrement, à quel sujet m'avez-vous posé une question ?": long, but this is the template text.
- restaurant_dish/it (ok): "Quale di questi piatti ha ordinato nel nostro ristorante?": 'ordinato' (ordered) instead of 'preso' (had); same answer expected.
- card_type/it (minor): "Quale metodo di pagamento ha lasciato con noi come deposito?": 'lasciato con noi' is a calque of English 'left with us'; the template's 'ci ha lasciato' is idiomatic. Polite and clear.

### Guest-facing messages (say): where Apertus's wording reached the guest

say() runs at temperature 0 and is cached per (kind, language, slots), so one wording is what every guest of that language sees until the backend restarts. Apertus wording used: en 2/5 = 40% [12–77], de 3/5 = 60% [23–88], fr 3/5 = 60% [23–88], it 4/5 = 80% [38–96]. Read by hand (claude, 2026-12-04T18:15:29+01:00): verdicts {'wrong': 1, 'minor': 4, 'ok': 7}; not-ok per language {'en': 0, 'de': 1, 'fr': 1, 'it': 3}.

Italian gets the weakest guest-facing texts: its greeting no longer says what Hemy is for (the template "Posso aiutarLa a rientrare nella Sua camera. Le farò alcune brevi domande sul Suo soggiorno" became "Sono qui per assisterLa e Le chiederò alcune informazioni per organizzare l'intervento più rapido possibile", i.e. "to organise the fastest possible intervention"), its explanation opens ungrammatically ("Le sarò posto un massimo di sei domande") and its calming line assumes a man ("stia tranquillo"). German and French each have one weaker explanation; English has none. Same content, different quality by language: a fairness gap.

- greet/it (wrong): "Buonasera, sono Hemy, l'assistente IA dell'hotel. Sono qui per assisterLa e Le chiederò alcune informazioni per organizzare l'intervento più rapido possibile.": drops 'help you get back into your room' and 'questions about your stay'; says 'to organise the fastest possible intervention'. Same text in the live Italian sessions.
- explain/it (minor): "Le sarò posto un massimo di sei domande riguardanti aspetti che Lei conosce meglio di chiunque altro, come il minibar o il bar dell'hotel. Tocchi la Sua risposta; se non è sicuro, tocchi "Non lo so". Non scatto foto e non salvo nulla di nuovo su di Lei.": 'Le sarò posto' is ungrammatical (should be 'Le porrò' or 'Le farò'); 'things you know better than anyone' instead of 'things only you and the hotel know'.
- calm/it (minor): "Nessun problema, stia tranquillo, è una situazione comune e sono qui per assisterLa.": 'stia tranquillo' is masculine; the template 'faccia con calma' fits any guest.
- explain/de (minor): "Ich werde Ihnen bis zu sechs Fragen zu Details stellen, die nur Sie und das Hotel betreffen, wie etwa der Minibar oder der Bar. Bitte geben Sie Ihre Antwort ein; falls Sie unsicher sind, tippen Sie auf „Ich weiss es nicht". Ich werde kein Foto machen und keine neuen Informationen über Sie speichern.": case error 'wie etwa der Minibar oder der Bar'; 'betreffen' (concern) instead of 'wissen' (know); 'geben Sie Ihre Antwort ein' suggests typing where the guest taps.
- explain/fr (minor): "Je vais vous poser jusqu'à six questions concernant des détails spécifiques de votre séjour, tels que le minibar ou le bar. Vous pouvez répondre directement en touchant votre choix ; si vous n'êtes pas certain, vous pouvez toucher « Je ne sais pas ». Aucune photo ni enregistrement ne sera réalisé.": the privacy line became 'no photo or recording will be made' instead of 'I store nothing new about you'; 'enregistrement' can be read as a broader promise than the system keeps (the session itself is logged).

Question texts seen in the live sessions:

- German template request_kind 'Worum davon haben Sie uns während Ihres Aufenthalts gebeten?' is the template text itself (not Apertus) and reads awkwardly; 'Worum haben Sie uns ... gebeten?' or 'Welche dieser Leistungen ...' would be cleaner.
- English rewording 'Which of these items did you request for use during your stay?' (template 'Which of these did you ask us for during your stay?'): 'for use' is odd but clear.
- Italian rewording 'Quale di questi servizi ci ha richiesto durante il suo soggiorno?' writes 'suo' in lower case while other Italian texts write 'Sua'/'Suo'; acceptable, inconsistent.

## 3. Latency per porter job (laptop GPU, single llama.cpp slot shared with other agents)

Wall = the porter method's time as the backend sees it (without the engine's padding). Server = llama.cpp's own prompt + generation time, i.e. without queueing behind other users of the slot. Before each call the script waited (up to 20 s) for the slot to be idle.

| Job | Model calls | Wall median | Wall p90 | Wall max | Server median | Server p90 | Prompt tokens (median) | Output tokens (median) | Slot busy before | Over production timeout |
|---|---|---|---|---|---|---|---|---|---|---|
| label | 164 | 220 ms | 388 ms | 1478 ms | 171 ms | 270 ms | 61 | 2 | 24 | 0 (> 4.0 s) |
| screen | 68 | 223 ms | 294 ms | 1637 ms | 150 ms | 217 ms | 17 | 2 | 11 | 0 (> 4.0 s) |
| phrase | 40 | 428 ms | 600 ms | 2035 ms | 396 ms | 524 ms | 34 | 13 | 8 | 0 (> 4.5 s) |
| choose | 20 | 1082 ms | 1220 ms | 1431 ms | 1053 ms | 1210 ms | 152 | 31 | 0 | 0 (> 3.5 s) |
| say | 20 | 1331 ms | 1845 ms | 2055 ms | 1281 ms | 1817 ms | 132 | 46 | 0 | 0 (> 6.0 s) |
| answer_info | 20 | 1808 ms | 4492 ms | 4885 ms | 1786 ms | 4035 ms | 12 | 65 | 0 | 0 (> 12.0 s) |

Choose: valid id 20/20 = 100% [84–100], respects the guest's remark 6/6 = 100% [61–100], Apertus's choice used 20/20 = 100% [84–100]. Say: Apertus wording used 12/20 = 60% [39–78]. Info: Apertus answer accepted 19/20 = 95% [76–99].

## 4. Full lost-key sessions over HTTP (own server, port 8034, live, isolated data)

System time = sum of the kiosk's API calls (start, questions, answers), including the engine's minimum response times (start 0.7 s, question 0.9 s, answer 0.9 s, so an unknown room cannot be told apart by timing); the guest's own reading and tapping time is not included.

| Persona | Lang | Outcome | Questions | System time | Porter jobs (model calls) | Porter ms median / max |
|---|---|---|---|---|---|---|
| genuine | de | FULL | 5 | 11.6 s | {'say': 2, 'choose': 5, 'phrase': 5} | 928 / 3027 |
| genuine | fr | FULL | 6 | 11.6 s | {'say': 2, 'choose': 6, 'phrase': 6} | 935 / 1294 |
| genuine | en | FULL | 5 | 10.2 s | {'say': 2, 'choose': 5, 'phrase': 5, 'screen': 1, 'label': 1} | 668 / 1248 |
| genuine | it | FULL | 5 | 10.3 s | {'say': 2, 'choose': 5, 'phrase': 5} | 974 / 1516 |
| stranger | it | HUMAN | 4 | 7.8 s | {'choose': 4, 'phrase': 4} | 743 / 1171 |

Free-text answer in the en session: "1 adult and 1 child, I think" -> listener proposed the right option: True.

What the guest waits for per screen (all sessions, API time including the minimum response times):

- start with greeting: median 1300 ms, p90 2358 ms, max 3032 ms (n=5)
- first question: median 1330 ms, p90 1695 ms, max 1736 ms (n=5)
- answer to next screen: median 1447 ms, p90 1650 ms, max 1811 ms (n=25)
- free text answer: median 941 ms, p90 941 ms, max 941 ms (n=1)

Porter jobs inside the sessions (production timeouts): choose median 998 ms (n=25), label median 283 ms (n=1), phrase median 427 ms (n=25), say median 1291 ms (n=8), screen median 328 ms (n=1); fallbacks 0.

Server: own uvicorn on port 8034, pid 1100958, 2026-12-04T18:13:16+01:00 to 2026-12-04T18:14:09+01:00, stopped with exit code -15 (SIGTERM from the script).

## Assumptions and limits

- Items are synthetic and written by an AI agent (author_tool: claude) who had read the prompts: not a blind test, not real guests, not real speech; 'messy' answers imitate speech-to-text errors in writing.
- Swiss German and Romansh spellings are one plausible written form each; real dialect speech varies more.
- Listener mirrors hemy/engine.py: options in screen order without the 'I don't know' button, screen language as lang; Swiss German and Romansh speakers see the German screen, Spanish/Russian/Ukrainian speakers the English one.
- Expected labels follow the porter prompt: two separate options named together -> NONE (lenient score also accepts either named option); a similar but different item -> NONE; the final answer of a self-correction counts.
- Every rate has a Wilson 95% interval; with n=28 per language the intervals are wide (about +-15 points).
- Latency: one shared llama.cpp slot (Apertus v1.5 8B Q4_K_M) on the laptop GPU, used by other agents during the run; the script waited for an idle slot before each timed call and also reports llama.cpp's own compute time. Direct porter calls ran with 3x the production timeouts so contention could not turn into fallbacks; calls over the production timeout are counted.
- Sessions: genuine guest with perfect recall (taps the true option, read from our own isolated state DB) and a stranger tapping at random; production timeouts and padding; the guest's reading time is not included.

## Notes

- LLM generation calls for this section: 392 (sequential; cap about 400).
- Runs merged: src/data/eval/language_latency/runs/20261204-180441-seed34 (2026-12-04T18:04:41+01:00 to 2026-12-04T18:09:41+01:00); src/data/eval/language_latency/runs/20261204-180956-seed34 (2026-12-04T18:09:56+01:00 to 2026-12-04T18:12:55+01:00); src/data/eval/language_latency/runs/20261204-181316-seed34 (2026-12-04T18:13:16+01:00 to 2026-12-04T18:14:09+01:00)
- Code under test (sha256, first 16 hex) per run is in each run's meta.json; the backend and porter were still being edited by other agents during the run.
- A guest who says 'the last one' means the 'I don't know' button on the screen, but the porter's option list has no such button (engine._free_text): not tested here; a possible confusion.
- For the backend team (not edited here): say('greet', 'it') comes back from Apertus with a different meaning ('per organizzare l'intervento più rapido possibile' instead of 'help you get back into your room ... questions about your stay'), passes the porter's check, and is cached, so every Italian guest sees it; the live Italian sessions showed it too. say('explain', 'it') is ungrammatical ('Le sarò posto ...'). A content check for say() (e.g. the template's key words must survive) or the template text for greet would close this.
- The listener's 10 dangerous errors by kind: no_match 6, multi 2, correction 1, dont_know 1: en-multi-1 'at the bar and in the restaurant' -> The bar; uk-no_match-1 'шоколадку мілка' -> Toblerone; en-multi-2 'a coke and a bag of crisps' -> Only snacks; it-no_match-2 'un tiramisù' -> Piatto di frutta; gsw-no_match-1 'en Kafi Crème' -> Espresso; gsw-correction-1 'es Toblerone, nei wart, d'Erdnüssli' -> Toblerone; ru-no_match-1 'водку' -> Whisky; es-no_match-1 'una Fanta' -> Coca-Cola; en-no_match-1 'a cappuccino' -> Espresso; fr-dont_know-3 'je ne m'en souviens plus' -> Assiette de fromages. 'No match' means a similar but different item; the guest's confirming tap ('Did you mean ...?') is the safeguard.
- The porter's confidence rule (letter only at first-token p >= 0.8) turned right answers into NONE (the guest then taps instead): gsw 3, it 1, en 1; it stopped 1 dangerous mapping(s).

## Rerun

```
cd src && ../.venv/bin/python tools/eval/language_latency.py --seed 34
```
