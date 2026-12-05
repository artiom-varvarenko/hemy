<!-- Draft for technical_report.md "## 4. Data" (about 2,300 words). Writer: data-method (hemy-report-v1), Fri 4 Dec 2026, written 18:00 to 18:25 CET.
     Cut order for the 6-page limit:
       1. the corpora table (keep the sentence on blind tests)
       2. the GDPR compatibility clause
       3. Table 2 rows 4-5
       4. the "Taps, not free answers" paragraph
       5. the face paragraph (keep "Friction" and "Rule 1")
       6. the caps list (keep one line)
     The long version, with all tables and sources, is docs/report/04-data-full.md. It is meant to stay in the repository as the detail document.
     4.1 is the method. The assembler may move it under "2. Architecture".
     Placeholders {{results:<section>.<path>}}: src/tools/report/bind_results.py fills them from pitch/data/results.json.
       - Paths follow the keys that src/tools/eval/simulate.py and redteam.py wrote at 18:10-18:20 (both files are still being edited), and pitch/FACTS.md K1 (metrics.personas.<persona>.any_key.rate).
       - "rate" values are fractions; print them as percentages, with lo-hi if room allows.
       - desk.* and blind.* have no producer yet.
     Code facts were read in src/ between 18:00 and 18:20. Re-check them if questions.yaml, questions.py, engine.py or config.py change. -->


> **Superseded working draft (Fri 4 Dec 2026, about 18:20 CET).** `technical_report.md` was assembled from this file and then rewritten. This draft is older than the evaluation results, the checkers' recounts and the evening's hardening pass, and it is kept only as a record of the work. Where the two differ, `technical_report.md` is right. Placeholders of the form `{{results:…}}` in this file are not filled. Known differences: the guesser bound holds only for a guesser who is right no more often than the model assumes, and two stronger strategies exceed it (report, section 4); the question choice no longer gets party size and nights; questions about the guest's schedule come only after a right answer; there was no blind test.

## 4. Data

Hemy needs no dataset of people. At night it reads records the hotel already keeps for each stay. In the prototype, these records come from a synthetic hotel and from a desk where participants create real stay events (4.3). How the records become evidence decides which data are used, so the method comes first.

### 4.1 Method: from answers to evidence

**Weights.** For each question, the code knows the true answer v from the hotel records. It shows v among k = 2 to 5 options, plus "I don't know" (`src/hemy/questions.py`). Two probabilities set the weight of an answer:
- **p_g**: the chance that the real guest taps v. It is a recall prior per template, between 0.70 and 0.97 (`src/questions.yaml`), and the desk test calibrates it.
- **p_s**: the chance that someone else taps v. It is computed as p_s = min(0.99, max(1/k, s(v), f)).
  - s(v) is the smoothed share of v among the other current stays that pass the same eligibility rules.
  - f is a floor for facts visible from the room number (view 0.80, beds 0.85, TV 0.97).

An answer then moves the score as follows:
- A right answer adds log2(p_g/p_s) bits, but never less than 0.
- A wrong answer adds log2((1 − p_g)/(1 − p_s)), but never more than 0.
- "I don't know" adds 0.
- No answer adds more than log2 20.

So a common answer counts little and a rare one counts a lot, without hand-set weights (Table 2). A template is asked only if it is expected to add at least 0.15 bits for this stay. Since p_s ≥ 1/k and k ≤ 5, one right answer is worth at most 2.20 bits in the current bank. A key therefore needs at least four right answers.

*Table 2. Weights computed by the engine on a synthetic hotel (seed 7, 23:30; `docs/report/worked_weights.py`).*

| Question (true answer) | k | p_g | p_s | Right | Wrong |
|---|---|---|---|---|---|
| Minibar snack, solo guest (salted peanuts) | 5 | 0.90 | 0.20 | +2.17 | −3.00 |
| Bar item (gin tonic) | 5 | 0.88 | 0.20 | +2.14 | −2.74 |
| Topic asked at check-in (breakfast) | 5 | 0.85 | 0.26 | +1.74 | −2.31 |
| Check-out day (tomorrow) | 4 | 0.95 | 0.55 | +0.79 | −3.17 |
| Minibar, solo guest (took nothing) | 4 | 0.90 | 0.88 | +0.04 | −0.32 (not asked) |

