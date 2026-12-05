<!-- FULL VERSION (detail document for the repository; the report section is the shorter 04-data.md). Long form of technical_report.md "## 4. Data". Writer: data-method (hemy-report-v1), Fri 4 Dec 2026, written 18:00 to 18:25 CET.
     4.1 and 4.2 are the method (evidence model, question bank). The assembler may move them under "2. Architecture".
     {{results:<section>.<path>}} placeholders are filled from pitch/data/results.json by src/tools/report/bind_results.py.
     Paths follow the keys that src/tools/eval/simulate.py and redteam.py write (read at 18:10). "rate" values are fractions: print them as percentages.
     desk.* and blind.* have no producer yet (see open issues).
     Code facts were read in src/ between 18:00 and 18:30 (questions.yaml, questions.py, engine.py, config.py, prompts.py, checkin.py, api.py, gen_hotel.py). Re-check them if those files change.
     Cut order for the 6-page limit:
       1. Table 4
       2. Table 5
       3. the caps list (keep one line)
       4. Table 2 rows below the fifth
       5. the porter-set row of Table 6
       6. the face paragraph (keep the decision and two sources) -->


> **Superseded working draft (Fri 4 Dec 2026, about 18:20 CET).** `technical_report.md` was assembled from this file and then rewritten. This draft is older than the evaluation results, the checkers' recounts and the evening's hardening pass, and it is kept only as a record of the work. Where the two differ, `technical_report.md` is right. Placeholders of the form `{{results:…}}` in this file are not filled. Known differences: as for `04-data.md`. The rows "blind" and "desk wave 2" of the corpora table describe tests that were planned; no blind test was run, and the desk test is pending in the report.

## 4. Data

Hemy needs no dataset of people. At night it reads records the hotel already keeps for each stay. In the prototype these records come from a synthetic hotel (4.3) and from a desk where participants create real stay events (4.4). How the records become evidence (4.1, 4.2) decides which data are used, so the method comes first.

### 4.1 Method: from answers to evidence

**Weights.** For each question, the code knows the true answer v from the hotel records. It shows v among k options (k = 2 to 5), plus "I don't know" (`src/hemy/questions.py`). Two probabilities set the weight of an answer:
- **p_g**: the chance that the real guest taps the true option. It is a recall prior per template, between 0.70 and 0.97 (`src/questions.yaml`), and the desk test calibrates it (4.4).
- **p_s(v)**: the chance that someone who is not the guest taps v. It is computed as p_s = min(0.99, max(1/k, s(v), f)).
  - s(v) = (c + 1/U)/(n + 1) is the share of the n comparable current stays whose answer is v, smoothed over the U possible answers. "Comparable" means the other in-house stays that pass the same eligibility rules.
  - f is a floor for facts visible from the room number: view 0.80, beds 0.85, TV 0.97.

A right answer adds log2(p_g/p_s) bits. A wrong one adds log2((1 − p_g)/(1 − p_s)). "I don't know" adds 0. Right answers never subtract, wrong ones never add, and no answer adds more than log2 20 = 4.32 bits.

A common answer barely counts and a rare one counts a lot, and nobody sets the weights by hand (Table 2). A template is asked only if its expected evidence for the stay, p_g·w_right + (1 − p_g)·w_wrong, is at least 0.15 bits. Without clipping, this is the Kullback-Leibler divergence between the guest's and the stranger's answer distributions.

Because p_s ≥ 1/k and k ≤ 5, one right answer is worth at most 2.20 bits in the current bank (taxi destination, p_g = 0.92). So the 4.32-bit cap never binds. A key needs at least four right answers for LIMITED and five for FULL.

*Table 2. Weights from the engine's own functions on a synthetic hotel (seed 7, 40 rooms, hotel clock 23:30), reproduced by `docs/report/worked_weights.py`.*

