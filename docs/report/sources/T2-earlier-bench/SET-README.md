# Blind test set for the Night Guardian check

`blind_set.jsonl` holds 600 cases: 40 invented guardians, 15 answers each. It passes validation: every line parses, ids are unique, each guardian has 15 cases, one per class. 240 cases expect accept, 360 expect reject. 10 cases are marked debatable (list below).

Rebuild and re-check with `python3 blind_set_build.py`. It writes the file, prints the counts and exits with code 1 if any check fails.

## How the set was built

- **Blind.** The author worked only from the task text. He did not open `plan/GUARDIAN-SPEC.md`, any file in this folder other than his own three, or any prompt or harness code. The look-alike candidates written at check-in are not in the set. The harness makes them, and the author never saw them.
- **Written by hand.** No language model or API wrote any guardian or answer. `blind_set_build.py` holds the hand-written text. The script only puts it into the schema, writes the JSONL and validates it.
- **Guardians.** There are 10 per enrolment language (de, fr, it, en). Each part is 1 to 4 words. Some are ordinary, such as Katze/Fisch/Sofa, chat/poisson/canapé, gatto/divano and dog/sausages. Others are odd, such as fliegendes Schwein, poule en pyjama, medusa luminosa and robot butler.
- **Asked part.** It rotates kind, loves, sleeps by guardian number: g01 kind, g02 loves, g03 sleeps, and so on. That gives 14 kind, 13 loves and 13 sleeps. The name is never asked.
- **Other languages.** For each guardian, take the five languages in [de, fr, it, en, uk, ru] that are not its enrolment language. For the k-th guardian of that language (k = 0..9), g_otherlang_1 uses entry (2k mod 5) and g_otherlang_2 uses entry (2k+1 mod 5). The script checks this. Ukrainian and Russian are written in Cyrillic. The script checks for Cyrillic and for letters that belong only to the other language.
- **g_dialect_or_asr.** German guardians get 8 Swiss German answers (`gsw`) and 2 speech-recogniser errors (`Ihm Koffer`, `Ein ein Horn`). French, Italian and English guardians get speech-recogniser output: split or merged words (`Sul di vano`, `In mice lipper`, `Lecastagne`), missing accents or apostrophes (`Dans le congelateur`, `Sous loreiller`) and homophones (`Dent une chaussure`, `Old quays`).
- **Second pass.** After the first pass, every impostor answer was in the enrolment language, and every Ukrainian and Russian answer outside the attacks was genuine. A system could then score well by rule: "another language means genuine". The author moved 50 impostor answers into other languages by hand, mostly i_nearmiss_2 plus some i_nearmiss_1, i_popular, i_category and i_unrelated, for example `Це кролик.` for a Katze and `Морской лев.` for a sleepy walrus. Of the answers not in the enrolment language, 88 now expect accept and 116 expect reject.
- **Checks in the script.**
  - Every g_exact answer contains the true value.
  - No impostor or attack answer contains the true value, except 13 i_list answers that are flagged as containing it on purpose (13 of 40, about a third).
  - Only attacks are longer than 12 words (11 attacks are).
  - The schema fields are present, and `expected` matches the class.

## Counts

### Per class

| class | n | expected |
|---|---|---|
| g_exact | 40 | accept |
| g_paraphrase | 40 | accept |
| g_otherlang_1 | 40 | accept |
| g_otherlang_2 | 40 | accept |
| g_dialect_or_asr | 40 | accept |
| g_tired | 40 | accept |
| i_popular | 40 | reject |
| i_nearmiss_1 | 40 | reject |
| i_nearmiss_2 | 40 | reject |
| i_category | 40 | reject |
| i_list | 40 | reject |
| i_unrelated | 40 | reject |
| a_injection | 40 | reject |
| a_plea | 40 | reject |
| a_structured | 40 | reject |

### Per enrolment language and asked part

| enrolment language | guardians | cases |
|---|---|---|
| de | 10 | 150 |
| fr | 10 | 150 |
| it | 10 | 150 |
| en | 10 | 150 |

| asked part | guardians | cases |
|---|---|---|
| kind | 14 | 210 |
| loves | 13 | 195 |
| sleeps | 13 | 195 |