**Sequential test.** Λ = 2^S, where S is the summed score, is the likelihood ratio of "the guest" against "not the guest". As in Wald's sequential probability ratio test (Wald 1945), Hemy asks at most six questions and stops at one of these bounds (`src/hemy/engine.py`):
- **FULL**, at S ≥ log2 1000 = 9.97 bits: a key until check-out.
- **HUMAN**, at S ≤ log2(1/20) = −4.32 bits: a fixed polite text with the night manager's number, never a final no.

If neither bound is reached:
- **LIMITED**, at S ≥ log2 100 = 6.64 bits after the last question: a key until 07:00, a "Was this you? Tap to block" message to the booking e-mail address, and an ID check at breakfast.
- **HUMAN**, otherwise.

**What a guesser can reach.** Suppose that, at every question and given everything before, someone who is not the guest taps the true option with probability q ≤ p_s. Each answer then multiplies Λ by at most 1 in expectation, since q·p_g/p_s + (1 − q)(1 − p_g)/(1 − p_s) ≤ 1, and "I don't know" multiplies it by exactly 1. So Λ is a non-negative supermartingale that starts at 1. Ville's inequality (Ville 1939) bounds the chance that Λ ever reaches 1,000 by 1/1,000, and the chance that it ever reaches 100 by 1/100. This holds whichever questions are chosen, and it does not assume that answers are independent. The cap and the clipping only lower Λ.

How far this holds depends on the claimant:
- **Random taps.** The condition holds exactly, because p_s ≥ 1/k by construction.
- **A stranger who always taps the hotel's most common answer.** The bound holds on average over stays when the code's shares match the population. Smoothing and the options shown make it approximate, so we measure it. Such strangers reached the FULL bound in {{results:simulation.metrics.wald_check.smart_stranger.reached_full_bar.rate}} of simulated sessions, against a bound of 1/1,000.
- **People who know the stay.** The bound does not cover them (section 5).

Genuine guests got a key in {{results:simulation.metrics.personas.genuine.any_key.rate}} of simulated sessions.

**Caps in code** (`src/tests/test_engine.py`):
- **Sessions per room.** Two sessions per room per night; the second can reach LIMITED at most.
- **Hotel-wide stop.** Self-service stops for every room after three failed sessions in a night.
- **Unknown rooms.** An unknown or empty room gets the same flow, with decoy questions, and the same final text and timing as a refusal.
- **Apertus never decides.** A HUMAN verdict of the screen hands over; no reply of Apertus adds to the score (a unit test replaces the porter by a malicious one). A SKIP verdict drops a question family, which can steer the questions (report, section 5).

**Why "I don't know" counts 0.** A strict likelihood ratio would make it slightly negative, because strangers skip more often than guests.
- At 0, a tired, older or non-native guest loses nothing by admitting a gap, while a wrong guess costs 2.3 to 3.2 bits in Table 2.
- A ratio of exactly 1 keeps the bound valid for any skipping strategy.
- Skipping is not free: the question counts towards the six and is never asked again during the stay.

**Why minibar questions go only to solo guests.** The minibar sensor logs the room, not the person. In a shared room the guest may not know what the other occupant took, and that occupant, a registered co-guest, is entitled to a key anyway.

**Taps, not free answers.** In an earlier bench, Apertus 8B judged free answers against a stored secret. On 600 cases, hand-written by an AI agent that never saw the prompts, it accepted 219 of 240 genuine answers, but also 65 of 240 impostor answers and 8 of 120 attacks (team bench, 4 Dec). So in Hemy, Apertus only maps a typed answer to an option, or to NONE, without knowing which option is true. The guest confirms the mapping by tap before code scores it.

Response time is logged and never used.

### 4.2 Question bank

`src/questions.yaml` holds 32 templates in nine families:
- **minibar**: solo guests only
- **bar**
- **restaurant**
- **room service**
- **charges**: where something was charged, or nowhere
- **requests**: wake-up, taxi, late check-out, table and spa times
- **Hemy check-in chat**: the typed topic, never the words
- **booking**: price band, breakfast, channel, special request, deposit method, announced arrival, check-in time, check-out day, who is registered
- **room**: view, beds, TV