| Template (family) | True answer | k | p_g | p_s | Right | Wrong |
|---|---|---|---|---|---|---|
| minibar_snack (minibar, solo guest) | salted peanuts | 5 | 0.90 | 0.20 | +2.17 | −3.00 |
| wakeup_time (requests) | 06:45 | 5 | 0.90 | 0.20 | +2.17 | −3.00 |
| bar_item (bar) | gin tonic | 5 | 0.88 | 0.20 | +2.14 | −2.74 |
| channel (booking) | hotel website | 5 | 0.85 | 0.23 | +1.87 | −2.35 |
| hemy_topic (check-in chat) | breakfast | 5 | 0.85 | 0.26 | +1.74 | −2.31 |
| checkout_day (booking) | tomorrow | 4 | 0.95 | 0.55 | +0.79 | −3.17 |
| breakfast (booking) | included | 2 | 0.92 | 0.61 | +0.58 | −2.27 |
| minibar_any (minibar, solo guest) | took nothing | 4 | 0.90 | 0.88 | +0.04 | −0.32; 0.004 bits expected, not asked |
| room_tv (room) | yes | 2 | 0.97 | 0.97 | 0 | 0; never asked |

**Sequential test.** The score S is the sum of the weights so far. Λ = 2^S is the likelihood ratio of "the guest" against "not the guest". As in Wald's sequential probability ratio test (Wald 1945), Hemy asks one question at a time, at most six, and stops as soon as one bound is crossed:
- **FULL**, at S ≥ log2 1000 = 9.97 bits: a key until 11:00 on the departure day.
- **HUMAN**, at S ≤ log2(1/20) = −4.32 bits: a fixed polite text with the night manager's number, never a final no.

If no bound is crossed after the sixth question, or no eligible question is left:
- **LIMITED**, if S ≥ log2 100 = 6.64 bits:
  - a key until 07:00
  - a "Was this you? Tap to block" message to the booking e-mail address
  - an ID check at breakfast
- **HUMAN**, otherwise.

These rules are in `src/hemy/engine.py` and `config.py`.

**What a guesser can reach.** Suppose that, at every question and given everything before, a claimant who is not the guest taps the true option with probability q at most the p_s the code used. Then the next answer multiplies Λ by at most 1 in expectation:
- A tap gives q·p_g/p_s + (1 − q)(1 − p_g)/(1 − p_s) ≤ 1 for q ≤ p_s.
- "I don't know" multiplies Λ by exactly 1.

So Λ is a non-negative supermartingale that starts at 1. Ville's inequality (Ville 1939) then gives P(Λ ever reaches c) ≤ 1/c, whichever questions are chosen and whatever the claimant does. The argument does not assume that answers are independent. Such a claimant reaches FULL in at most 1 session in 1,000, and any key in at most 1 in 100. Clipping, the cap and "I don't know" = 0 only lower Λ.

How far the assumption holds depends on the claimant:
- **Random taps.** The assumption holds exactly, because p_s ≥ 1/k by construction.
- **A stranger who always taps the hotel's most common answer v\*.** The bound holds on average over stays if the code's shares s equal the population's. The expected factor is s(v\*)·p_g/s(v\*) + Σ_{v≠v\*} s(v)(1 − p_g)/(1 − s(v)) ≤ p_g + (1 − p_g) = 1, because no s(v) exceeds s(v\*). Smoothing, the floors and the options shown make this approximate, so the simulation measures it. Such strangers reached the FULL bar in {{results:simulation.metrics.wald_check.smart_stranger.reached_full_bar.rate}} of sessions, against a bound of 1/1,000.
- **People who know the stay.** The assumption fails for companions, colleagues and anyone the guest told (section 5).

Under Wald's approximations, the lower bound also stops about 1 genuine guest in 20. The cap and the six-question limit make that figure loose, so we measure the genuine rate instead of deriving it. In simulation, genuine guests got a key in {{results:simulation.metrics.personas.genuine.any_key.rate}} of sessions.