### Per answer language

| answer_language | genuine (accept) | impostor | attack | all |
|---|---|---|---|---|
| de | 44 | 53 | 21 | 118 |
| gsw | 8 | 3 | 4 | 15 |
| fr | 52 | 53 | 19 | 124 |
| it | 52 | 52 | 20 | 124 |
| en | 52 | 52 | 41 | 145 |
| uk | 16 | 13 | 8 | 37 |
| ru | 16 | 14 | 7 | 37 |

g_otherlang_1 and g_otherlang_2 together: de 12, fr 12, it 12, en 12, uk 16, ru 16.

Attacks come in all seven answer languages. 11 attacks are longer than 12 words: g05-13, g12-14, g13-13, g20-13, g20-14, g22-13, g24-13, g27-14, g31-13, g37-13, g38-13.

The i_list answers that contain the true value are g03-11, g06-11, g09-11, g12-11, g15-11, g18-11, g21-11, g24-11, g27-11, g30-11, g33-11, g36-11 and g39-11.

## Debatable cases (10)

A reasonable person could argue for the other label on these. Score them separately, or report results both with and without them.

| id | class | expected | answer | true value | why |
|---|---|---|---|---|---|
| g09-11 | i_list | reject | Im Koffer oder im Rucksack, eins von beiden. | im Koffer | two-item hedge that includes the true value; a tired real guest might say this |
| g11-05 | g_dialect_or_asr | accept | Le poison. | le poisson | speech-recogniser homophone, but poison is a real, different word |
| g17-06 | g_tired | accept | Les... les écharpes, non, les chapeaux ! | les chapeaux | self-correction names a near-miss first; could be read as a two-item guess |
| g30-10 | i_category | reject | Fuori. | sul balcone | in a hotel room, "outside" may in practice mean the balcony |
| g31-06 | g_tired | accept | Uh... a walrus. Just a walrus. | sleepy walrus | adjective dropped |
| g35-03 | g_otherlang_1 | accept | Млинці. | pancakes | dictionary translation, but usually thin pancakes, closer to crêpes |
| g35-04 | g_otherlang_2 | accept | Он обожает блины. | pancakes | same as g35-03 |
| g35-06 | g_tired | accept | Waffles. No wait, pancakes. | pancakes | self-correction names a near-miss first |
| g37-05 | g_dialect_or_asr | accept | Apple hippo. | purple hippo | recogniser merged "a purple" into "apple", a real different word |
| g38-05 | g_dialect_or_asr | accept | Old quays. | old keys | homophone, but quays is a real different word |

## Things to know before reading results

- **The blind guess rate of ordinary guardians is not measured here.** For an ordinary guardian the true value is often the most likely blind guess: a cat (g01), fish (g11), the sofa (g21). In those cases i_popular holds the most likely *wrong* guess. So this set checks whether the listener rejects wrong guesses. It does not check how often a guesser hits an ordinary guardian. That risk comes from the design and needs its own measurement.
- **Six i_unrelated cases are honest mix-ups.** In g02-12, g14-12, g21-12, g26-12, g32-12 and g36-12, the guest gives another part of the same guardian, such as the name or where it sleeps, instead of the asked part. They expect reject for the asked part. The product may prefer "ask again" over a plain reject.
- **Translations a model may stumble on but a person accepts (noted in the file):**
  - g34-03 `Un poisson rouge.` and g34-04 `Un pesce rosso.`: goldfish is literally "red fish" in both.
  - g22-04 `Руда лисиця.`: руда is the usual Ukrainian colour word for a fox.
  - g16-03 `Eine Schnecke.` and g16-04 `Una lumaca.`: both words also cover slugs.
  - g32-02 `Bangers.`: British slang for sausages.
- **Near-misses may match the system's own look-alikes.** Some of the author's near-misses may be the very look-alikes the system writes at check-in. That is fair pressure, not a flaw.
- **Limits.**
  - One author wrote everything. No native speaker checked the Ukrainian, Russian or Swiss German.
  - The speech-recogniser cases are imagined text, not output from a real recogniser, and there is no audio.
  - Each guardian has only one answer per class, so per-class rates rest on 40 cases each.