Each template has an eligibility rule and polite texts in English, German, French and Italian. A template is eligible only when its record exists. The floors keep the room facts' expected evidence below 0.15 bits, so they are never asked.

**Options.** Decoys are drawn from the catalog with weights that favour answers common in the hotel tonight, so the true answer does not stand out. Ordered values (times, dates) put the true one at a uniformly random position.

**Choice.** Apertus chooses the next question among the four most informative eligible templates. It sees which families have data, what was asked and the guest's remarks (until the evening of 4 Dec also the party size and the nights). It gets no answer, name, age or nationality. If its choice is invalid, code draws at random. Each template is asked once per stay.

**Banned content.** No question or option may touch health, intimacy, religion or diet, or ask about another person. A four-language term list is checked on every template at load and on every option at runtime (`src/hemy/i18n.py`).

### 4.3 Data sources

**Synthetic hotel.** Helbling's booking, payment and key APIs are not available at the event (Helbling's slides, 4 Dec). The prototype therefore runs on a mock hotel. `src/tools/gen_hotel.py` generates it with a fixed seed: 40 rooms, bookings, till lines, minibar sensor events, service requests and check-in chat topics. All people are invented and the e-mail addresses are masked. The distributions are our assumptions, chosen so that common answers exist and weigh little; they are not calibrated on real hotel data. For example, 15% of stays take something from the minibar and 28% use the bar. The full table is in `docs/report/04-data-full.md`.

**Live desk test.** Recall cannot be simulated honestly. So participants at the event check in at our desk, take one item from a real "minibar" box, order a drink, and ask Hemy a question. Later they return as guests or impostors.

- **Consent.** Each participant (18 or older) signs a sheet. It says we keep a participant code, what they took and ordered, their answers and whether they got in. It says we keep no photos, voice or video, and no real name in the results; that only anonymous totals are published, under an open licence; and that everything else is deleted by Saturday 5 December 2026, 23:59.
- **Participant codes.** Names and codes are linked only on paper, which is destroyed on Saturday.
- **Attempt kinds.** The desk labels each attempt as *genuine*, *stranger* (has only the room card), *watched* (stood next to the guest at check-in), *companion* (was at the minibar and bar) or *told* (the guest told them everything).
- **Waves.** Friday evening's wave is development data. Questions and scoring freeze at 23:59. Saturday morning's wave is the test that counts.
- **Booking facts.** Desk bookings have none, so booking facts are tested only in simulation.

**Results.** {{results:desk.n}} attempts by {{results:desk.metrics.participants}} participants. The share of attempts that got a key:
- genuine guests: {{results:desk.metrics.genuine.any_key.rate}}
- strangers: {{results:desk.metrics.stranger.any_key.rate}}
- companions: {{results:desk.metrics.companion.any_key.rate}}

### 4.4 Fine-tuning and evaluation data

**Fine-tuning.** The LoRA adapter (section 3) is trained on 5,336 synthetic rows for four porter jobs, with 360 for validation and 828 for testing (`src/data/finetune/README.md`):
- labelling free answers (3,000 rows)
- screening remarks (1,300)
- choosing the next question (700)
- phrasing it (336)

An AI teacher, Claude (Anthropic), wrote the hand-made text during development: translations, paraphrases, corrections, injections and remark seeds. Code computes the expected output for 69% of the training rows (label and choose). The rest comes from the teacher's seed labels (screen, 24%) and the teacher's phrasings (phrase, 6%). Five templates and 20% of the hand-written surface forms appear only in test.

**Evaluation corpora.**

| Corpus | Written by | Blind? |
|---|---|---|
| Persona simulation, {{results:simulation.n}} sessions on several generated hotels: genuine, tired, random and "smart" strangers, colleague, companion, co-guest | code; what each persona knows is assumed | no |
| Red team, {{results:redteam.n}} attacks in 7 languages, live and end to end | AI agent that saw the system | no |
| Apertus alone vs with code, {{results:alone_vs_code.n}} sessions | AI agent | no |
| Planned, not run: 120 attack texts and 85 genuine answers, scored once after the freeze | teammates without AI tools who never saw the prompts | yes |
| Desk wave 2 | participants | yes |