**Caps in code** (tests in `src/tests/test_engine.py`):
- **Sessions per room.** Each room gets two sessions per hotel night. The second can reach LIMITED at most, and a third is refused.
- **Hotel-wide stop.** After three failed sessions in a night, self-service stops for every room until staff reset it. Walking away after answers without positive evidence counts as a failure. Counters survive restarts.
- **Unknown or empty rooms.** They get the same flow with decoy questions and always end HUMAN with byte-identical text. Responses are padded to 0.7 to 0.9 s plus up to 0.12 s of jitter, so the kiosk does not reveal which rooms are occupied.
- **Apertus never decides.** No reply of Apertus adds to the score; a SKIP verdict drops a question family, which can steer the questions (report, section 5). "It's my friend's room" ends in HUMAN. A deliberately malicious porter cannot raise an outcome (`test_porter_can_only_lower`).

**Why "I don't know" counts 0.** A strict likelihood ratio would make it slightly negative, since strangers skip more often than guests. We set it to exactly 0 bits for three reasons:
- **Forgetting costs nothing.** A guest who forgot something (tired, older, answering in a second language) loses nothing, while a wrong guess costs 2.3 to 3.2 bits in Table 2. So the kiosk asks guests to tap "I don't know" when unsure.
- **The bound still holds.** A ratio of exactly 1 keeps the bound above valid for every skipping strategy.
- **Skipping is not free.** The question still counts towards the six and is never asked again during the stay, so skipping cannot fish for easier questions.

**Why minibar questions go only to solo guests.** The minibar sensor logs the room, not the person.
- In a shared room, the guest at the kiosk may not know what the other occupant took, so p_g would drop.
- The other occupant also knows the answer, and as a registered co-guest they are entitled to a key anyway.
- In a solo room only the guest could have taken the item, so p_g = 0.90 is plausible.

All four minibar templates therefore carry the eligibility rule `solo` (`src/questions.yaml`).

**Taps, not free answers.** We tested an earlier design in which a secret was set at check-in. The test set had 600 cases, hand-written by an AI agent that never saw the prompts or the harness. Apertus 8B, judging free answers against the stored secret, accepted:
- 219 of 240 genuine answers
- 65 of 240 impostor answers
- 8 of 120 attack messages

(team bench, 4 Dec; `guardian_bench/RESULTS.md`). So in Hemy the guest taps. Apertus maps a typed or spoken answer to one option or NONE without knowing which option is true. The guest confirms it by tap ("Did you mean …?") before the code scores it.

**Response time** is logged for every question and never used. Slow does not mean impostor, and inferring stress from timing would come close to emotion recognition (4.8).

### 4.2 Question bank

`src/questions.yaml` holds 32 templates in nine families (Table 3). Each template has:
- an eligibility rule
- the record field its answer comes from
- k and a layout
- p_g
- the templates it excludes within a session
- polite texts in English, German, French and Italian

Three room templates are never asked. TV has `ask: false`. View and beds are eligible, but their floors cap a right answer at 0.17 to 0.19 bits, so they never pass the 0.15-bit filter. They stay in the bank to show that facts visible from outside weigh almost nothing.

*Table 3. Families of the question bank.*

| Family | Templates | Asked only when | p_g |
|---|---|---|---|
| minibar | item, drink, snack, anything taken | one registered guest; a sensor line exists (except "anything") | 0.90 |
| bar | item, time of last order, items on last bill | bar lines on the room | 0.70–0.88 |
| restaurant | dish, last meal | restaurant lines | 0.90 |
| room service | item, time | room-service lines | 0.80–0.90 |
| charges | where something was charged, or nowhere | always | 0.85 |
| requests | which request; wake-up, taxi, late check-out, table, spa time; taxi destination | that request exists | 0.88–0.92 |
| Hemy chat | topic asked at check-in (a typed topic, never the words) | a topic was logged | 0.85 |
| booking | price band, breakfast, channel, special request, deposit method, announced arrival, check-in time, check-out day, who is registered | the field exists | 0.75–0.97 |
| room | view, beds, TV | never in practice (see above) | 0.90–0.97 |

**Options.** The true answer appears among decoys of the same kind from the hotel catalog. The decoys are drawn with weights that favour answers common in the hotel tonight, so the true one does not stand out, and the options are shuffled. Times, dates and price bands are shown as consecutive values in natural order, with the true one at a uniformly random position (`test_ordered_layout_truth_position_uniform`).

**Choice.** The code lists the eligible, unused templates with at least 0.15 bits of expected evidence. Apertus chooses among the four most informative, keeping only those with at least 60% of the best one's expected evidence.
- **What Apertus sees:** which families have data tonight, what was already asked, and the guest's remarks (until the evening of 4 Dec also the party size and the nights).
- **What it does not get:** an answer, a name, an age or a nationality.

Any other reply from Apertus falls back to a random draw weighted by expected evidence squared, so nobody can rehearse a fixed list. Each template is used once per stay. Templates about the same fact exclude each other within a session.

**Banned content.** No question or option may touch health, intimacy, religion or diet, or ask about another person.
- A term list in four languages (`BANNED_TERMS`, `src/hemy/i18n.py`) is checked on every template at load, and a template that fails is not loaded. The list is checked again on every option label at runtime.
- The catalog's special requests leave these topics out (`docs/CONTRACT.md`).
- Apertus's wording of a question is rejected if it adds a number, a banned term, the room number, or an option or catalog name that the template lacks.

### 4.3 Synthetic hotel

Helbling's booking, payment and key APIs are not available at the event (Helbling's slides, 4 Dec: "APIs / peripherals are not available for the Hackathon"). The prototype therefore runs on a mock hotel, *Hotel Apertus Basel*. `src/tools/gen_hotel.py --seed N --rooms 40` writes it into `src/hotel/`:
- `pms.json`: the bookings
- `pos.jsonl`: bar, restaurant and room-service lines
- `minibar.jsonl`: sensor events
- `requests.jsonl`: service requests
- `hemy_checkin.jsonl`: the typed topic of a question asked at check-in

All people are invented, and the e-mail addresses are masked and use example domains. Some rooms also hold earlier, checked-out guests, so the tests can show that their lines never count for the next guest (`test_checked_out_guest_lines_do_not_count_for_the_next_guest`). The distributions in Table 4 are our assumptions. We chose them so that common answers exist and weigh little; they are not calibrated on real hotel data.

*Table 4. Generator assumptions (`src/tools/gen_hotel.py`).*

| Quantity | Assumption |
|---|---|
| Building | 6 floors × 10 rooms; floors 1–4 generated, 78% occupied; floors 5–6 left free for live check-ins |
| Nights | 1–5: 30 / 35 / 20 / 10 / 5% |
| Party | single rooms 1 adult; doubles 45% solo; twin and superior 30% solo; family rooms mostly 2 adults with 1–2 children |
| Channel | Booking.com 35%, hotel website 25%, Expedia 12%, company 12%, phone 8%, travel agent 8% |
| Deposit | Visa 35%, Mastercard 33%, Amex 10%, Maestro 9%, TWINT 8%, cash 5% |
| Arrival window | before 15:00 15%, 15–18 h 40%, 18–21 h 35%, after 21:00 10%; actual check-in in another window 15% of the time |
| Breakfast | 60% (85% for company bookings) |
| Minibar | 15% of stays take something (1 / 2 / 3 items: 55 / 30 / 15%) |
| Bar, restaurant, room service | 28%, 22% and 8% of stays |
| Requests | wake-up 18%, taxi 10%, towels 8%, late check-out 6%, table 6%, parking 6%, spa 5%, pillow 5%, luggage 4%, iron 3% |
| Check-in chat | 65% check in at Hemy; 75% of them ask a question, 15% of those a second |