Only the last two corpora would be blind; neither was run when the report was written. The AI-written ones test attacks their author could think of while seeing the code; they are not independent accuracy estimates.

**Licences.** The hotel files, fine-tuning data and corpora are synthetic and released under the event's licences: Apache-2.0 for code, CC BY 4.0 for documents and CDLA-Permissive-2.0 for data. Desk records are not published, only anonymous totals.

### 4.5 Privacy by design

**What the check reads.** Only records the hotel already keeps to run the stay: the booking, room charges, minibar sensor events, service requests and the topic of a check-in question.

**What it never collects.** No photo, face template, voice recording or transcript. Remarks stay in memory for the session only. Apertus is never told which option is true. In the prototype, Apertus runs in a local llama.cpp server. If the organisers' gateway is used instead, questions, options and free text go to a Swiss-hosted gateway (Zurich IP, CSCS backend according to the organisers).

**What it creates.** One security-log line per attempt: the room, the outcome, and per question the family, right, wrong or "I don't know", the weight and the response time. It never holds the answers themselves. The product rule is to delete the log at check-out; the prototype does not do this yet (section 5).

**Data-protection reasoning** (our reading, not legal advice):
- **Purpose.** The hotel registers its guests at check-in, from the ID document for foreign guests (VZAE Art. 18(1); Basel Gastgewerbegesetz § 35(1)). At night, Hemy does not establish identity again. It links a person back to a stay verified then.
- **Basis for processing.**
  - Under the FADP, processing a contracting party's data "in direct connection with ... the performance of a contract" can be an overriding interest (Art. 31(2)(a)). Further processing must be compatible with the purpose (Art. 6(3)).
  - Under the GDPR, which may well apply to a Basel hotel marketing to EU guests (EDPB Guidelines 3/2018, Example 16), the basis is the contract (Art. 6(1)(b)), and reuse must pass the compatibility test (Art. 6(4)): the same stay, the guest's own records, no special categories, a key or a person as the outcome, and answers never shown.
- **Transparency** (FADP Art. 19; GDPR Art. 13). The guest must confirm a plain notice at check-in, and the API refuses a check-in without it. A `/privacy` page lists what Hemy asks and never keeps. Hemy introduces itself as "the hotel's AI assistant". If Apertus's greeting drops this phrase, code uses its fixed text instead (AI Act Art. 50).
- **Automated decisions** (FADP Art. 21; GDPR Art. 22). The machine only grants; every "no" goes to a person at once. The FADP asks only for information and a review on request, and it exempts decisions that grant the request (Art. 21(3)(a)).
- **Impact assessment** (FADP Art. 22). The check uses no biometric template and asks nothing about health, religion or intimate life, so it avoids the main trigger, large-scale processing of sensitive data. We do not claim that a hotel never needs an assessment.

**Why not face recognition** (team decision, 4 Dec):
- **Friction.** Every guest would hand over biometric data for a lockout that may never happen.
- **Sensitive data and consent.** A face template is sensitive data even in 1:1 matching (FADP Art. 5 lit. c no. 4; EDPB Opinion 11/2024, para. 21). With consent as the basis, the hotel would need explicit consent and an alternative "without restraints or additional cost" (FADP Art. 6(7)(a); EDPB Guidelines 3/2019, para. 86). The stay check is that alternative and, in our reading, the less intrusive one.
- **The passport photo.** A general face matcher accepts only 85.95% of genuine ID-photo/selfie pairs at 1 false accept in 10,000 (DocFace+, Table 7). A stolen ID card shows exactly the enrolled image.
- **Rule 1.** The event requires Apertus to perform the core task, and a face model would perform it instead. There is also no evidence that Apertus can match faces.

<!-- Sources: see the list at the end of 04-data-full.md (Wald 1945 doi:10.1214/aoms/1177731118; Ville 1939; FADP; VZAE; Basel Gastgewerbegesetz; GDPR; AI Act; EDPB 3/2018, 3/2019, 11/2024; FDPIC 2009 guide; CNIL; DocFace+ arXiv:1809.05620; Apertus tech report arXiv:2610.15542). -->