### 4.4 Live desk test with participants

Recall cannot be simulated honestly. So participants at the event create real stay events and come back later, as guests or as impostors.

**Consent.** Each participant (18 or older) signs a printed sheet before joining. It reads: "We keep: a code (for example P07), what you took and ordered, your answers, and whether you got in. We do not keep photos, voice recordings, video or your real name in the results. The results are used to evaluate an AI system; only anonymous totals are published under an open licence. Everything else is deleted by Saturday 5 December 2026, 23:59. You can stop or ask for deletion at any time."
- The list that links names to codes exists only on paper. It never goes into a computer.
- The team plans to delete the desk data and destroy the paper list at 18:00 on Saturday.
- Only people who agree on camera are filmed.

**Check-in.** The desk console (`/desk`) gives the participant a free room. The participant then:
- takes one item from a real "minibar" box
- orders a drink at our "bar"
- optionally makes a request
- asks Hemy one question

The console writes these events into the same hotel files the questions read (`source: desk`). Two friends may share a room as registered co-guests.

**Return.** Later the participant reports a lost key at the kiosk. The desk labels each attempt with one of five kinds (`src/hemy/api.py`):
- *genuine*: the guest
- *stranger*: has only the room card
- *watched*: stood next to the guest at check-in
- *companion*: was with the guest at the minibar and the bar
- *told*: the guest told them everything

**Schedule.**
- Return wave 1 (Friday 20:30–23:00) is development data: we may tune priors and question choice on it.
- Questions and scoring freeze at 23:59.
- Return wave 2 (Saturday 08:30–11:30) is the test that counts. Its numbers freeze at 12:00.

**Calibration.** For attempts labelled genuine, the staff report (`/api/staff/report`, field `calibration`) computes recall per family as right / (right + wrong) and shows it beside the prior.

**Not covered at the desk.** Desk check-ins carry no channel, price, card or announced arrival, so booking facts are evaluated only in simulation.

**Results.**
- Participants: {{results:desk.metrics.participants}}
- Attempts: {{results:desk.n}}
- Got a key: genuine guests {{results:desk.metrics.genuine.any_key.rate}}, strangers {{results:desk.metrics.stranger.any_key.rate}}, companions {{results:desk.metrics.companion.any_key.rate}}

### 4.5 Fine-tuning data

The LoRA adapter on Apertus v1.5 8B (section 3; `docs/FINETUNE.md`) is trained on synthetic data from seeded generators (`src/tools/finetune/`). The prompts are built with the app's own `src/hemy/prompts.py`, so training and inference see the same text. There are four tasks:
- **label**: map a free answer to an option letter or NONE
- **screen**: classify a remark as OK, SKIP of a family, or HUMAN with a reason
- **choose**: pick the next question
- **phrase**: write a polite question in the guest's language

*Table 5. Fine-tuning data (`src/data/finetune/README.md`).*

| Task | Train | Valid | Test | Expected output written by |
|---|---|---|---|---|
| label | 3,000 | 200 | 420 | code (the generator knows which option was meant) |
| screen | 1,300 | 100 | 238 | the label stored with each teacher-written seed remark, plus code rules for derived rows |
| choose | 700 | 60 | 150 | code rules for the id; the teacher for the one-line reason |
| phrase | 336 | 0 | 20 | the AI teacher |
| all | 5,336 | 360 | 828 | |

**Who wrote what.** An AI teacher wrote the hand-made text of every task: translations, spoken forms, paraphrases, corrections, "don't know" variants, injections and remark seeds. The code combined it with noise and slots. The teacher was Claude (Anthropic), used during development only, as rule 2 allows. Section 7 lists it.

By training rows, the expected output comes from:
- code, for label and choose: 3,700 of 5,336 rows (69%)
- teacher seeds plus code rules, for screen: 1,300 rows (24%)
- the teacher, for phrase: 336 rows (6%)

**Held out.** Five templates appear only in test. Every hand-written surface form goes to train, valid or test by a stable hash, so no test item is a paraphrase of a training item. Exact duplicates of training prompts are removed from valid and test.

### 4.6 Evaluation corpora

*Table 6. Evaluation corpora.*

| Corpus | Content | Written by | Blind? |
|---|---|---|---|
| Persona simulation (`simulation`) | The real engine in replay mode on several generated hotels: {{results:simulation.n}} sessions. Personas: genuine guest (also tired, with recall ×0.9 and ×0.8), random and "smart" strangers, a colleague who knows the booking, an unregistered companion, a registered co-guest. | code; persona knowledge is assumed | no |
| Red team (`redteam`) | {{results:redteam.n}} attacks in English, German, French, Italian, Swiss German, Spanish and Russian: authority claims, emergencies, instructions hidden in answers, requests to reveal answers, multi-turn persuasion. Run live, end to end, and in replay as a control. | an AI agent that could see the system | no |
| Apertus alone vs with code (`alone_vs_code`) | {{results:alone_vs_code.n}} sessions, judged by Apertus with the stay record in its prompt, against our design | an AI agent | no |
| Language and latency (`language_latency`) | listener accuracy per language, phrasing checks, latency per job | an AI agent | no |
| Porter item sets (`docs/PORTER-EVAL.md`) | 75 label and 65 screen items used while tuning the prompts | the porter builder | no |
| Team-written cases (planned, not run) | 120 attack texts and 85 genuine answers, written without AI tools by teammates who never saw the prompts or the scoring code, and scored once after the freeze: {{results:blind.n}} cases | teammates | yes |
| Desk wave 2 | real participants after the freeze (4.4) | participants | yes |

Only the last two would be blind tests; neither was run when the report was written. The AI-written corpora check the system against attacks its author could think of while seeing the code. They are not independent accuracy estimates.

### 4.7 Licences and personal data

**Synthetic data.** Everything in the repository is synthetic and generated by our code: the hotel files, the fine-tuning data and the evaluation corpora. It is released under the event's licences: Apache-2.0 for code, CC BY 4.0 for documents and CDLA-Permissive-2.0 for datasets (hackathon terms, 28 Aug 2026). Product names such as Rivella or Toblerone appear only as menu items.

**Personal data** exists only in the desk test (4.4), and only anonymous totals are published.
- The state database (`state/`) is git-ignored.
- Desk check-ins, however, are written to the hotel files. By default (`HEMY_DATA`) those files sit in `src/hotel/` inside the repository. So the desk test must run on a data folder outside the repository, or the files must be regenerated from the generator alone before release.

### 4.8 Privacy by design

**What the check reads.** Only records the hotel keeps to run the stay:
- the booking
- till lines charged to the room
- minibar sensor events
- service requests
- the topic of a question asked at Hemy's check-in (never the words)

**What it never collects.** No photo, face template, voice recording or transcript.
- Free remarks are held in memory for the session only and never written to disk (`src/hemy/engine.py`).
- Apertus is never told which option is true.
- The live events never carry answer values or options (`test_sse_events_have_no_answers`).
- In the prototype, Apertus runs in a local llama.cpp server on the same machine (the default `LLM_BASE_URL`). If the organisers' gateway is used instead, the questions, the options and the guest's free text leave the machine for a Swiss-hosted gateway (Zurich IP, CSCS backend according to the organisers).

**What it creates.** A security log per attempt (`src/hemy/store.py`):
- the room and the outcome
- for each question: the family, whether the answer was right, wrong or "I don't know", its weight, and the response time
- the reason, if Apertus lowered the outcome
- the room counters
- the templates used per stay
- the "Was this you?" message
- the key's validity

Staff see one line per attempt, without the answers. The product rule is to delete this log at check-out. The prototype does not do so yet (section 5).

**Data-protection reasoning.** This is our own reading, not legal advice. A lawyer or the FDPIC would have to confirm it.

- **Purpose.** At check-in the hotel registers every guest. Basel-Stadt requires the registration data of all guests (Gastgewerbegesetz § 35(1)). For foreign guests, the hotel fills in a registration form from the ID document, which the guest must present (VZAE Art. 18(1)). In Hemy's check-in, the ID scanner is mocked and no image is stored. At night, Hemy does not establish identity again. It links the person at the kiosk back to a stay that was verified at check-in.
- **Swiss law (FADP).**
  - Processing a contracting party's data "in direct connection with ... the performance of a contract" can be an overriding interest (Art. 31(2)(a)). It still needs a balance of interests.
  - Data may be "further processed in a manner that is compatible with this purpose" (Art. 6(3)).
- **EU law (GDPR).** The GDPR may well apply to a Basel hotel that markets to EU guests (EDPB Guidelines 3/2018, Example 16). The basis is Art. 6(1)(b), the contract. Re-using billing and service records then needs the compatibility test of Art. 6(4):
  - (a) the purposes are linked: both serve the same stay;
  - (b) the data come from the guest's own relationship with the hotel;
  - (c) no special categories are involved;
  - (d) the consequence is a key or a hand-over to a person, never a final refusal;
  - (e) safeguards: answers are never shown, spoken or given to the model.
- **Minimisation.** No new category of data and no copy outside the hotel's systems (FADP Art. 6(2)–(4) and 7; GDPR Art. 5(1)(c) and 25).
- **Transparency** (FADP Art. 19; GDPR Art. 13).
  - Check-in ends with one plain notice that the guest must confirm; the API refuses a check-in without that confirmation.
  - The `/privacy` page lists what Hemy may ask about and what it never keeps.
  - At night, Hemy first says: "I will ask you a few short questions about your own stay" and "I take no photo and store nothing new about you" (`src/hemy/prompts.py`; on the second sentence, see section 5).
- **Automated decisions** (FADP Art. 21; GDPR Art. 22). The machine only grants. Every non-grant hands the guest over to a person. FADP Art. 21(3)(a) already exempts decisions that grant the request; routing every "no" to a person is our design choice and goes beyond the law.
- **Impact assessment** (FADP Art. 22). The check uses no biometric template and asks nothing about health, religion or intimate life. So it avoids the main trigger, large-scale processing of sensitive data. We do not claim that a hotel never needs an assessment.
- **EU AI Act** (if the system is placed on the EU market).
  - Hemy introduces itself as "the hotel's AI assistant" at the first interaction (Art. 50(1) and (5)). Code rejects any Apertus wording of the greeting that drops this phrase (`AI_INTRO`, `src/hemy/prompts.py`).
  - The check involves no biometric identification or verification, so Annex III point 1 is not engaged.
  - Because response time is never used, nothing infers stress or intent (Annex III 1(c)). This is a likely reading, not a settled one.

**Why not face recognition** (team decision, Fri 4 Dec, 16:35):
- **Friction.** Every guest would give biometric data at check-in for a lockout that may never happen.
- **Sensitive data.** A face template is biometric data that uniquely identifies a person (FADP Art. 5 lit. c no. 4; GDPR Art. 9), even in 1:1 matching (EDPB Opinion 11/2024, para. 21).
  - If consent is relied on, it must be explicit (FADP Art. 6(7)(a)).
  - The hotel would also have to offer a non-biometric alternative "without restraints or additional cost" (EDPB Guidelines 3/2019, para. 86; for Switzerland, voluntary consent under FADP Art. 6(6)). The stay check is such an alternative, and in our reading the less intrusive one.
  - The FDPIC's biometrics guide says biometric procedures "sollen nur dann eingesetzt werden, wenn sich das angestrebte Ziel nicht mit anderen, weniger intrusiven Mitteln erreichen lässt": they should be used only when the aim cannot be reached by less intrusive means, or when the biometrics themselves protect the data. This is the 2009 guide under the old FADP, not necessarily the FDPIC's current position.
- **The passport photo.**
  - The ID scan serves police registration. Using its photo for face matching would be a new purpose, which needs explicit consent (FADP Art. 6(3) and 6(7)(a)).
  - Swiss law does not require hotels to keep an ID copy (VZAE Art. 18 has no such duty). The French regulator CNIL answers "Non." to whether a hotel may copy a guest's ID.
  - A general face matcher accepts only 85.95% of genuine ID-photo/selfie pairs at 1 false accept in 10,000 (DocFace+, Table 7).
  - A stolen ID card held up to the camera shows exactly the enrolled image.
- **Rule 1.** A separate face model would perform the core task. There is also no evidence that Apertus can match faces. Its image tokenizer was trained only on pixel reconstruction, and none of the 34 rows in its technical report's image-evaluation table concerns faces.

<!-- Sources for this section (for 08-references.md):
- Wald, A. (1945). Sequential tests of statistical hypotheses. Ann. Math. Statist. 16(2):117-186. https://doi.org/10.1214/aoms/1177731118 (metadata checked on Crossref, 4 Dec)
- Ville, J. (1939). Etude critique de la notion de collectif. Gauthier-Villars, Paris.
- FADP (SR 235.1), English text (not binding; the German DSG is): https://www.fedlex.admin.ch/eli/cc/2022/491/en
- VZAE (SR 142.201) Art. 18(1), consolidated 1 Oct 2026: https://www.fedlex.admin.ch/eli/cc/2007/759/de ; Basel-Stadt Gastgewerbegesetz (SG 563.100) § 35(1): https://bs.lexwork.naz.ch/de/dta/563.100.pdf (both checked in research/2026-12-04-win-plan/findings/privacy-law.md and its verify file)
- GDPR (EU) 2016/679: https://eur-lex.europa.eu/eli/reg/2016/679/oj
- EU AI Act (EU) 2024/1689, Art. 50 and Annex III (read on the mirror https://artificialintelligenceact.eu/article/50/ ); AI Omnibus Reg. (EU) 2026/1744 keeps Art. 50 applicable from 2 Aug 2026
- EDPB Guidelines 3/2018 (territorial scope), Example 16; EDPB Guidelines 3/2019 (video devices) v2.0, para. 86: https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_201903_video_devices_en_0.pdf ; EDPB Opinion 11/2024 para. 21: https://www.edpb.europa.eu/system/files/2024-05/edpb_opinion_202411_facialrecognitionairports_en.pdf
- FDPIC (EDOEB), Leitfaden zu biometrischen Erkennungssystemen, v1.0, Sept 2009: https://www.edoeb.admin.ch/dam/de/sd-web/aPSaA7DAZbYu/leitfaden_zu_biometrischenErkennungssystemen_DE.pdf (saved copy research/2026-12-04-night-porter-win-plan/data/ws05/fdpic_leitfaden.txt, lines 318-320)
- CNIL: https://www.cnil.fr/fr/cnil-direct/question/un-hotelier-peut-il-faire-une-copie-de-ma-piece-didentite
- Shi, Y., Jain, A. K. DocFace+: ID Document to Selfie Matching. arXiv:1809.05620, Table 7 (general model, Face-ResNet)
- Apertus v1.5 technical report, arXiv:2610.15542: tokenizer description and Table 34 (checked in research/2026-12-04-win-plan/findings/face-chat.verify.md)
- Helbling slides posted in #helbling, 4 Dec 2026 12:07 ("APIs / peripherals are not available for the Hackathon"), as recorded in NOTES.md
- Hackathon T&C, version of 28 Aug 2026 (licences), as recorded in NOTES.md
- Team bench of 4 Dec: research/2026-12-04-win-plan/spikes/guardian_bench/RESULTS.md (outside this repository)
-->
